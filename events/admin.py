from django.contrib import admin

from .models import Event, EventRegistration


class RegistrationInline(admin.TabularInline):
    model = EventRegistration
    fields = ("full_name", "email", "phone", "status", "submitted_at")
    readonly_fields = ("full_name", "email", "phone", "submitted_at")
    extra = 0
    can_delete = False


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ("title", "starts_at", "venue", "is_published", "registration_open",
                    "registration_closes_at", "registration_count", "status_label")
    list_filter = ("is_published", "registration_open", "starts_at")
    list_editable = ("is_published", "registration_open")
    search_fields = ("title", "description", "venue")
    prepopulated_fields = {"slug": ("title",)}
    date_hierarchy = "starts_at"
    inlines = [RegistrationInline]
    actions = ["publish", "unpublish", "close_registration", "open_registration"]
    fieldsets = (
        (None, {"fields": ("title", "slug", "poster", "is_published")}),
        ("When and where", {"fields": ("starts_at", "ends_at", "venue")}),
        ("Content", {"fields": ("description", "extra_info")}),
        ("Registration", {"fields": ("registration_open", "registration_closes_at")}),
    )

    @admin.display(description="Registrations")
    def registration_count(self, obj):
        return obj.active_registration_count

    @admin.display(description="Status")
    def status_label(self, obj):
        return obj.registration_status_label

    @admin.action(description="Publish selected events")
    def publish(self, request, queryset):
        queryset.update(is_published=True)

    @admin.action(description="Unpublish selected events")
    def unpublish(self, request, queryset):
        queryset.update(is_published=False)

    @admin.action(description="Close registration")
    def close_registration(self, request, queryset):
        queryset.update(registration_open=False)

    @admin.action(description="Open registration")
    def open_registration(self, request, queryset):
        queryset.update(registration_open=True)

    # Deleting an event that has registrations is refused automatically:
    # EventRegistration.event uses on_delete=PROTECT, and Django Admin shows
    # the protected registrations on the delete page instead of deleting.


@admin.register(EventRegistration)
class EventRegistrationAdmin(admin.ModelAdmin):
    list_display = ("full_name", "event", "email", "phone", "status", "submitted_at")
    list_filter = ("status", "event", "submitted_at")
    search_fields = ("full_name", "email", "phone")
    readonly_fields = ("event", "full_name", "email", "phone", "notes", "submitted_at")
    actions = ["confirm", "cancel"]

    def has_add_permission(self, request):
        return False

    @admin.action(description="Confirm selected registrations")
    def confirm(self, request, queryset):
        queryset.update(status=EventRegistration.Status.CONFIRMED)

    @admin.action(description="Cancel selected registrations")
    def cancel(self, request, queryset):
        queryset.update(status=EventRegistration.Status.CANCELLED)
