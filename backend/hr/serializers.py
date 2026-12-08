
from rest_framework import serializers

from accounts.permissions.rbac import user_can_access_company
from accounts.models import User
from organizations.models import Company
from .models import Employee

from datetime import timedelta

from .models import (
    LeaveType,
    LeaveBalance,
    LeaveRequest,
)

from .models import AttendanceRecord

class EmployeeSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(read_only=True)
    company_name = serializers.CharField(source="company.name", read_only=True)
    branch_name = serializers.CharField(source="branch.name", read_only=True)
    department_name = serializers.CharField(
        source="department.name", read_only=True
    )
    team_name = serializers.CharField(source="team.name", read_only=True)
    position_title = serializers.CharField(
        source="position.title", read_only=True
    )
    manager_name = serializers.CharField(
        source="manager.full_name", read_only=True
    )
    user_email = serializers.EmailField(
        source="user.email", read_only=True
    )

    class Meta:
        model = Employee
        fields = [
            "id",
            "company",
            "company_name",
            "user",
            "user_email",
            "employee_number",
            "first_name",
            "last_name",
            "other_names",
            "full_name",
            "work_email",
            "personal_email",
            "phone",
            "branch",
            "branch_name",
            "department",
            "department_name",
            "team",
            "team_name",
            "position",
            "position_title",
            "manager",
            "manager_name",
            "employment_type",
            "employment_status",
            "date_hired",
            "probation_end_date",
            "date_of_birth",
            "address",
            "emergency_contact_name",
            "emergency_contact_phone",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]

    def validate_company(self, company):
        request = self.context.get("request")
        if request and not user_can_access_company(
            request.user,
            "employee_manage",
            company.id,
        ):
            raise serializers.ValidationError(
                "You cannot manage employees in this company."
            )

        return company

    def validate(self, attrs):
        instance = getattr(self, "instance", None)

        company = attrs.get(
            "company",
            instance.company if instance else None,
        )
        branch = attrs.get(
            "branch",
            instance.branch if instance else None,
        )
        department = attrs.get(
            "department",
            instance.department if instance else None,
        )
        team = attrs.get(
            "team",
            instance.team if instance else None,
        )
        position = attrs.get(
            "position",
            instance.position if instance else None,
        )
        manager = attrs.get(
            "manager",
            instance.manager if instance else None,
        )
        user = attrs.get(
            "user",
            instance.user if instance else None,
        )

        errors = {}

        if company is None:
            errors["company"] = "A company is required."

        if company:
            if branch and branch.company_id != company.id:
                errors["branch"] = "The branch must belong to the selected company."

            if department and department.company_id != company.id:
                errors["department"] = "The department must belong to the selected company."

            if position and position.company_id != company.id:
                errors["position"] = "The position must belong to the selected company."

            if team and team.department.company_id != company.id:
                errors["team"] = "The team must belong to the selected company."

            if manager and manager.company_id != company.id:
                errors["manager"] = "The manager must belong to the selected company."

        if team and department and team.department_id != department.id:
            errors["team"] = "The team must belong to the selected department."

        if user:
            existing = Employee.objects.filter(user=user)
            if instance:
                existing = existing.exclude(pk=instance.pk)

            if existing.exists():
                errors["user"] = "This login account is already linked to another employee."

        if errors:
            raise serializers.ValidationError(errors)

        return attrs


class LeaveTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = LeaveType
        fields = [
            "id",
            "company",
            "name",
            "code",
            "days_per_year",
            "requires_approval",
            "is_paid",
            "is_active",
        ]


class LeaveBalanceSerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(
        source="employee.full_name",
        read_only=True,
    )
    leave_type_name = serializers.CharField(
        source="leave_type.name",
        read_only=True,
    )
    remaining_days = serializers.DecimalField(
        max_digits=8,
        decimal_places=2,
        read_only=True,
    )

    class Meta:
        model = LeaveBalance
        fields = [
            "id",
            "employee",
            "employee_name",
            "leave_type",
            "leave_type_name",
            "year",
            "entitled_days",
            "carried_forward_days",
            "used_days",
            "remaining_days",
        ]


class LeaveRequestSerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(
        source="employee.full_name",
        read_only=True,
    )
    leave_type_name = serializers.CharField(
        source="leave_type.name",
        read_only=True,
    )

    class Meta:
        model = LeaveRequest
        fields = [
            "id",
            "employee",
            "employee_name",
            "leave_type",
            "leave_type_name",
            "start_date",
            "end_date",
            "requested_days",
            "reason",
            "status",
            "reviewed_by",
            "reviewed_at",
            "review_notes",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "requested_days",
            "status",
            "reviewed_by",
            "reviewed_at",
            "review_notes",
            "created_at",
        ]

    def validate(self, attrs):
        employee = attrs["employee"]
        leave_type = attrs["leave_type"]
        start_date = attrs["start_date"]
        end_date = attrs["end_date"]

        errors = {}

        if start_date > end_date:
            errors["end_date"] = "The end date cannot be before the start date."

        if employee.company_id != leave_type.company_id:
            errors["leave_type"] = (
                "This leave type does not belong to the employee's company."
            )

        if not employee.is_active:
            errors["employee"] = "Inactive employees cannot request leave."

        if start_date < employee.date_hired:
            errors["start_date"] = (
                "Leave cannot start before the employee's hiring date."
            )

        if start_date.year != end_date.year:
            errors["end_date"] = (
                "A leave request cannot cross calendar years. "
                "Submit separate requests for each year."
            )

        if errors:
            raise serializers.ValidationError(errors)

        # Count weekdays only. Public holidays are not yet excluded.
        days = 0
        current_date = start_date

        while current_date <= end_date:
            if current_date.weekday() < 5:
                days += 1
            current_date += timedelta(days=1)

        if days <= 0:
            raise serializers.ValidationError(
                "The selected period contains no working days."
            )

        overlapping = LeaveRequest.objects.filter(
            employee=employee,
            status__in=["PENDING", "APPROVED"],
            start_date__lte=end_date,
            end_date__gte=start_date,
        )

        if self.instance:
            overlapping = overlapping.exclude(pk=self.instance.pk)

        if overlapping.exists():
            raise serializers.ValidationError(
                "This request overlaps an existing pending or approved leave."
            )

        attrs["requested_days"] = days
        return attrs


class LeaveDecisionSerializer(serializers.Serializer):
    decision = serializers.ChoiceField(choices=["APPROVED", "REJECTED"])
    review_notes = serializers.CharField(
        required=False,
        allow_blank=True,
    )



class AttendanceRecordSerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(
        source="employee.full_name",
        read_only=True,
    )

    employee_number = serializers.CharField(
        source="employee.employee_number",
        read_only=True,
    )

    recorded_by_email = serializers.EmailField(
        source="recorded_by.email",
        read_only=True,
        allow_null=True,
    )

    class Meta:
        model = AttendanceRecord
        fields = [
            "id",
            "employee",
            "employee_name",
            "employee_number",
            "attendance_date",
            "clock_in",
            "clock_out",
            "schedule_day",
            "late_minutes",
            "worked_minutes",
            "overtime_minutes",
            "status",
            "notes",
            "recorded_by",
            "recorded_by_email",
            "created_at",
        ]

        read_only_fields = [
            "id",
            "schedule_day",
            "late_minutes",
            "worked_minutes",
            "overtime_minutes",
            "recorded_by",
            "created_at",
        ]

    def validate_employee(self, employee):
        request = self.context.get("request")

        if not employee.is_active:
            raise serializers.ValidationError(
                "Attendance cannot be recorded for an inactive employee."
            )

        if request and not user_can_access_company(
            request.user,
            "employee_manage",
            employee.company_id,
        ):
            raise serializers.ValidationError(
                "You cannot manage attendance for this employee's company."
            )

        if self.instance and employee.pk != self.instance.employee_id:
            raise serializers.ValidationError(
                "An attendance record cannot be reassigned to another employee."
            )

        return employee

    def validate(self, attrs):
        instance = self.instance

        clock_in = attrs.get(
            "clock_in",
            instance.clock_in if instance else None,
        )

        clock_out = attrs.get(
            "clock_out",
            instance.clock_out if instance else None,
        )

        employee = attrs.get(
            "employee",
            instance.employee if instance else None,
        )

        attendance_date = attrs.get(
            "attendance_date",
            instance.attendance_date if instance else None,
        )

        if clock_in and clock_out and clock_out < clock_in:
            raise serializers.ValidationError({
                "clock_out": "Clock-out cannot be earlier than clock-in."
            })

        if employee and attendance_date:
            duplicate = AttendanceRecord.objects.filter(
                employee=employee,
                attendance_date=attendance_date,
            )

            if instance:
                duplicate = duplicate.exclude(pk=instance.pk)

            if duplicate.exists():
                raise serializers.ValidationError({
                    "attendance_date": (
                        "An attendance record already exists for this employee on this date."
                    )
                })

        return attrs

