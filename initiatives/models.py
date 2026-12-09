"""
initiatives models: the Together for Good initiative and its programmes.

One Initiative has many Programmes (one-to-many via Programme.initiative).
Only programmes with status=PUBLISHED are shown to the public.
"""

from django.db import models
from django.urls import reverse
from django.utils.text import slugify


class Initiative(models.Model):
    """An umbrella initiative such as Together for Good."""

    name = models.CharField(max_length=120)
    slug = models.SlugField(unique=True, help_text="URL name, e.g. together-for-good")
    tagline = models.CharField(max_length=200, blank=True)
    intro = models.TextField(help_text="Opening paragraph(s) on the landing page.")
    purpose = models.TextField(blank=True)
    objectives = models.TextField(
        blank=True, help_text="One objective per line; shown as a list."
    )
    hero_image = models.ImageField(upload_to="initiatives/", blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("initiatives:landing")

    @property
    def objective_list(self):
        return [line.strip() for line in self.objectives.splitlines() if line.strip()]


class ProgrammeQuerySet(models.QuerySet):
    def published(self):
        return self.filter(status=Programme.Status.PUBLISHED)


class Programme(models.Model):
    """A single programme under an initiative."""

    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        PUBLISHED = "published", "Published"
        ARCHIVED = "archived", "Archived"

    initiative = models.ForeignKey(
        Initiative, on_delete=models.PROTECT, related_name="programmes"
    )
    title = models.CharField(max_length=150)
    slug = models.SlugField(unique=True, blank=True, help_text="Leave blank to generate from the title.")
    summary = models.CharField(
        max_length=300, help_text="One or two sentences shown on the programme card."
    )
    description = models.TextField(help_text="Full description shown on the detail page.")
    objectives = models.TextField(blank=True, help_text="One objective per line.")
    how_to_get_involved = models.TextField(
        blank=True, help_text="Participation / volunteering information."
    )
    cover_image = models.ImageField(upload_to="programmes/", blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.DRAFT)
    display_order = models.PositiveIntegerField(
        default=0, help_text="Lower numbers appear first."
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = ProgrammeQuerySet.as_manager()

    class Meta:
        ordering = ["display_order", "title"]

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.title)[:50] or "programme"
            slug, n = base, 2
            while Programme.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug, n = f"{base}-{n}", n + 1
            self.slug = slug
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("initiatives:programme_detail", kwargs={"slug": self.slug})

    @property
    def is_published(self):
        return self.status == self.Status.PUBLISHED

    @property
    def objective_list(self):
        return [line.strip() for line in self.objectives.splitlines() if line.strip()]

    def has_related_records(self):
        """True when deleting this programme would orphan applications or money records."""
        return self.volunteer_applications.exists()
