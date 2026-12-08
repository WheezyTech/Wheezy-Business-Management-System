
from django.urls import path

from .views import (
    EmployeeListCreateView,
    EmployeeDetailView,
    LeaveTypeListCreateView,
    LeaveBalanceListView,
    LeaveRequestListCreateView,
    LeaveDecisionView,
    MyLeaveRequestListCreateView,
    AttendanceListCreateView,
    AttendanceDetailView,
    EmployeeClockInView,
    EmployeeClockOutView,
    MyAttendanceView,
    MyClockInView,
    MyClockOutView,
    EmploymentContractDocumentView,
)

from .attendance_reports import (
    DailyAttendanceReportView,
    MonthlyAttendanceReportView,
)

urlpatterns = [
    # Employee management
    path("employees/", EmployeeListCreateView.as_view(), name="employee-list-create"),
    path("employees/<uuid:pk>/", EmployeeDetailView.as_view(), name="employee-detail"),
    path(
        "contracts/<uuid:pk>/document/",
        EmploymentContractDocumentView.as_view(),
        name="employment-contract-document",
    ),

    # Leave management
    path("leave-types/", LeaveTypeListCreateView.as_view(), name="leave-type-list"),
    path("leave-balances/", LeaveBalanceListView.as_view(), name="leave-balance-list"),
    path("leave-requests/", LeaveRequestListCreateView.as_view(), name="leave-request-list"),
    path(
        "leave-requests/<uuid:pk>/decision/",
        LeaveDecisionView.as_view(),
        name="leave-request-decision",
    ),
    path(
        "my/leave-requests/",
        MyLeaveRequestListCreateView.as_view(),
        name="my-leave-requests",
    ),

    # Attendance management
    path("attendance/", AttendanceListCreateView.as_view(), name="attendance-list-create"),
    path("attendance/<uuid:pk>/", AttendanceDetailView.as_view(), name="attendance-detail"),

    # Employee attendance actions
    path(
        "employees/<uuid:employee_id>/clock-in/",
        EmployeeClockInView.as_view(),
        name="employee-clock-in",
    ),
    path(
        "employees/<uuid:employee_id>/clock-out/",
        EmployeeClockOutView.as_view(),
        name="employee-clock-out",
    ),

    # Attendance reports
    path(
        "attendance/reports/daily/",
        DailyAttendanceReportView.as_view(),
        name="daily-attendance-report",
    ),
    path(
        "attendance/reports/monthly/",
        MonthlyAttendanceReportView.as_view(),
        name="monthly-attendance-report",
    ),

    # Employee self-service attendance
    path("my-attendance/", MyAttendanceView.as_view(), name="my-attendance"),
    path("my-attendance/clock-in/", MyClockInView.as_view(), name="my-clock-in"),
    path("my-attendance/clock-out/", MyClockOutView.as_view(), name="my-clock-out"),
]
