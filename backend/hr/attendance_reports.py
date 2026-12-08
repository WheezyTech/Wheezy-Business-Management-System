
from datetime import date, datetime, timedelta
from uuid import UUID

from django.db.models import Sum
from django.utils import timezone
from django.utils.dateparse import parse_date

from rest_framework import status
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions.rbac import (
    HasModulePermission,
    filter_queryset_by_permission,
    user_can_access_company,
)

from .models import Employee, AttendanceRecord
from .serializers import AttendanceRecordSerializer
from .services.attendance import get_employee_schedule


PRESENT_STATUSES = ["PRESENT", "LATE", "REMOTE", "HALF_DAY"]


def get_report_employees(request):
    employees = Employee.objects.filter(
        is_active=True
    ).select_related(
        "company",
        "department",
        "branch",
    )

    employees = filter_queryset_by_permission(
        employees,
        request.user,
        "report_view",
        company_field="company_id",
    )

    company_id = request.query_params.get("company_id")

    if company_id:
        try:
            company_id = UUID(company_id)
        except (ValueError, TypeError):
            return None, Response(
                {"detail": "Invalid company_id."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not user_can_access_company(
            request.user,
            "report_view",
            company_id,
        ):
            raise PermissionDenied(
                "You cannot view reports for this company."
            )

        employees = employees.filter(company_id=company_id)

    return employees, None


class DailyAttendanceReportView(APIView):
    permission_classes = [HasModulePermission]
    permission_map = {"GET": "report_view"}

    def get(self, request):
        date_value = request.query_params.get("date")

        if date_value:
            report_date = parse_date(date_value)

            if not report_date:
                return Response(
                    {"detail": "Use date format YYYY-MM-DD."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
        else:
            report_date = timezone.localdate()

        employees, error_response = get_report_employees(request)

        if error_response:
            return error_response

        scheduled_employee_ids = set()
        absent_employees = []

        employee_list = list(employees)

        for employee in employee_list:
            schedule_day = get_employee_schedule(
                employee,
                report_date,
            )

            if not schedule_day:
                continue

            scheduled_employee_ids.add(employee.id)

        records = AttendanceRecord.objects.filter(
            attendance_date=report_date,
            employee_id__in=scheduled_employee_ids,
        ).select_related(
            "employee",
            "employee__department",
        )

        record_map = {
            record.employee_id: record
            for record in records
        }

        for employee in employee_list:
            if employee.id not in scheduled_employee_ids:
                continue

            record = record_map.get(employee.id)

            if not record or record.status == "ABSENT":
                absent_employees.append({
                    "employee_id": str(employee.id),
                    "employee_number": employee.employee_number,
                    "employee_name": employee.full_name,
                    "department": (
                        employee.department.name
                        if employee.department else None
                    ),
                })

        present_count = sum(
            1 for record in record_map.values()
            if record.status in PRESENT_STATUSES
        )

        late_count = sum(
            1 for record in record_map.values()
            if record.status == "LATE"
        )

        return Response({
            "date": report_date.isoformat(),
            "expected_employees": len(scheduled_employee_ids),
            "present": present_count,
            "late": late_count,
            "absent": len(absent_employees),
            "attendance_records": AttendanceRecordSerializer(
                records,
                many=True,
                context={"request": request},
            ).data,
            "absent_employees": absent_employees,
        })


class MonthlyAttendanceReportView(APIView):
    permission_classes = [HasModulePermission]
    permission_map = {"GET": "report_view"}

    def get(self, request):
        month_value = request.query_params.get("month")

        if month_value:
            try:
                month_start = datetime.strptime(
                    month_value,
                    "%Y-%m",
                ).date()
            except ValueError:
                return Response(
                    {"detail": "Use month format YYYY-MM."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
        else:
            month_start = timezone.localdate().replace(day=1)

        if month_start.month == 12:
            next_month = date(month_start.year + 1, 1, 1)
        else:
            next_month = date(
                month_start.year,
                month_start.month + 1,
                1,
            )

        today = timezone.localdate()
        month_end = next_month - timedelta(days=1)
        report_end = min(month_end, today)

        employees, error_response = get_report_employees(request)

        if error_response:
            return error_response

        report = []

        for employee in employees:
            if report_end < month_start:
                records = AttendanceRecord.objects.none()
            else:
                records = AttendanceRecord.objects.filter(
                    employee=employee,
                    attendance_date__gte=month_start,
                    attendance_date__lte=report_end,
                )

            records = records.select_related(
                "employee",
                "employee__department",
            )

            record_map = {
                record.attendance_date: record
                for record in records
            }

            scheduled_days = 0
            present_days = 0
            absent_days = 0
            late_days = 0

            current_day = month_start

            while current_day <= report_end:
                schedule_day = get_employee_schedule(
                    employee,
                    current_day,
                )

                if schedule_day:
                    scheduled_days += 1

                    record = record_map.get(current_day)

                    if not record or record.status == "ABSENT":
                        absent_days += 1
                    else:
                        if record.status in PRESENT_STATUSES:
                            present_days += 1

                        if record.status == "LATE":
                            late_days += 1

                current_day += timedelta(days=1)

            totals = records.aggregate(
                total_late_minutes=Sum("late_minutes"),
                total_worked_minutes=Sum("worked_minutes"),
                total_overtime_minutes=Sum("overtime_minutes"),
            )

            report.append({
                "employee_id": str(employee.id),
                "employee_number": employee.employee_number,
                "employee_name": employee.full_name,
                "department": (
                    employee.department.name
                    if employee.department else None
                ),
                "scheduled_days": scheduled_days,
                "present_days": present_days,
                "absent_days": absent_days,
                "late_days": late_days,
                "recorded_attendance_days": len(record_map),
                "total_late_minutes": totals["total_late_minutes"] or 0,
                "total_worked_minutes": totals["total_worked_minutes"] or 0,
                "total_overtime_minutes": totals["total_overtime_minutes"] or 0,
            })

        return Response({
            "month": month_start.strftime("%Y-%m"),
            "report_through": (
                report_end.isoformat()
                if report_end >= month_start
                else None
            ),
            "employees": report,
        })
