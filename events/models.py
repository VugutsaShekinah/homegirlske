"""
events models: events and public registrations (RSVPs).

Registration is OPEN when: the event is published, the admin switch is on, and
the closing date is empty or still in the future. There is deliberately no
capacity limit (organisational decision, 2026-12-09).
"""

from django.db import models
from django.urls import reverse
from django.utils import timezone
from django.utils.text import slugify


class EventQuerySet(models.QuerySet):
    def published(self):
        return self.filter(is_published=True)

    def upcoming(self):
        return self.published().filter(ends_at__gte=timezone.now()).order_by("starts_at")

    def past(self):
        return self.published().filter(ends_at__lt=timezone.now()).order_by("-starts_at")


class Event(models.Model):
    title = models.CharField(max_length=150)
    slug = models.SlugField(unique=True, blank=True, help_text="Leave blank to generate from the title.")
    description = models.TextField()
    starts_at = models.DateTimeField()
    ends_at = models.DateTimeField(help_text="Defaults to two hours after the start if left blank.", blank=True, null=True)
    venue = models.CharField(max_length=200)
    poster = models.ImageField(upload_to="events/", blank=True)
    is_published = models.BooleanField(default=False)
    registration_open = models.BooleanField(
        default=True, help_text="Switch off to close registration manually."
    )
    registration_closes_at = models.DateTimeField(
        null=True, blank=True, help_text="Optional. Registration closes automatically at this time."
    )
    extra_info = models.TextField(
        "Additional information", blank=True,
        help_text="What to bring, dress code, directions, etc.",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = EventQuerySet.as_manager()

    class Meta:
        ordering = ["starts_at"]

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if self.ends_at is None and self.starts_at:
            self.ends_at = self.starts_at + timezone.timedelta(hours=2)
        if not self.slug:
            base = slugify(self.title)[:50] or "event"
            slug, n = base, 2
            while Event.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug, n = f"{base}-{n}", n + 1
            self.slug = slug
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("events:detail", kwargs={"slug": self.slug})

    @property
    def is_past(self):
        return self.ends_at is not None and self.ends_at < timezone.now()

    @property
    def is_registration_open(self):
        """Computed, never stored, so it can't go stale."""
        if not self.is_published or not self.registration_open or self.is_past:
            return False
        if self.registration_closes_at and self.registration_closes_at <= timezone.now():
            return False
        return True

    @property
    def registration_status_label(self):
        if self.is_past:
            return "Event has ended"
        if self.is_registration_open:
            return "Registration open"
        return "Registration closed"

    @property
    def active_registration_count(self):
        """Registrations that count for planning: everything except cancelled."""
        return self.registrations.exclude(status=EventRegistration.Status.CANCELLED).count()


class EventRegistration(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        CONFIRMED = "confirmed", "Confirmed"
        CANCELLED = "cancelled", "Cancelled"

    event = models.ForeignKey(Event, on_delete=models.PROTECT, related_name="registrations")
    full_name = models.CharField(max_length=120)
    email = models.EmailField()
    phone = models.CharField(max_length=40)
    notes = models.TextField("Additional information", blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    submitted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-submitted_at"]
        constraints = [
            # One registration per email address per event. Email is lower-cased
            # in the form before saving so case differences can't bypass this.
            models.UniqueConstraint(fields=["event", "email"], name="unique_registration_per_event_email"),
        ]

    def __str__(self):
        return f"{self.full_name} for {self.event}"
