from django.contrib import admin

from .models import VolunteerApplication, VolunteerCategory


@admin.register(VolunteerCategory)
class VolunteerCategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "is_active", "display_order")
    list_editable = ("is_active", "display_order")


@admin.register(VolunteerApplication)
class VolunteerApplicationAdmin(admin.ModelAdmin):
    list_display = ("full_name", "email", "category", "availability", "status", "submitted_at")
    list_filter = ("status", "category", "availability", "programmes", "submitted_at")
    search_fields = ("full_name", "email", "phone", "skills")
    filter_horizontal = ("programmes",)
    readonly_fields = ("full_name", "email", "phone", "skills", "availability", "message", "submitted_at")
    fieldsets = (
        ("Applicant", {"fields": ("full_name", "email", "phone", "submitted_at")}),
        ("Interests", {"fields": ("programmes", "category", "skills", "availability", "message")}),
        ("Processing", {"fields": ("status", "admin_notes")}),
    )
    actions = ["mark_contacted", "mark_accepted", "mark_declined"]

    def has_add_permission(self, request):
        return False  # applications only arrive via the public form

    @admin.action(description="Mark as contacted")
    def mark_contacted(self, request, queryset):
        queryset.update(status=VolunteerApplication.Status.CONTACTED)

    @admin.action(description="Mark as accepted")
    def mark_accepted(self, request, queryset):
        queryset.update(status=VolunteerApplication.Status.ACCEPTED)

    @admin.action(description="Mark as declined")
    def mark_declined(self, request, queryset):
        queryset.update(status=VolunteerApplication.Status.DECLINED)
