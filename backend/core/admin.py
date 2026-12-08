
from django.contrib import admin

from .models import SystemSetting, AuditLog


@admin.register(SystemSetting)
class SystemSettingAdmin(admin.ModelAdmin):

    list_display = ("key", "company", "updated_at")
    search_fields = ("key", "description")
    list_filter = ("company",)


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):

    list_display = (
        "created_at",
        "actor",
        "company",
        "action",
        "module",
        "object_type",
    )

    list_filter = ("action", "module", "company")
    search_fields = ("actor__email", "description", "object_type", "object_id")

    readonly_fields = (
        "id",
        "company",
        "actor",
        "action",
        "module",
        "description",
        "object_type",
        "object_id",
        "ip_address",
        "user_agent",
        "metadata",
        "created_at",
    )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
