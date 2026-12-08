
from pathlib import Path

from django.db import transaction
from django.http import FileResponse, Http404
from django.utils import timezone
from django.utils.dateparse import parse_date

from rest_framework import generics, status
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from django.shortcuts import get_object_or_404

from accounts.permissions.rbac import (
    HasModulePermission,
    filter_queryset_by_permission,
    user_can_access_company,
)

from .models import (
    Employee,
    LeaveType,
    LeaveBalance,
    LeaveRequest,
    AttendanceRecord,
    EmploymentContract,
)
from .serializers import (
    EmployeeSerializer,
    LeaveTypeSerializer,
    LeaveBalanceSerializer,
    LeaveRequestSerializer,
    LeaveDecisionSerializer,
    AttendanceRecordSerializer,
)
from .services.attendance import (
    get_employee_schedule,
    calculate_lateness,
    calculate_working_time,
)


def require_company_permission(user, permission, company_id):
    """Reject operations outside the user's permitted company scope."""
    if not user_can_access_company(user, permission, company_id):
        raise PermissionDenied(
            "You are not authorized to perform this operation "
            "for this company."
        )


class EmploymentContractDocumentView(APIView):
    permission_classes = [HasModulePermission]
    permission_map = {
        "GET": "employee_view",
    }

    def get_contract(self):
        if not hasattr(self, "_contract"):
            self._contract = get_object_or_404(
                EmploymentContract.objects.select_related(
                    "employee__company"
                ),
                pk=self.kwargs["pk"],
            )
        return self._contract

    def get_permission_company_id(self):
        return self.get_contract().employee.company_id

    def get(self, request, pk):
        contract = self.get_contract()
        if not contract.document:
            raise Http404("Contract document not found.")

        try:
            document = contract.document.open("rb")
        except FileNotFoundError as error:
            raise Http404("Contract document not found.") from error

        response = FileResponse(
            document,
            as_attachment=True,
            filename=Path(contract.document.name).name,
        )
        response["Cache-Control"] = "private, no-store"
        return response


def get_employee_for_user(user):
    """Return the active employee profile belonging to the logged-in user."""
    return get_object_or_404(
        Employee.objects.select_related("company"),
        user=user,
        is_active=True,
    )


# ---------------------------------------------------------
# EMPLOYEES
# ---------------------------------------------------------

class EmployeeListCreateView(generics.ListCreateAPIView):
    serializer_class = EmployeeSerializer
    permission_classes = [HasModulePermission]

    permission_map = {
        "GET": "employee_view",
        "POST": "employee_manage",
    }

    def get_queryset(self):
        permission = (
            "employee_view"
            if self.request.method == "GET"
            else "employee_manage"
        )

        queryset = Employee.objects.select_related(
            "company",
            "user",
            "branch",
            "department",
            "team",
            "position",
            "manager",
        )

        queryset = filter_queryset_by_permission(
            queryset,
            self.request.user,
            permission,
            company_field="company_id",
        )

        company_id = self.request.query_params.get("company")
        department_id = self.request.query_params.get("department")
        employment_status = self.request.query_params.get("status")

        if company_id:
            queryset = queryset.filter(company_id=company_id)

        if department_id:
            queryset = queryset.filter(department_id=department_id)

        if employment_status:
            queryset = queryset.filter(
                employment_status=employment_status.upper()
            )

        return queryset.order_by("employee_number")

    def perform_create(self, serializer):
        company = serializer.validated_data.get("company")

        if not company:
            raise ValidationError(
                {"company": "A company must be selected."}
            )

        require_company_permission(
            self.request.user,
            "employee_manage",
            company.id,
        )

        serializer.save()


class EmployeeDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = EmployeeSerializer
    permission_classes = [HasModulePermission]

    permission_map = {
        "GET": "employee_view",
        "PUT": "employee_manage",
        "PATCH": "employee_manage",
        "DELETE": "employee_manage",
    }

    def get_queryset(self):
        permission = (
            "employee_view"
            if self.request.method == "GET"
            else "employee_manage"
        )

        queryset = Employee.objects.select_related(
            "company",
            "user",
            "branch",
            "department",
            "team",
            "position",
            "manager",
        )

        return filter_queryset_by_permission(
            queryset,
            self.request.user,
            permission,
            company_field="company_id",
        )


# ---------------------------------------------------------
# LEAVE TYPES
# ---------------------------------------------------------

class LeaveTypeListCreateView(generics.ListCreateAPIView):
    serializer_class = LeaveTypeSerializer
    permission_classes = [HasModulePermission]

    permission_map = {
        "GET": "leave_view",
        "POST": "leave_manage",
    }

    def get_queryset(self):
        permission = (
            "leave_view"
            if self.request.method == "GET"
            else "leave_manage"
        )

        queryset = LeaveType.objects.select_related("company")

        queryset = filter_queryset_by_permission(
            queryset,
            self.request.user,
            permission,
            company_field="company_id",
        )

        company_id = self.request.query_params.get("company")

        if company_id:
            queryset = queryset.filter(company_id=company_id)

        return queryset.order_by("name")

    def perform_create(self, serializer):
        company = serializer.validated_data.get("company")

        if not company:
            raise ValidationError(
                {"company": "A company must be selected."}
            )

        require_company_permission(
            self.request.user,
            "leave_manage",
            company.id,
        )

        serializer.save()


# ---------------------------------------------------------
# LEAVE BALANCES
# ---------------------------------------------------------

class LeaveBalanceListView(generics.ListAPIView):
    serializer_class = LeaveBalanceSerializer
    permission_classes = [HasModulePermission]

    permission_map = {
        "GET": "leave_view",
    }

    def get_queryset(self):
        queryset = LeaveBalance.objects.select_related(
            "employee",
            "employee__company",
            "leave_type",
        )

        queryset = filter_queryset_by_permission(
            queryset,
            self.request.user,
            "leave_view",
            company_field="employee__company_id",
        )

        employee_id = self.request.query_params.get("employee")
        year = self.request.query_params.get("year")
        company_id = self.request.query_params.get("company")

        if employee_id:
            queryset = queryset.filter(employee_id=employee_id)

        if year:
            queryset = queryset.filter(year=year)

        if company_id:
            queryset = queryset.filter(
                employee__company_id=company_id
            )

        return queryset.order_by("employee__employee_number")


# ---------------------------------------------------------
# ADMINISTRATIVE LEAVE REQUESTS
# ---------------------------------------------------------

class LeaveRequestListCreateView(generics.ListCreateAPIView):
    serializer_class = LeaveRequestSerializer
    permission_classes = [HasModulePermission]

    permission_map = {
        "GET": "leave_view",
        "POST": "leave_manage",
    }

    def get_queryset(self):
        permission = (
            "leave_view"
            if self.request.method == "GET"
            else "leave_manage"
        )

        queryset = LeaveRequest.objects.select_related(
            "employee",
            "employee__company",
            "leave_type",
            "reviewed_by",
        )

        queryset = filter_queryset_by_permission(
            queryset,
            self.request.user,
            permission,
            company_field="employee__company_id",
        )

        employee_id = self.request.query_params.get("employee")
        status_filter = self.request.query_params.get("status")
        company_id = self.request.query_params.get("company")

        if employee_id:
            queryset = queryset.filter(employee_id=employee_id)

        if status_filter:
            queryset = queryset.filter(status=status_filter.upper())

        if company_id:
            queryset = queryset.filter(
                employee__company_id=company_id
            )

        return queryset.order_by("-created_at")

    def perform_create(self, serializer):
        employee = serializer.validated_data.get("employee")
        leave_type = serializer.validated_data.get("leave_type")

        if not employee or not leave_type:
            raise ValidationError(
                "An employee and leave type are required."
            )

        if employee.company_id != leave_type.company_id:
            raise ValidationError(
                {"leave_type": "The leave type belongs to another company."}
            )

        require_company_permission(
            self.request.user,
            "leave_manage",
            employee.company_id,
        )

        serializer.save()


