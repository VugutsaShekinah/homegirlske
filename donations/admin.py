from django.contrib import admin
from django.utils import timezone

from .models import Contribution


@admin.register(Contribution)
class ContributionAdmin(admin.ModelAdmin):
    list_display = ("contributed_on", "amount", "reference", "status", "verified_by", "verified_at")
    list_filter = ("status", "initiative", "contributed_on")
    search_fields = ("reference", "contributor_name", "contributor_phone")
    readonly_fields = ("verified_by", "verified_at", "created_at")
    date_hierarchy = "contributed_on"
    actions = ["verify", "reject"]
    fieldsets = (
        (None, {"fields": ("initiative", "amount", "reference", "contributed_on", "status")}),
        ("Contributor (private)", {"fields": ("contributor_name", "contributor_phone")}),
        ("Verification", {"fields": ("verified_by", "verified_at", "notes", "created_at")}),
    )

    def save_model(self, request, obj, form, change):
        # Record who verified, whether via the action or by editing the status field.
        if obj.status == Contribution.Status.VERIFIED and obj.verified_at is None:
            obj.verified_by = request.user
            obj.verified_at = timezone.now()
        elif obj.status != Contribution.Status.VERIFIED:
            obj.verified_by = None
            obj.verified_at = None
        super().save_model(request, obj, form, change)

    @admin.action(description="Verify selected contributions")
    def verify(self, request, queryset):
        for c in queryset.exclude(status=Contribution.Status.VERIFIED):
            c.mark_verified(request.user)

    @admin.action(description="Reject selected contributions")
    def reject(self, request, queryset):
        queryset.update(status=Contribution.Status.REJECTED, verified_by=None, verified_at=None)
