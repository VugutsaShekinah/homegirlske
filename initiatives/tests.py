from django.contrib.auth.models import User
from django.db.models import ProtectedError
from django.test import TestCase
from django.urls import reverse

from volunteers.models import VolunteerApplication

from .models import Initiative, Programme


def make_initiative():
    return Initiative.objects.create(name="Together for Good", slug="together-for-good", intro="Intro text")


class ProgrammeModelTests(TestCase):
    def setUp(self):
        self.initiative = make_initiative()

    def test_slug_generated_and_unique(self):
        a = Programme.objects.create(initiative=self.initiative, title="Girls Mentorship", summary="s", description="d")
        b = Programme.objects.create(initiative=self.initiative, title="Girls Mentorship", summary="s", description="d")
        self.assertEqual(a.slug, "girls-mentorship")
        self.assertEqual(b.slug, "girls-mentorship-2")

    def test_published_queryset(self):
        Programme.objects.create(initiative=self.initiative, title="Draft", summary="s", description="d")
        Programme.objects.create(initiative=self.initiative, title="Live", summary="s", description="d",
                                 status=Programme.Status.PUBLISHED)
        Programme.objects.create(initiative=self.initiative, title="Old", summary="s", description="d",
                                 status=Programme.Status.ARCHIVED)
        self.assertEqual(list(Programme.objects.published().values_list("title", flat=True)), ["Live"])

    def test_initiative_protected_while_programmes_exist(self):
        Programme.objects.create(initiative=self.initiative, title="P", summary="s", description="d")
        with self.assertRaises(ProtectedError):
            self.initiative.delete()

    def test_objective_list_splits_lines(self):
        p = Programme(objectives="One\n\nTwo \n")
        self.assertEqual(p.objective_list, ["One", "Two"])


class ProgrammeViewTests(TestCase):
    def setUp(self):
        self.initiative = make_initiative()
        self.live = Programme.objects.create(initiative=self.initiative, title="Live", summary="Live summary",
                                             description="d", status=Programme.Status.PUBLISHED)
        self.draft = Programme.objects.create(initiative=self.initiative, title="Secret draft", summary="s",
                                              description="d")

    def test_landing_shows_only_published(self):
        resp = self.client.get(reverse("initiatives:landing"))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Live summary")
        self.assertNotContains(resp, "Secret draft")

    def test_detail_published(self):
        resp = self.client.get(self.live.get_absolute_url())
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Apply to volunteer")

    def test_detail_draft_404(self):
        resp = self.client.get(reverse("initiatives:programme_detail", kwargs={"slug": self.draft.slug}))
        self.assertEqual(resp.status_code, 404)

    def test_homepage_highlights_published(self):
        resp = self.client.get(reverse("core:home"))
        self.assertContains(resp, "Live summary")
        self.assertNotContains(resp, "Secret draft")


class ProgrammeAdminProtectionTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser("admin", "a@example.com", "pass12345!")
        self.client.force_login(self.admin)
        self.initiative = make_initiative()
        self.prog = Programme.objects.create(initiative=self.initiative, title="P", summary="s", description="d")

    def test_programme_with_applications_cannot_be_deleted(self):
        app = VolunteerApplication.objects.create(full_name="A", email="a@example.com", phone="1",
                                                  skills="x", availability="flexible")
        app.programmes.add(self.prog)
        url = reverse("admin:initiatives_programme_delete", args=[self.prog.pk])
        resp = self.client.post(url, {"post": "yes"})
        self.assertEqual(resp.status_code, 200)  # explanation page, nothing deleted
        self.assertContains(resp, "Archived instead")
        self.assertTrue(Programme.objects.filter(pk=self.prog.pk).exists())

    def test_programme_without_applications_can_be_deleted(self):
        url = reverse("admin:initiatives_programme_delete", args=[self.prog.pk])
        resp = self.client.post(url, {"post": "yes"})
        self.assertEqual(resp.status_code, 302)
        self.assertFalse(Programme.objects.filter(pk=self.prog.pk).exists())

    def test_bulk_delete_action_skips_protected(self):
        protected = Programme.objects.create(initiative=self.initiative, title="Protected", summary="s", description="d")
        app = VolunteerApplication.objects.create(full_name="A", email="a@example.com", phone="1",
                                                  skills="x", availability="flexible")
        app.programmes.add(protected)
        url = reverse("admin:initiatives_programme_changelist")
        resp = self.client.post(url, {"action": "delete_selected", "_selected_action": [self.prog.pk, protected.pk], "post": "yes"})
        # The whole batch is refused with an explanation; nothing is deleted.
        self.assertContains(resp, "Archived instead")
        self.assertTrue(Programme.objects.filter(pk=protected.pk).exists())
        self.assertTrue(Programme.objects.filter(pk=self.prog.pk).exists())

    def test_admin_can_create_and_publish(self):
        url = reverse("admin:initiatives_programme_add")
        resp = self.client.post(url, {
            "initiative": self.initiative.pk, "title": "New Prog", "slug": "new-prog",
            "status": "published", "display_order": 1, "summary": "sum", "description": "desc",
            "objectives": "", "how_to_get_involved": "",
        })
        self.assertEqual(resp.status_code, 302)
        self.assertTrue(Programme.objects.published().filter(slug="new-prog").exists())
        self.assertContains(self.client.get(reverse("initiatives:landing")), "New Prog")
