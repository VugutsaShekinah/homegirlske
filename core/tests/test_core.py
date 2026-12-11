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

    def test_official_identity_defaults(self):
        s = SiteSettings.load()
        self.assertEqual(s.tagline, "Good things happen when we come together.")
        self.assertEqual(s.email, "homegirlske@gmail.com")
        self.assertEqual(s.instagram_url, "https://www.instagram.com/HomeGirlsKE/")
        self.assertEqual(s.tiktok_url, "https://www.tiktok.com/@HomeGirlsKE")
        self.assertEqual(s.vision, "A connected, empowered community of women creating positive change.")
        self.assertIn("friendship, connection and shared experiences", s.story)
        self.assertIn("meaningful experiences, personal growth and collective impact", s.mission)
        # No invented contact details.
        self.assertEqual(s.phone, "")
        self.assertEqual(s.address, "")
        self.assertEqual(s.facebook_url, "")

    def test_objective_list_parses_title_and_text(self):
        s = SiteSettings.load()
        items = s.objective_list
        self.assertEqual([o["title"] for o in items], ["Connect", "Empower", "Experience", "Collaborate", "Impact"])
        self.assertEqual(items[0]["number"], 1)
        self.assertEqual(items[4]["text"], "Turn collective action into meaningful community change.")
        s.objectives = "No colon here\n\n  Spaced: with text  "
        self.assertEqual(s.objective_list[0], {"number": 1, "title": "", "text": "No colon here", "icon": "bi-people-fill"})
        self.assertEqual(s.objective_list[1]["title"], "Spaced")

    def test_social_links_include_handles(self):
        s = SiteSettings.load()
        links = {label: (url, handle) for label, url, _icon, handle in s.social_links}
        self.assertEqual(set(links), {"Instagram", "TikTok"})
        self.assertEqual(links["Instagram"][1], "@HomeGirlsKE")
        self.assertEqual(links["TikTok"][1], "@HomeGirlsKE")
        self.assertEqual(SiteSettings.handle_from_url("https://www.facebook.com/"), "")


class PublicPagesTests(TestCase):
    def setUp(self):
        cache.clear()

    def test_pages_load(self):
        for name in ("core:home", "core:about", "core:contact"):
            resp = self.client.get(reverse(name))
            self.assertEqual(resp.status_code, 200, name)
            self.assertContains(resp, "Together for Good")
            self.assertContains(resp, "Events")

    def test_homepage_shows_tagline_and_story(self):
        resp = self.client.get(reverse("core:home"))
        self.assertContains(resp, "Good things happen when we come together.")
        self.assertContains(resp, "HomeGirls KE is a community built on friendship")
        self.assertNotContains(resp, "placeholder-note")

    def test_about_page_shows_official_content(self):
        resp = self.client.get(reverse("core:about"))
        for text in (
            "HomeGirls KE is a community built on friendship, connection and shared experiences.",
            "A connected, empowered community of women creating positive change.",
            "To bring women together through meaningful experiences, personal growth and collective impact.",
            "Connect", "Empower", "Experience", "Collaborate", "Impact",
            "Build genuine friendships and meaningful networks.",
            "Turn collective action into meaningful community change.",
        ):
            self.assertContains(resp, text)
        self.assertNotContains(resp, "to be confirmed")

    def test_contact_details_and_social_links(self):
        for name in ("core:contact", "core:home"):
            resp = self.client.get(reverse(name))
            self.assertContains(resp, 'href="mailto:homegirlske@gmail.com"')
            self.assertContains(resp, 'href="https://www.instagram.com/HomeGirlsKE/"')
            self.assertContains(resp, 'href="https://www.tiktok.com/@HomeGirlsKE"')
            self.assertContains(resp, "@HomeGirlsKE")
            self.assertContains(resp, "HomeGirls KE on Instagram")
            self.assertContains(resp, "HomeGirls KE on TikTok")
            self.assertNotContains(resp, 'href="tel:')
            self.assertNotContains(resp, "Contact details to be confirmed")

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
