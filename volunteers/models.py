"""
volunteers models: configurable categories and public volunteer applications.

VolunteerApplication <-> Programme is many-to-many: one applicant may pick
several programmes, and each programme is chosen by many applicants. Django
creates the join table volunteers_volunteerapplication_programmes for us.
"""

from django.db import models


class VolunteerCategory(models.Model):
    """A kind of volunteering, e.g. Mentorship, Logistics. Admin-configurable."""

    name = models.CharField(max_length=100, unique=True)
    description = models.CharField(max_length=250, blank=True)
    is_active = models.BooleanField(default=True)
    display_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["display_order", "name"]
        verbose_name_plural = "Volunteer categories"

    def __str__(self):
        return self.name


class VolunteerApplication(models.Model):
    """One submission of the public volunteer form. Personal data: staff only."""

    class Status(models.TextChoices):
        NEW = "new", "New"
        CONTACTED = "contacted", "Contacted"
        ACCEPTED = "accepted", "Accepted"
        DECLINED = "declined", "Declined"

    class Availability(models.TextChoices):
        WEEKDAYS = "weekdays", "Weekdays"
        WEEKENDS = "weekends", "Weekends"
        EVENINGS = "evenings", "Evenings"
        FLEXIBLE = "flexible", "Flexible"

    full_name = models.CharField(max_length=120)
    email = models.EmailField()
    phone = models.CharField(max_length=40)
    programmes = models.ManyToManyField(
        "initiatives.Programme", blank=True, related_name="volunteer_applications",
        help_text="Programmes the applicant is interested in.",
    )
    category = models.ForeignKey(
        VolunteerCategory, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="applications",
    )
    skills = models.TextField("Skills and interests")
    availability = models.CharField(max_length=20, choices=Availability.choices)
    message = models.TextField("Motivation", blank=True)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.NEW)
    admin_notes = models.TextField(blank=True)
    submitted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-submitted_at"]

    def __str__(self):
        return f"{self.full_name} ({self.get_status_display()})"