# ---------------------------------------------------------
# EMPLOYEE SELF-SERVICE LEAVE REQUESTS
# ---------------------------------------------------------

class MyLeaveRequestListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        employee = get_employee_for_user(request.user)

        requests = LeaveRequest.objects.filter(
            employee=employee
        ).select_related(
            "employee",
            "leave_type",
            "reviewed_by",
        ).order_by("-created_at")

        return Response(
            LeaveRequestSerializer(requests, many=True).data
        )

    def post(self, request):
        employee = get_employee_for_user(request.user)

        # Never trust an employee ID submitted by the frontend.
        data = request.data.copy()
        data["employee"] = str(employee.pk)

        serializer = LeaveRequestSerializer(
            data=data,
            context={"request": request},
        )
        serializer.is_valid(raise_exception=True)

        leave_type = serializer.validated_data.get("leave_type")

        if not leave_type or leave_type.company_id != employee.company_id:
            raise ValidationError(
                {"leave_type": "Select a valid leave type for your company."}
            )

        leave_request = serializer.save(employee=employee)

        return Response(
            LeaveRequestSerializer(leave_request).data,
            status=status.HTTP_201_CREATED,
        )


# ---------------------------------------------------------
# LEAVE APPROVALS
# ---------------------------------------------------------

class LeaveDecisionView(APIView):
    permission_classes = [HasModulePermission]

    permission_map = {
        "POST": "leave_manage",
    }

    @transaction.atomic
    def post(self, request, pk):
        serializer = LeaveDecisionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        leave_requests = filter_queryset_by_permission(
            LeaveRequest.objects.select_for_update().select_related(
                "employee",
                "employee__company",
                "leave_type",
            ),
            request.user,
            "leave_manage",
            company_field="employee__company_id",
        )

        leave_request = get_object_or_404(
            leave_requests,
            pk=pk,
        )

        if leave_request.status != "PENDING":
            return Response(
                {"detail": "Only pending leave requests can be reviewed."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        decision = serializer.validated_data["decision"]
        notes = serializer.validated_data.get("review_notes", "")

        if decision == "APPROVED":
            balance = (
                LeaveBalance.objects.select_for_update()
                .filter(
                    employee=leave_request.employee,
                    leave_type=leave_request.leave_type,
                    year=leave_request.start_date.year,
                )
                .first()
            )

            if not balance:
                return Response(
                    {
                        "detail": (
                            "No leave balance exists for this employee, "
                            "leave type and year."
                        )
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            if balance.remaining_days < leave_request.requested_days:
                return Response(
                    {
                        "detail": "Insufficient leave balance.",
                        "remaining_days": str(balance.remaining_days),
                        "requested_days": str(
                            leave_request.requested_days
                        ),
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            balance.used_days += leave_request.requested_days
            balance.save(update_fields=["used_days"])

        leave_request.status = decision
        leave_request.reviewed_by = request.user
        leave_request.reviewed_at = timezone.now()
        leave_request.review_notes = notes

        leave_request.save(
            update_fields=[
                "status",
                "reviewed_by",
                "reviewed_at",
                "review_notes",
            ]
        )

        return Response(
            LeaveRequestSerializer(leave_request).data,
            status=status.HTTP_200_OK,
        )


# ---------------------------------------------------------
# ADMINISTRATIVE ATTENDANCE
# ---------------------------------------------------------

class AttendanceListCreateView(generics.ListCreateAPIView):
    serializer_class = AttendanceRecordSerializer
    permission_classes = [HasModulePermission]

    permission_map = {
        "GET": "employee_view",
        "POST": "employee_manage",
    }

    def get_queryset(self):
        permission = (
            "employee_view"
            if self.request.method == "GET"
            else "employee_manage"
        )

        queryset = AttendanceRecord.objects.select_related(
            "employee",
            "employee__company",
            "recorded_by",
            "schedule_day",
        )

        queryset = filter_queryset_by_permission(
            queryset,
            self.request.user,
            permission,
            company_field="employee__company_id",
        )

        employee_id = self.request.query_params.get("employee")
        company_id = self.request.query_params.get("company")
        attendance_date = self.request.query_params.get("date")
        attendance_status = self.request.query_params.get("status")

        if employee_id:
            queryset = queryset.filter(employee_id=employee_id)

        if company_id:
            queryset = queryset.filter(
                employee__company_id=company_id
            )

        if attendance_date:
            queryset = queryset.filter(
                attendance_date=attendance_date
            )

        if attendance_status:
            queryset = queryset.filter(
                status=attendance_status.upper()
            )

        return queryset.order_by(
            "-attendance_date",
            "employee__employee_number",
        )

    def perform_create(self, serializer):
        employee = serializer.validated_data.get("employee")

        if not employee:
            raise ValidationError(
                {"employee": "An employee must be selected."}
            )

        require_company_permission(
            self.request.user,
            "employee_manage",
            employee.company_id,
        )

        serializer.save(recorded_by=self.request.user)


class AttendanceDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = AttendanceRecordSerializer
    permission_classes = [HasModulePermission]

    permission_map = {
        "GET": "employee_view",
        "PUT": "employee_manage",
        "PATCH": "employee_manage",
        "DELETE": "employee_manage",
    }

    def get_queryset(self):
        permission = (
            "employee_view"
            if self.request.method == "GET"
            else "employee_manage"
        )

        queryset = AttendanceRecord.objects.select_related(
            "employee",
            "employee__company",
            "recorded_by",
            "schedule_day",
        )

        return filter_queryset_by_permission(
            queryset,
            self.request.user,
            permission,
            company_field="employee__company_id",
        )


# ---------------------------------------------------------
# ADMINISTRATIVE EMPLOYEE CLOCK-IN
# ---------------------------------------------------------

class EmployeeClockInView(APIView):
    permission_classes = [HasModulePermission]

    permission_map = {
        "POST": "employee_manage",
    }

    @transaction.atomic
    def post(self, request, employee_id):
        employees = filter_queryset_by_permission(
            Employee.objects.select_related("company"),
            request.user,
            "employee_manage",
            company_field="company_id",
        )

        employee = get_object_or_404(
            employees,
            pk=employee_id,
            is_active=True,
        )

        now = timezone.now()
        attendance_date = timezone.localdate(now)

        attendance, created = AttendanceRecord.objects.get_or_create(
            employee=employee,
            attendance_date=attendance_date,
        )

        attendance = AttendanceRecord.objects.select_for_update().get(
            pk=attendance.pk
        )

        if attendance.clock_in:
            return Response(
                {"detail": "This employee has already clocked in today."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        schedule_day = get_employee_schedule(
            employee,
            attendance_date,
        )

        late_minutes = calculate_lateness(schedule_day, now)

        attendance.clock_in = now
        attendance.schedule_day = schedule_day
        attendance.late_minutes = late_minutes
        attendance.status = "LATE" if late_minutes > 0 else "PRESENT"
        attendance.recorded_by = request.user
        attendance.save()

        return Response(
            AttendanceRecordSerializer(attendance).data,
            status=status.HTTP_200_OK,
        )


# ---------------------------------------------------------
# ADMINISTRATIVE EMPLOYEE CLOCK-OUT
# ---------------------------------------------------------

class EmployeeClockOutView(APIView):
    permission_classes = [HasModulePermission]

    permission_map = {
        "POST": "employee_manage",
    }

    @transaction.atomic
    def post(self, request, employee_id):
        employees = filter_queryset_by_permission(
            Employee.objects.select_related("company"),
            request.user,
            "employee_manage",
            company_field="company_id",
        )

        employee = get_object_or_404(
            employees,
            pk=employee_id,
            is_active=True,
        )

        attendance = get_object_or_404(
            AttendanceRecord.objects.select_for_update(),
            employee=employee,
            attendance_date=timezone.localdate(),
        )

        if not attendance.clock_in:
            return Response(
                {"detail": "Employee must clock in before clocking out."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if attendance.clock_out:
            return Response(
                {"detail": "This employee has already clocked out today."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        now = timezone.now()

        worked_minutes, overtime_minutes = calculate_working_time(
            attendance.schedule_day,
            attendance.clock_in,
            now,
        )

        attendance.clock_out = now
        attendance.worked_minutes = worked_minutes
        attendance.overtime_minutes = overtime_minutes
        attendance.recorded_by = request.user
        attendance.save()

        return Response(
            AttendanceRecordSerializer(attendance).data,
            status=status.HTTP_200_OK,
        )


# ---------------------------------------------------------
# EMPLOYEE SELF-SERVICE ATTENDANCE
# ---------------------------------------------------------

class MyAttendanceView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        employee = get_employee_for_user(request.user)

        records = AttendanceRecord.objects.filter(
            employee=employee
        ).order_by("-attendance_date")

        start_date = request.query_params.get("start_date")
        end_date = request.query_params.get("end_date")

        if start_date:
            parsed_start = parse_date(start_date)

            if not parsed_start:
                return Response(
                    {"detail": "Invalid start_date. Use YYYY-MM-DD."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            records = records.filter(
                attendance_date__gte=parsed_start
            )

        if end_date:
            parsed_end = parse_date(end_date)

            if not parsed_end:
                return Response(
                    {"detail": "Invalid end_date. Use YYYY-MM-DD."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            records = records.filter(
                attendance_date__lte=parsed_end
            )

        return Response(
            AttendanceRecordSerializer(records, many=True).data
        )


class MyClockInView(APIView):
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request):
        employee = get_employee_for_user(request.user)

        now = timezone.now()
        attendance_date = timezone.localdate(now)

        attendance, created = AttendanceRecord.objects.get_or_create(
            employee=employee,
            attendance_date=attendance_date,
        )

        attendance = AttendanceRecord.objects.select_for_update().get(
            pk=attendance.pk
        )

        if attendance.clock_in:
            return Response(
                {"detail": "You have already clocked in today."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        schedule_day = get_employee_schedule(
            employee,
            attendance_date,
        )

        late_minutes = calculate_lateness(schedule_day, now)

        attendance.clock_in = now
        attendance.schedule_day = schedule_day
        attendance.late_minutes = late_minutes
        attendance.status = "LATE" if late_minutes > 0 else "PRESENT"
        attendance.save()

        return Response(
            AttendanceRecordSerializer(attendance).data,
            status=status.HTTP_200_OK,
        )


class MyClockOutView(APIView):
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request):
        employee = get_employee_for_user(request.user)

        attendance = get_object_or_404(
            AttendanceRecord.objects.select_for_update(),
            employee=employee,
            attendance_date=timezone.localdate(),
        )

        if not attendance.clock_in:
            return Response(
                {"detail": "You must clock in before clocking out."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if attendance.clock_out:
            return Response(
                {"detail": "You have already clocked out today."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        now = timezone.now()

        worked_minutes, overtime_minutes = calculate_working_time(
            attendance.schedule_day,
            attendance.clock_in,
            now,
        )

        attendance.clock_out = now
        attendance.worked_minutes = worked_minutes
        attendance.overtime_minutes = overtime_minutes
        attendance.save()

        return Response(
            AttendanceRecordSerializer(attendance).data,
            status=status.HTTP_200_OK,
        )
