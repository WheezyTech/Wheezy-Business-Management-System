
from django.contrib import admin

from .models import Company, Branch, Department, Team, Position


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):

    list_display = ("name", "legal_name", "email", "country", "is_active")
    search_fields = ("name", "legal_name", "registration_number")
    list_filter = ("country", "is_active")


@admin.register(Branch)
class BranchAdmin(admin.ModelAdmin):

    list_display = ("name", "company", "code", "is_head_office", "is_active")
    list_filter = ("company", "is_head_office", "is_active")
    search_fields = ("name", "code")


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):

    list_display = ("name", "company", "code", "manager", "is_active")
    list_filter = ("company", "is_active")
    search_fields = ("name", "code")


@admin.register(Team)
class TeamAdmin(admin.ModelAdmin):

    list_display = ("name", "department", "team_leader", "is_active")
    list_filter = ("department", "is_active")
    search_fields = ("name",)


@admin.register(Position)
class PositionAdmin(admin.ModelAdmin):

    list_display = ("title", "company", "department", "is_active")
    list_filter = ("company", "department", "is_active")
    search_fields = ("title",)
