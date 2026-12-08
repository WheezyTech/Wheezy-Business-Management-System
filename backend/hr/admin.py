
from django.contrib import admin
from django import forms
from django.db import models

from .models import (
    Employee,
    EmploymentContract,
    AttendanceRecord,
    LeaveType,
    LeaveBalance,
    LeaveRequest,
    WorkSchedule,
    WorkScheduleDay,
    EmployeeScheduleAssignment,
    PublicHoliday,
)


@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = (
        "employee_number",
        "first_name",
        "last_name",
        "company",
        "department",
        "position",
        "employment_type",
        "employment_status",
        "date_hired",
        "is_active",
    )

    list_filter = (
        "company",
        "branch",
        "department",
        "employment_type",
        "employment_status",
        "is_active",
    )

    search_fields = (
        "employee_number",
        "first_name",
        "last_name",
        "other_names",
        "work_email",
        "personal_email",
        "phone",
    )

    autocomplete_fields = (
        "user",
        "manager",
        "company",
        "branch",
        "department",
        "team",
        "position",
    )

    readonly_fields = (
        "id",
        "created_at",
        "updated_at",
    )

    date_hierarchy = "date_hired"
    list_per_page = 30

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(EmploymentContract)
class EmploymentContractAdmin(admin.ModelAdmin):
    list_display = (
        "contract_number",
        "employee",
        "contract_type",
        "start_date",
        "end_date",
        "salary_amount",
        "currency",
        "status",
    )

    list_filter = (
        "status",
        "contract_type",
        "currency",
        "start_date",
    )

    search_fields = (
        "contract_number",
        "employee__employee_number",
        "employee__first_name",
        "employee__last_name",
    )

    autocomplete_fields = ("employee",)
    formfield_overrides = {
        models.FileField: {"widget": forms.FileInput},
    }

    readonly_fields = (
        "id",
        "created_at",
    )

    date_hierarchy = "start_date"
    list_per_page = 30

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(AttendanceRecord)
class AttendanceRecordAdmin(admin.ModelAdmin):
    list_display = (
        "employee",
        "attendance_date",
        "clock_in",
        "clock_out",
        "status",
        "late_minutes",
        "worked_minutes",
        "overtime_minutes",
    )

    list_filter = (
        "status",
        "attendance_date",
        "employee__company",
        "employee__department",
    )

    search_fields = (
        "employee__employee_number",
        "employee__first_name",
        "employee__last_name",
    )

    autocomplete_fields = (
        "employee",
        "recorded_by",
        "schedule_day",
    )

    readonly_fields = (
        "id",
        "created_at",
    )

    date_hierarchy = "attendance_date"
    list_per_page = 50

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(LeaveType)
class LeaveTypeAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "code",
        "company",
        "days_per_year",
        "requires_approval",
        "is_paid",
        "is_active",
    )

    list_filter = (
        "company",
        "requires_approval",
        "is_paid",
        "is_active",
    )

    search_fields = (
        "name",
        "code",
        "company__name",
    )

    readonly_fields = ("id",)


@admin.register(LeaveBalance)
class LeaveBalanceAdmin(admin.ModelAdmin):
    list_display = (
        "employee",
        "leave_type",
        "year",
        "entitled_days",
        "carried_forward_days",
        "used_days",
        "remaining_days_display",
    )

    list_filter = (
        "year",
        "leave_type",
        "employee__company",
    )

    search_fields = (
        "employee__employee_number",
        "employee__first_name",
        "employee__last_name",
    )

    autocomplete_fields = (
        "employee",
        "leave_type",
    )

    readonly_fields = ("id",)

    def remaining_days_display(self, obj):
        return obj.remaining_days

    remaining_days_display.short_description = "Remaining days"


@admin.register(LeaveRequest)
class LeaveRequestAdmin(admin.ModelAdmin):
    list_display = (
        "employee",
        "leave_type",
        "start_date",
        "end_date",
        "requested_days",
        "status",
        "reviewed_by",
        "created_at",
    )

    list_filter = (
        "status",
        "leave_type",
        "start_date",
        "employee__company",
    )

    search_fields = (
        "employee__employee_number",
        "employee__first_name",
        "employee__last_name",
        "reason",
    )

    autocomplete_fields = (
        "employee",
        "leave_type",
        "reviewed_by",
    )

    readonly_fields = (
        "id",
        "requested_days",
        "reviewed_by",
        "reviewed_at",
        "created_at",
    )

    date_hierarchy = "start_date"
    list_per_page = 30

    def has_delete_permission(self, request, obj=None):
        return False


class WorkScheduleDayInline(admin.TabularInline):
    model = WorkScheduleDay
    extra = 1


@admin.register(WorkSchedule)
class WorkScheduleAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "company",
        "is_active",
        "created_at",
    )

    list_filter = (
        "company",
        "is_active",
    )

    search_fields = (
        "name",
        "company__name",
    )

    inlines = [WorkScheduleDayInline]
    readonly_fields = ("id", "created_at")


@admin.register(WorkScheduleDay)
class WorkScheduleDayAdmin(admin.ModelAdmin):
    list_display = ("schedule", "weekday", "start_time", "end_time")
    list_filter = ("weekday", "schedule__company")
    search_fields = ("schedule__name",)


@admin.register(EmployeeScheduleAssignment)
class EmployeeScheduleAssignmentAdmin(admin.ModelAdmin):
    list_display = (
        "employee",
        "schedule",
        "effective_from",
        "effective_to",
        "assigned_by",
    )

    list_filter = (
        "schedule__company",
        "schedule",
    )

    search_fields = (
        "employee__employee_number",
        "employee__first_name",
        "employee__last_name",
        "schedule__name",
    )

    autocomplete_fields = (
        "employee",
        "schedule",
        "assigned_by",
    )

    readonly_fields = (
        "id",
        "created_at",
    )


@admin.register(PublicHoliday)
class PublicHolidayAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "company",
        "holiday_date",
        "is_active",
    )

    list_filter = (
        "company",
        "is_active",
        "holiday_date",
    )

    search_fields = (
        "name",
        "company__name",
    )

    readonly_fields = ("id",)
    date_hierarchy = "holiday_date"
