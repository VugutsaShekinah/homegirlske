"""
core models: site-wide settings and contact messages.

SiteSettings is a *singleton*: exactly one row ever exists. Admins edit that
row; they never create a second one. See SiteSettings.save() and .load().
"""

from urllib.parse import urlparse

from django.core.cache import cache
from django.db import models

# Official identity supplied by HomeGirls KE (December 2026). These are the
# *defaults* for a fresh database; admins can still edit every value.
OFFICIAL_TAGLINE = "Good things happen when we come together."
OFFICIAL_EMAIL = "homegirlske@gmail.com"
OFFICIAL_INSTAGRAM_URL = "https://www.instagram.com/HomeGirlsKE/"
OFFICIAL_TIKTOK_URL = "https://www.tiktok.com/@HomeGirlsKE"
OFFICIAL_STORY = (
    "HomeGirls KE is a community built on friendship, connection and shared experiences. "
    "We create spaces where women connect, grow, support one another and make meaningful memories."
)
OFFICIAL_VISION = "A connected, empowered community of women creating positive change."
OFFICIAL_MISSION = (
    "To bring women together through meaningful experiences, personal growth and collective impact."
)
OFFICIAL_OBJECTIVES = "\n".join([
    "Connect: Build genuine friendships and meaningful networks.",
    "Empower: Create opportunities for learning, growth and mentorship.",
    "Experience: Create memorable moments through events and shared activities.",
    "Collaborate: Build partnerships and opportunities that uplift women.",
    "Impact: Turn collective action into meaningful community change.",
])
OBJECTIVE_ICONS = ["bi-people-fill", "bi-lightbulb-fill", "bi-stars", "bi-diagram-3-fill", "bi-globe-africa"]


class SiteSettings(models.Model):
    """Organisation-wide values that admins may change without code edits."""

    SINGLETON_ID = 1
    CACHE_KEY = "site_settings"

    organisation_name = models.CharField(max_length=120, default="HomeGirls KE")
    tagline = models.CharField(
        max_length=200, blank=True, default=OFFICIAL_TAGLINE,
        help_text="Short line shown in the homepage hero and the footer.",
    )
    email = models.EmailField(blank=True, default=OFFICIAL_EMAIL)
    phone = models.CharField(max_length=40, blank=True)
    address = models.CharField(max_length=255, blank=True)

    # About Us content (shown on the About page; the story also on the homepage).
    story = models.TextField(
        "Our story", blank=True, default=OFFICIAL_STORY,
        help_text="Who HomeGirls KE is. Shown on the About page and in the homepage 'Who we are' section.",
    )
    vision = models.TextField(blank=True, default=OFFICIAL_VISION)
    mission = models.TextField(blank=True, default=OFFICIAL_MISSION)
    objectives = models.TextField(
        blank=True, default=OFFICIAL_OBJECTIVES,
        help_text="One objective per line as 'Title: description', e.g. 'Connect: Build genuine friendships.'",
    )

    facebook_url = models.URLField(blank=True)
    instagram_url = models.URLField(blank=True, default=OFFICIAL_INSTAGRAM_URL)
    tiktok_url = models.URLField(blank=True, default=OFFICIAL_TIKTOK_URL)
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
    def objective_list(self):
        """Parse `objectives` into dicts: number, title, text, icon.

        Each non-empty line is split on the first colon. A line without a
        colon becomes text with no title. Icons cycle through OBJECTIVE_ICONS.
        """
        items = []
        for line in self.objectives.splitlines():
            line = line.strip()
            if not line:
                continue
            title, sep, text = line.partition(":")
            if not sep:
                title, text = "", title
            n = len(items)
            items.append({
                "number": n + 1,
                "title": title.strip(),
                "text": text.strip(),
                "icon": OBJECTIVE_ICONS[n % len(OBJECTIVE_ICONS)],
            })
        return items

    @staticmethod
    def handle_from_url(url):
        """'@HomeGirlsKE' from an Instagram/TikTok-style profile URL, else ''."""
        segments = [s for s in urlparse(url).path.split("/") if s]
        if not segments:
            return ""
        return "@" + segments[-1].lstrip("@")

    @property
    def social_links(self):
        """List of (label, url, icon-class, handle) for templates; only filled-in ones."""
        pairs = [
            ("Facebook", self.facebook_url, "bi-facebook"),
            ("Instagram", self.instagram_url, "bi-instagram"),
            ("TikTok", self.tiktok_url, "bi-tiktok"),
            ("X", self.x_url, "bi-twitter-x"),
            ("LinkedIn", self.linkedin_url, "bi-linkedin"),
            ("YouTube", self.youtube_url, "bi-youtube"),
        ]
        return [
            (label, url, icon, self.handle_from_url(url) if label in ("Instagram", "TikTok", "X") else "")
            for label, url, icon in pairs if url
        ]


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
