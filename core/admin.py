from django.contrib import admin
from django.http import HttpResponseRedirect
from django.urls import reverse

from .models import ContactMessage, SiteSettings


@admin.register(SiteSettings)
class SiteSettingsAdmin(admin.ModelAdmin):
    """Singleton admin: the list page jumps straight to the one edit form."""

    fieldsets = (
        ("Organisation", {"fields": ("organisation_name", "tagline", "email", "phone", "address")}),
        ("About us", {
            "fields": ("story", "vision", "mission", "objectives"),
            "description": "Shown on the About page. The story also appears in the homepage 'Who we are' section.",
        }),
        ("Social media", {"fields": ("facebook_url", "instagram_url", "tiktok_url", "x_url", "linkedin_url", "youtube_url")}),
        ("Contributions", {"fields": ("payment_number", "payment_instructions", "contribution_target")}),
        ("Events", {"fields": ("calendar_default_year",)}),
    )

    def has_add_permission(self, request):
        return not SiteSettings.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False

    def changelist_view(self, request, extra_context=None):
        obj = SiteSettings.load()
        return HttpResponseRedirect(reverse("admin:core_sitesettings_change", args=[obj.pk]))


@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ("subject", "name", "email", "submitted_at", "is_read")
    list_filter = ("is_read", "submitted_at")
    search_fields = ("name", "email", "subject", "message")
    readonly_fields = ("name", "email", "subject", "message", "submitted_at")
    actions = ["mark_read"]

    @admin.action(description="Mark selected messages as read")
    def mark_read(self, request, queryset):
        queryset.update(is_read=True)

    def has_add_permission(self, request):
        return False  # messages only arrive via the public form
