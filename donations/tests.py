from decimal import Decimal

from django.contrib.auth.models import User
from django.db import IntegrityError
from django.test import TestCase
from django.urls import reverse

from core.models import SiteSettings
from initiatives.models import Initiative

from .models import Contribution


class ContributionTests(TestCase):
    def setUp(self):
        self.init = Initiative.objects.create(name="TFG", slug="tfg", intro="i")
        self.admin = User.objects.create_superuser("admin", "a@example.com", "pass12345!")

    def make(self, amount, status="pending", name=""):
        return Contribution.objects.create(initiative=self.init, amount=amount, status=status, contributor_name=name)

    def test_only_verified_count(self):
        self.make("100")
        self.make("250", "verified")
        self.make("999", "rejected")
        self.make("50", "verified")
        self.assertEqual(Contribution.objects.verified_total(), Decimal("300"))

    def test_mark_verified_records_user(self):
        c = self.make("10")
        c.mark_verified(self.admin)
        c.refresh_from_db()
        self.assertEqual(c.status, "verified")
        self.assertEqual(c.verified_by, self.admin)
        self.assertIsNotNone(c.verified_at)

    def test_verifier_deleted_sets_null_keeps_record(self):
        c = self.make("10")
        c.mark_verified(self.admin)
        self.admin.delete()
        c.refresh_from_db()
        self.assertIsNone(c.verified_by)
        self.assertEqual(c.status, "verified")

    def test_amount_must_be_positive(self):
        with self.assertRaises(IntegrityError):
            self.make("0")

    def test_public_page_shows_total_and_hides_donors(self):
        self.make("1000", "verified", name="Secret Donor")
        self.make("5000", "pending", name="Pending Person")
        s = SiteSettings.load()
        s.contribution_target = Decimal("4000")
        s.payment_number = "123456"
        s.save()
        resp = self.client.get(reverse("donations:contribute"))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "KES 1,000")
        self.assertContains(resp, "123456")
        self.assertContains(resp, "25% reached")
        self.assertNotContains(resp, "Secret Donor")
        self.assertNotContains(resp, "Pending Person")

    def test_admin_verify_action(self):
        c = self.make("10")
        self.client.force_login(self.admin)
        self.client.post(reverse("admin:donations_contribution_changelist"),
                         {"action": "verify", "_selected_action": [c.pk]})
        c.refresh_from_db()
        self.assertEqual(c.status, "verified")
        self.assertEqual(c.verified_by, self.admin)

    def test_admin_edit_status_to_verified_records_user(self):
        c = self.make("10")
        self.client.force_login(self.admin)
        self.client.post(reverse("admin:donations_contribution_change", args=[c.pk]), {
            "initiative": self.init.pk, "amount": "10", "reference": "", "contributed_on": str(c.contributed_on),
            "status": "verified", "contributor_name": "", "contributor_phone": "", "notes": "",
        })
        c.refresh_from_db()
        self.assertEqual(c.verified_by, self.admin)
