from django.core import mail
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.urls import reverse

from core.models import ContactMessage, SiteSettings

from .helpers import spam_fields


class SiteSettingsTests(TestCase):
    def setUp(self):
        cache.clear()  # SiteSettings.load() caches; the DB is reset per test but the cache is not

    def test_load_creates_single_row(self):
        s1 = SiteSettings.load()
        s2 = SiteSettings.load()
        self.assertEqual(s1.pk, 1)
        self.assertEqual(s1.pk, s2.pk)
        self.assertEqual(SiteSettings.objects.count(), 1)

    def test_second_save_overwrites_row_one(self):
        SiteSettings.load()
        SiteSettings(organisation_name="Other").save()
        self.assertEqual(SiteSettings.objects.count(), 1)
        self.assertEqual(SiteSettings.objects.get().organisation_name, "Other")

    def test_delete_is_refused(self):
        s = SiteSettings.load()
        s.delete()
        self.assertEqual(SiteSettings.objects.count(), 1)

    def test_calendar_default_year_is_2027(self):
        self.assertEqual(SiteSettings.load().calendar_default_year, 2027)


class PublicPagesTests(TestCase):
    def test_pages_load(self):
        for name in ("core:home", "core:about", "core:contact"):
            resp = self.client.get(reverse(name))
            self.assertEqual(resp.status_code, 200, name)
            self.assertContains(resp, "Together for Good")
            self.assertContains(resp, "Events")

    def test_admin_requires_login(self):
        resp = self.client.get("/admin/")
        self.assertEqual(resp.status_code, 302)
        self.assertIn("/admin/login/", resp["Location"])


@override_settings(NOTIFICATION_EMAILS=["staff@example.com"])
class ContactFormTests(TestCase):
    def setUp(self):
        cache.clear()

    url = reverse("core:contact")
    valid = {"name": "Amina", "email": "amina@example.com", "subject": "Hello", "message": "Hi there"}

    def test_valid_submission_saves_and_notifies(self):
        resp = self.client.post(self.url, {**self.valid, **spam_fields()})
        self.assertRedirects(resp, reverse("core:contact_thanks"))
        self.assertEqual(ContactMessage.objects.count(), 1)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("Hello", mail.outbox[0].subject)

    def test_missing_fields_rejected(self):
        resp = self.client.post(self.url, {"name": "", **spam_fields()})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(ContactMessage.objects.count(), 0)
        self.assertContains(resp, "This field is required")

    def test_honeypot_rejected(self):
        data = {**self.valid, **spam_fields(), "website": "http://spam.example"}
        resp = self.client.post(self.url, data)
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(ContactMessage.objects.count(), 0)

    def test_too_fast_rejected(self):
        resp = self.client.post(self.url, {**self.valid, **spam_fields(seconds_ago=0)})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(ContactMessage.objects.count(), 0)
        self.assertContains(resp, "too fast")

    def test_missing_timestamp_rejected(self):
        resp = self.client.post(self.url, {**self.valid, "website": ""})
        self.assertEqual(ContactMessage.objects.count(), 0)

    @override_settings(FORM_RATE_LIMIT=2)
    def test_rate_limited(self):
        for i in range(2):
            self.client.post(self.url, {**self.valid, "email": f"a{i}@example.com", **spam_fields()})
        self.assertEqual(ContactMessage.objects.count(), 2)
        resp = self.client.post(self.url, {**self.valid, "email": "a9@example.com", **spam_fields()})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(ContactMessage.objects.count(), 2)
        self.assertContains(resp, "Too many")

    def test_csrf_enforced(self):
        client = self.client_class(enforce_csrf_checks=True)
        resp = client.post(self.url, {**self.valid, **spam_fields()})
        self.assertEqual(resp.status_code, 403)
