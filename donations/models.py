"""
donations models: manually recorded contributions and their verification.

Only VERIFIED contributions count towards the public total. Donor name and
phone are private and never rendered on public pages.
"""

from django.conf import settings
from django.db import models
from django.db.models import Sum
from django.utils import timezone


class ContributionQuerySet(models.QuerySet):
    def verified(self):
        return self.filter(status=Contribution.Status.VERIFIED)

    def verified_total(self):
        return self.verified().aggregate(total=Sum("amount"))["total"] or 0


class Contribution(models.Model):
    """A contribution recorded by staff from a payment they have seen."""

    class Status(models.TextChoices):
        PENDING = "pending", "Pending verification"
        VERIFIED = "verified", "Verified"
        REJECTED = "rejected", "Rejected"

    initiative = models.ForeignKey(
        "initiatives.Initiative", on_delete=models.PROTECT, related_name="contributions"
    )
    contributor_name = models.CharField(
        max_length=120, blank=True, help_text="Private. Never shown publicly."
    )
    contributor_phone = models.CharField(max_length=40, blank=True, help_text="Private.")
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    reference = models.CharField(
        max_length=60, blank=True, help_text="M-Pesa / bank transaction code."
    )
    contributed_on = models.DateField(default=timezone.localdate)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="verified_contributions", editable=False,
    )
    verified_at = models.DateTimeField(null=True, blank=True, editable=False)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    objects = ContributionQuerySet.as_manager()

    class Meta:
        ordering = ["-contributed_on", "-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(amount__gt=0), name="contribution_amount_positive"
            ),
        ]

    def __str__(self):
        return f"KES {self.amount} on {self.contributed_on} ({self.get_status_display()})"

    def mark_verified(self, user):
        self.status = self.Status.VERIFIED
        self.verified_by = user
        self.verified_at = timezone.now()
        self.save(update_fields=["status", "verified_by", "verified_at"])
