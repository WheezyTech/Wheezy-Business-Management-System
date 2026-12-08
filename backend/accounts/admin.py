
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import (
    User,
    Role,
    AccessPermission,
    RolePermission,
    UserRole,
)


@admin.register(User)
class CustomUserAdmin(UserAdmin):

    ordering = ("email",)

    list_display = (
        "email",
        "first_name",
        "last_name",
        "is_active",
        "is_staff",
        "email_verified",
    )

    list_filter = (
        "is_active",
        "is_staff",
        "is_superuser",
        "email_verified",
        "phone_verified",
    )

    search_fields = ("email", "first_name", "last_name", "phone")

    fieldsets = (
        ("Account", {
            "fields": (
                "email",
                "password",
            )
        }),
        ("Personal information", {
            "fields": (
                "first_name",
                "last_name",
                "phone",
            )
        }),
        ("Verification", {
            "fields": (
                "email_verified",
                "phone_verified",
            )
        }),
        ("Permissions", {
            "fields": (
                "is_active",
                "is_staff",
                "is_superuser",
                "groups",
                "user_permissions",
            )
        }),
        ("Dates", {
            "fields": (
                "last_login",
                "date_joined",
                "updated_at",
            )
        }),
    )

    readonly_fields = ("last_login", "date_joined", "updated_at")

    add_fieldsets = (
        ("Create account", {
            "classes": ("wide",),
            "fields": (
                "email",
                "first_name",
                "last_name",
                "password1",
                "password2",
                "is_active",
                "is_staff",
            ),
        }),
    )


class RolePermissionInline(admin.TabularInline):
    model = RolePermission
    extra = 1


@admin.register(Role)
class RoleAdmin(admin.ModelAdmin):

    list_display = (
        "name",
        "code",
        "is_system_role",
        "is_active",
    )

    search_fields = ("name", "code")
    list_filter = ("is_system_role", "is_active")

    inlines = [RolePermissionInline]


@admin.register(AccessPermission)
class AccessPermissionAdmin(admin.ModelAdmin):

    list_display = ("name", "module", "codename")
    list_filter = ("module",)
    search_fields = ("name", "codename", "module")


@admin.register(RolePermission)
class RolePermissionAdmin(admin.ModelAdmin):

    list_display = ("role", "permission")
    list_filter = ("role", "permission__module")


@admin.register(UserRole)
class UserRoleAdmin(admin.ModelAdmin):

    list_display = ("user", "role", "company", "assigned_at", "assigned_by")

    list_filter = ("role", "company")

    search_fields = (
        "user__email",
        "role__name",
        "company__name",
    )

    readonly_fields = ("assigned_at",)
