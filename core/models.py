"""
core models: site-wide settings and contact messages.

SiteSettings is a *singleton*: exactly one row ever exists. Admins edit that
row; they never create a second one. See SiteSettings.save() and .load().
"""

from django.core.cache import cache
from django.db import models


class SiteSettings(models.Model):
    """Organisation-wide values that admins may change without code edits."""

    SINGLETON_ID = 1
    CACHE_KEY = "site_settings"

    organisation_name = models.CharField(max_length=120, default="HomeGirls KE")
    tagline = models.CharField(
        max_length=200, blank=True,
        help_text="Short line shown under the name in the hero and footer.",
    )
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=40, blank=True)
    address = models.CharField(max_length=255, blank=True)

    facebook_url = models.URLField(blank=True)
    instagram_url = models.URLField(blank=True)
    tiktok_url = models.URLField(blank=True)
    x_url = models.URLField("X (Twitter) URL", blank=True)
    linkedin_url = models.URLField(blank=True)
    youtube_url = models.URLField(blank=True)

    payment_number = models.CharField(
        max_length=40, blank=True,
        help_text="Official M-Pesa / Paybill / Till number. Leave blank until confirmed.",
    )
    payment_instructions = models.TextField(
        blank=True,
        help_text="Step-by-step instructions shown on the Contribute page.",
    )
    contribution_target = models.DecimalField(
        max_digits=12, decimal_places=2, null=True, blank=True,
        help_text="Optional fundraising target in KES. Leave blank to hide the progress bar.",
    )
    calendar_default_year = models.PositiveIntegerField(
        default=2027,
        help_text="Year the Events calendar opens on. Visitors can still browse other years.",
    )

    class Meta:
        verbose_name = "Site settings"
        verbose_name_plural = "Site settings"

    def __str__(self):
        return f"Site settings for {self.organisation_name}"

    def save(self, *args, **kwargs):
        # Force every save onto row 1 so a second row can never be created.
        self.pk = self.SINGLETON_ID
        super().save(*args, **kwargs)
        cache.delete(self.CACHE_KEY)

    def delete(self, *args, **kwargs):
        # Deleting the only settings row would break every page; refuse quietly.
        return None

    @classmethod
    def load(cls):
        """Return the single settings row, creating it with defaults on first use."""
        obj = cache.get(cls.CACHE_KEY)
        if obj is None:
            obj, _ = cls.objects.get_or_create(pk=cls.SINGLETON_ID)
            cache.set(cls.CACHE_KEY, obj, 300)
        return obj

    @property
    def social_links(self):
        """List of (label, url, icon-class) for templates; only filled-in ones."""
        pairs = [
            ("Facebook", self.facebook_url, "bi-facebook"),
            ("Instagram", self.instagram_url, "bi-instagram"),
            ("TikTok", self.tiktok_url, "bi-tiktok"),
            ("X", self.x_url, "bi-twitter-x"),
            ("LinkedIn", self.linkedin_url, "bi-linkedin"),
            ("YouTube", self.youtube_url, "bi-youtube"),
        ]
        return [p for p in pairs if p[1]]


class ContactMessage(models.Model):
    """A message sent through the public Contact form."""

    name = models.CharField(max_length=120)
    email = models.EmailField()
    subject = models.CharField(max_length=200)
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    submitted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-submitted_at"]

    def __str__(self):
        return f"{self.subject} from {self.name}"
