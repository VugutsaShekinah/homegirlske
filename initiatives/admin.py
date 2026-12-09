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
    # Django's own delete pages call get_deleted_objects(); anything we list in
    # `protected` makes the page explain why deletion is refused, for both the
    # single-object delete view and the bulk "delete selected" action.
    def get_deleted_objects(self, objs, request):
        to_delete, model_count, perms_needed, protected = super().get_deleted_objects(objs, request)
        for obj in objs:
            if isinstance(obj, Programme) and obj.has_related_records():
                protected.append(
                    f'Programme "{obj.title}" has volunteer applications linked to it. '
                    f"Set its status to Archived instead of deleting it."
                )
        return to_delete, model_count, perms_needed, protected

    def delete_model(self, request, obj):
        if obj.has_related_records():  # belt and braces
            self.message_user(request, f"{obj.title} was not deleted: archive it instead.", level=messages.ERROR)
            return
        super().delete_model(request, obj)

    def delete_queryset(self, request, queryset):
        queryset = queryset.exclude(pk__in=[p.pk for p in queryset if p.has_related_records()])
        super().delete_queryset(request, queryset)
