"""
Create the records the site needs on day one. Safe to run repeatedly.

    python manage.py seed_initial

Creates (only if missing):
- the SiteSettings row
- the "Together for Good" initiative with clearly labelled placeholder text
- placeholder volunteer categories (replace with official ones in the admin)
"""

from django.core.management.base import BaseCommand

from core.models import SiteSettings
from initiatives.models import Initiative
from volunteers.models import VolunteerCategory

PLACEHOLDER_CATEGORIES = [
    "Mentorship (placeholder)",
    "Events and logistics (placeholder)",
    "Communications and media (placeholder)",
    "Fundraising (placeholder)",
]


class Command(BaseCommand):
    help = "Create the initial SiteSettings, Together for Good initiative and placeholder categories."

    def handle(self, *args, **options):
        SiteSettings.load()
        self.stdout.write("Site settings row ready.")

        initiative, created = Initiative.objects.get_or_create(
            slug="together-for-good",
            defaults={
                "name": "Together for Good",
                "tagline": "[Tagline to be confirmed by HomeGirls KE]",
                "intro": "[Introduction to the Together for Good initiative to be confirmed by HomeGirls KE. "
                         "Edit this text under Initiatives in the admin.]",
                "purpose": "[Purpose to be confirmed.]",
                "objectives": "[Objective 1 to be confirmed]\n[Objective 2 to be confirmed]",
            },
        )
        self.stdout.write(("Created" if created else "Found") + f" initiative: {initiative.name}")

        for order, name in enumerate(PLACEHOLDER_CATEGORIES, start=1):
            _, created = VolunteerCategory.objects.get_or_create(name=name, defaults={"display_order": order})
            if created:
                self.stdout.write(f"Created category: {name}")
        self.stdout.write(self.style.SUCCESS("Seed complete."))
