from django.contrib.auth.models import User
from django.core import mail
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.urls import reverse

from core.tests.helpers import spam_fields
from initiatives.models import Initiative, Programme

from .models import VolunteerApplication, VolunteerCategory


@override_settings(NOTIFICATION_EMAILS=["staff@example.com"])
class VolunteerFormTests(TestCase):
    url = reverse("volunteers:apply")

    def setUp(self):
        cache.clear()
        init = Initiative.objects.create(name="TFG", slug="tfg", intro="i")
        self.p1 = Programme.objects.create(initiative=init, title="P1", summary="s", description="d",
                                           status=Programme.Status.PUBLISHED)
        self.p2 = Programme.objects.create(initiative=init, title="P2", summary="s", description="d",
                                           status=Programme.Status.PUBLISHED)
        self.draft = Programme.objects.create(initiative=init, title="Draft", summary="s", description="d")
        self.cat = VolunteerCategory.objects.create(name="Mentorship")
        self.inactive = VolunteerCategory.objects.create(name="Old", is_active=False)
        self.valid = {
            "full_name": "Wanjiru", "email": "Wanjiru@Example.com", "phone": "0700000000",
            "programmes": [self.p1.pk, self.p2.pk], "category": self.cat.pk,
            "skills": "Teaching", "availability": "weekends", "message": "",
        }

    def test_form_lists_only_published_programmes_and_active_categories(self):
        resp = self.client.get(self.url)
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "P1")
        self.assertNotContains(resp, "Draft")
        self.assertContains(resp, "Mentorship")
        self.assertNotContains(resp, ">Old<")

    def test_programme_preselected_from_query_string(self):
        resp = self.client.get(self.url + f"?programme={self.p2.slug}")
        self.assertEqual(resp.context["form"].initial["programmes"], [self.p2.pk])
        self.assertContains(resp, "checked")

    def test_valid_submission_saves_m2m_and_emails(self):
        resp = self.client.post(self.url, {**self.valid, **spam_fields()})
        self.assertRedirects(resp, reverse("volunteers:thanks"))
        app = VolunteerApplication.objects.get()
        self.assertEqual(app.email, "wanjiru@example.com")  # lower-cased
        self.assertEqual(set(app.programmes.values_list("pk", flat=True)), {self.p1.pk, self.p2.pk})
        self.assertEqual(app.category, self.cat)
        self.assertEqual(app.status, "new")
        self.assertEqual(len(mail.outbox), 2)  # staff + applicant
        self.assertIn("wanjiru@example.com", mail.outbox[1].to)

    def test_cannot_pick_draft_programme(self):
        resp = self.client.post(self.url, {**self.valid, "programmes": [self.draft.pk], **spam_fields()})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(VolunteerApplication.objects.count(), 0)

    def test_required_fields(self):
        resp = self.client.post(self.url, {**spam_fields()})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(VolunteerApplication.objects.count(), 0)
        for f in ("full_name", "email", "phone", "skills", "availability", "category"):
            self.assertTrue(resp.context["form"].errors.get(f), f)

    def test_honeypot_blocks(self):
        self.client.post(self.url, {**self.valid, **spam_fields(), "website": "x"})
        self.assertEqual(VolunteerApplication.objects.count(), 0)

    def test_category_set_null_on_delete(self):
        self.client.post(self.url, {**self.valid, **spam_fields()})
        self.cat.delete()
        self.assertIsNone(VolunteerApplication.objects.get().category)

    def test_personal_data_not_on_public_pages(self):
        self.client.post(self.url, {**self.valid, **spam_fields()})
        for name in ("core:home", "initiatives:landing", "volunteers:apply"):
            self.assertNotContains(self.client.get(reverse(name)), "0700000000")


class VolunteerAdminTests(TestCase):
    def setUp(self):
        self.client.force_login(User.objects.create_superuser("admin", "a@example.com", "pass12345!"))
        self.app = VolunteerApplication.objects.create(full_name="A", email="a@example.com", phone="1",
                                                       skills="x", availability="flexible")

    def test_admin_list_and_status_action(self):
        resp = self.client.get(reverse("admin:volunteers_volunteerapplication_changelist"))
        self.assertContains(resp, "a@example.com")
        self.client.post(reverse("admin:volunteers_volunteerapplication_changelist"),
                         {"action": "mark_accepted", "_selected_action": [self.app.pk]})
        self.app.refresh_from_db()
        self.assertEqual(self.app.status, "accepted")
