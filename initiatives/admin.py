from django.contrib import admin, messages

from .models import Initiative, Programme


class ProgrammeInline(admin.TabularInline):
    model = Programme
    fields = ("title", "status", "display_order")
    extra = 0
    show_change_link = True


@admin.register(Initiative)
class InitiativeAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "is_active")
    prepopulated_fields = {"slug": ("name",)}
    inlines = [ProgrammeInline]


@admin.register(Programme)
class ProgrammeAdmin(admin.ModelAdmin):
    list_display = ("title", "initiative", "status", "display_order", "updated_at")
    list_filter = ("status", "initiative")
    list_editable = ("status", "display_order")
    search_fields = ("title", "summary", "description")
    prepopulated_fields = {"slug": ("title",)}
    readonly_fields = ("created_at", "updated_at")
    actions = ["publish", "unpublish", "archive"]
    fieldsets = (
        (None, {"fields": ("initiative", "title", "slug", "status", "display_order", "cover_image")}),
        ("Content", {"fields": ("summary", "description", "objectives", "how_to_get_involved")}),
        ("Timestamps", {"fields": ("created_at", "updated_at"), "classes": ("collapse",)}),
    )

    @admin.action(description="Publish selected programmes")
    def publish(self, request, queryset):
        queryset.update(status=Programme.Status.PUBLISHED)

    @admin.action(description="Unpublish (set to draft)")
    def unpublish(self, request, queryset):
        queryset.update(status=Programme.Status.DRAFT)

    @admin.action(description="Archive selected programmes")
    def archive(self, request, queryset):
        queryset.update(status=Programme.Status.ARCHIVED)

    # ---- Deletion protection: archive instead when history exists ----
    def has_delete_permission(self, request, obj=None):
        if obj is not None and obj.has_related_records():
            return False
        return super().has_delete_permission(request, obj)

    def delete_queryset(self, request, queryset):
        protected = [p for p in queryset if p.has_related_records()]
        if protected:
            names = ", ".join(p.title for p in protected)
            self.message_user(
                request,
                f"Not deleted (have volunteer applications): {names}. Archive them instead.",
                level=messages.ERROR,
            )
            queryset = queryset.exclude(pk__in=[p.pk for p in protected])
        super().delete_queryset(request, queryset)
