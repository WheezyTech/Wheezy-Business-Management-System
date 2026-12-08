
from datetime import date
import uuid

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils import timezone
from django.core.exceptions import ValidationError

from .storage import PrivateMediaStorage


class Employee(models.Model):
    class EmploymentStatus(models.TextChoices):
        ACTIVE = "ACTIVE", "Active"
        PROBATION = "PROBATION", "Probation"
        SUSPENDED = "SUSPENDED", "Suspended"
        ON_LEAVE = "ON_LEAVE", "On Leave"
        TERMINATED = "TERMINATED", "Terminated"
        RESIGNED = "RESIGNED", "Resigned"

    class EmploymentType(models.TextChoices):
        PERMANENT = "PERMANENT", "Permanent"
        CONTRACT = "CONTRACT", "Contract"
        TEMPORARY = "TEMPORARY", "Temporary"
        INTERN = "INTERN", "Intern"
        CONSULTANT = "CONSULTANT", "Consultant"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    company = models.ForeignKey(
        "organizations.Company",
        on_delete=models.PROTECT,
        related_name="employees",
    )
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="employee_profile",
    )

    employee_number = models.CharField(max_length=40)
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    other_names = models.CharField(max_length=150, blank=True)
    work_email = models.EmailField(blank=True)
    personal_email = models.EmailField(blank=True)
    phone = models.CharField(max_length=30, blank=True)

    branch = models.ForeignKey(
        "organizations.Branch",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="employees",
    )
    department = models.ForeignKey(
        "organizations.Department",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="employees",
    )
    team = models.ForeignKey(
        "organizations.Team",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="employees",
    )
    position = models.ForeignKey(
        "organizations.Position",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="employees",
    )
    manager = models.ForeignKey(
        "self",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="direct_reports",
    )

    employment_type = models.CharField(
        max_length=20,
        choices=EmploymentType.choices,
        default=EmploymentType.PERMANENT,
    )
    employment_status = models.CharField(
        max_length=20,
        choices=EmploymentStatus.choices,
        default=EmploymentStatus.PROBATION,
    )
    date_hired = models.DateField()
    probation_end_date = models.DateField(null=True, blank=True)
    date_of_birth = models.DateField(null=True, blank=True)

    address = models.TextField(blank=True)
    emergency_contact_name = models.CharField(max_length=150, blank=True)
    emergency_contact_phone = models.CharField(max_length=30, blank=True)

    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["first_name", "last_name"]
        constraints = [
            models.UniqueConstraint(
                fields=["company", "employee_number"],
                name="unique_employee_number_per_company",
            ),
        ]
        indexes = [
            models.Index(fields=["company", "employment_status"]),
            models.Index(fields=["department", "is_active"]),
        ]

    def __str__(self):
        return f"{self.employee_number} - {self.first_name} {self.last_name}"

    @property
    def full_name(self):
        return " ".join(
            part for part in [self.first_name, self.other_names, self.last_name]
            if part
        )


class EmploymentContract(models.Model):
    class ContractStatus(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        ACTIVE = "ACTIVE", "Active"
        EXPIRED = "EXPIRED", "Expired"
        TERMINATED = "TERMINATED", "Terminated"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    employee = models.ForeignKey(
        Employee,
        on_delete=models.PROTECT,
        related_name="contracts",
    )
    contract_number = models.CharField(max_length=50, unique=True)
    contract_type = models.CharField(max_length=50)
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    job_title = models.CharField(max_length=150)
    salary_amount = models.DecimalField(max_digits=14, decimal_places=2)
    currency = models.CharField(max_length=3, default="KES")
    status = models.CharField(
        max_length=20,
        choices=ContractStatus.choices,
        default=ContractStatus.DRAFT,
    )
    document = models.FileField(
        upload_to="hr/contracts/",
        null=True,
        blank=True,
        storage=PrivateMediaStorage(),
    )
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-start_date"]
        constraints = [
            models.CheckConstraint(
                condition=Q(salary_amount__gte=0),
                name="contract_salary_nonnegative",
            ),
            models.CheckConstraint(
                condition=(
                    Q(end_date__isnull=True)
                    | Q(end_date__gte=models.F("start_date"))
                ),
                name="contract_end_after_start",
            ),
        ]

    def clean(self):
        super().clean()
        if self.salary_amount is not None and self.salary_amount < 0:
            raise ValidationError({
                "salary_amount": "Salary cannot be negative."
            })
        if (
            self.end_date
            and self.start_date
            and self.end_date < self.start_date
        ):
            raise ValidationError({
                "end_date": (
                    "Contract end date cannot be before its start date."
                )
            })

    def __str__(self):
        return f"{self.contract_number} - {self.employee}"


class AttendanceRecord(models.Model):
    class AttendanceStatus(models.TextChoices):
        PRESENT = "PRESENT", "Present"
        LATE = "LATE", "Late"
        ABSENT = "ABSENT", "Absent"
        HALF_DAY = "HALF_DAY", "Half Day"
        REMOTE = "REMOTE", "Remote"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    employee = models.ForeignKey(
        Employee,
        on_delete=models.PROTECT,
        related_name="attendance_records",
    )
    attendance_date = models.DateField(default=timezone.localdate)
    clock_in = models.DateTimeField(null=True, blank=True)
    clock_out = models.DateTimeField(null=True, blank=True)
    status = models.CharField(
        max_length=20,
        choices=AttendanceStatus.choices,
        default=AttendanceStatus.PRESENT,
    )
    late_minutes = models.PositiveIntegerField(default=0)
    worked_minutes = models.PositiveIntegerField(default=0)
    overtime_minutes = models.PositiveIntegerField(default=0)

    schedule_day = models.ForeignKey(
        "hr.WorkScheduleDay",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="attendance_records",
    )
    notes = models.TextField(blank=True)
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="recorded_attendance",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-attendance_date"]
        constraints = [
            models.UniqueConstraint(
                fields=["employee", "attendance_date"],
                name="unique_employee_attendance_per_day",
            ),
            models.CheckConstraint(
                condition=(
                    Q(clock_in__isnull=True)
                    | Q(clock_out__isnull=True)
                    | Q(clock_out__gte=models.F("clock_in"))
                ),
                name="attendance_clock_out_after_clock_in",
            ),
        ]

    def __str__(self):
        return f"{self.employee} - {self.attendance_date}"


class LeaveType(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    company = models.ForeignKey(
        "organizations.Company",
        on_delete=models.CASCADE,
        related_name="leave_types",
    )
    name = models.CharField(max_length=100)
    code = models.SlugField(max_length=40)
    days_per_year = models.DecimalField(max_digits=6, decimal_places=2)
    requires_approval = models.BooleanField(default=True)
    is_paid = models.BooleanField(default=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(
                fields=["company", "code"],
                name="unique_leave_type_per_company",
            ),
        ]

    def __str__(self):
        return self.name


class LeaveBalance(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    employee = models.ForeignKey(
        Employee,
        on_delete=models.PROTECT,
        related_name="leave_balances",
    )
    leave_type = models.ForeignKey(
        LeaveType,
        on_delete=models.PROTECT,
        related_name="balances",
    )
    year = models.PositiveIntegerField()
    entitled_days = models.DecimalField(max_digits=7, decimal_places=2)
    carried_forward_days = models.DecimalField(
        max_digits=7, decimal_places=2, default=0
    )
    used_days = models.DecimalField(
        max_digits=7, decimal_places=2, default=0
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["employee", "leave_type", "year"],
                name="unique_employee_leave_balance_year",
            ),
            models.CheckConstraint(
                condition=(
                    Q(entitled_days__gte=0)
                    & Q(carried_forward_days__gte=0)
                    & Q(used_days__gte=0)
                ),
                name="leave_balance_values_nonnegative",
            ),
            models.CheckConstraint(
                condition=Q(
                    used_days__lte=(
                        models.F("entitled_days")
                        + models.F("carried_forward_days")
                    )
                ),
                name="leave_balance_usage_within_entitlement",
            ),
        ]

    def __str__(self):
        return f"{self.employee} - {self.leave_type} - {self.year}"

    @property
    def remaining_days(self):
        return (
            self.entitled_days
            + self.carried_forward_days
            - self.used_days
        )


class LeaveRequest(models.Model):
    class RequestStatus(models.TextChoices):
        PENDING = "PENDING", "Pending"
        APPROVED = "APPROVED", "Approved"
        REJECTED = "REJECTED", "Rejected"
        CANCELLED = "CANCELLED", "Cancelled"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    employee = models.ForeignKey(
        Employee,
        on_delete=models.PROTECT,
        related_name="leave_requests",
    )
    leave_type = models.ForeignKey(
        LeaveType,
        on_delete=models.PROTECT,
        related_name="requests",
    )
    start_date = models.DateField()
    end_date = models.DateField()
    requested_days = models.DecimalField(max_digits=6, decimal_places=2)
    reason = models.TextField(blank=True)
    status = models.CharField(
        max_length=20,
        choices=RequestStatus.choices,
        default=RequestStatus.PENDING,
    )
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_leave_requests",
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    review_notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["employee", "status"]),
            models.Index(fields=["start_date", "end_date"]),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(end_date__gte=models.F("start_date")),
                name="leave_request_end_after_start",
            ),
            models.CheckConstraint(
                condition=Q(requested_days__gt=0),
                name="leave_request_days_positive",
            ),
        ]

    def __str__(self):
        return f"{self.employee} - {self.start_date} to {self.end_date}"

class WorkSchedule(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    company = models.ForeignKey(
        "organizations.Company",
        on_delete=models.CASCADE,
        related_name="work_schedules",
    )
    name = models.CharField(max_length=120)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(
                fields=["company", "name"],
                name="unique_work_schedule_per_company",
            ),
        ]

    def __str__(self):
        return f"{self.company.name} - {self.name}"


class WorkScheduleDay(models.Model):
    WEEKDAYS = [
        (0, "Monday"),
        (1, "Tuesday"),
        (2, "Wednesday"),
        (3, "Thursday"),
        (4, "Friday"),
        (5, "Saturday"),
        (6, "Sunday"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    schedule = models.ForeignKey(
        WorkSchedule,
        on_delete=models.CASCADE,
        related_name="days",
    )
    weekday = models.PositiveSmallIntegerField(choices=WEEKDAYS)
    start_time = models.TimeField()
    end_time = models.TimeField()
    break_minutes = models.PositiveIntegerField(default=60)
    grace_minutes = models.PositiveIntegerField(default=10)

    class Meta:
        ordering = ["weekday"]
        constraints = [
            models.UniqueConstraint(
                fields=["schedule", "weekday"],
                name="unique_schedule_day",
            ),
            models.CheckConstraint(
                condition=Q(end_time__gt=models.F("start_time")),
                name="schedule_end_after_start",
            ),
        ]

    def clean(self):
        if self.end_time <= self.start_time:
            raise ValidationError(
                {"end_time": "End time must be later than start time. Overnight shifts are not supported yet."}
            )

        scheduled_minutes = (
            self.end_time.hour * 60 + self.end_time.minute
            - self.start_time.hour * 60 - self.start_time.minute
        )

        if self.break_minutes >= scheduled_minutes:
            raise ValidationError(
                {"break_minutes": "Break time must be shorter than the working period."}
            )

    def __str__(self):
        return f"{self.schedule.name} - {self.get_weekday_display()}"


class EmployeeScheduleAssignment(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    employee = models.ForeignKey(
        Employee,
        on_delete=models.CASCADE,
        related_name="schedule_assignments",
    )
    schedule = models.ForeignKey(
        WorkSchedule,
        on_delete=models.PROTECT,
        related_name="employee_assignments",
    )
    effective_from = models.DateField()
    effective_to = models.DateField(null=True, blank=True)
    assigned_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-effective_from"]
        indexes = [
            models.Index(fields=["employee", "effective_from", "effective_to"]),
        ]

    def clean(self):
        if self.employee_id and self.schedule_id:
            if self.employee.company_id != self.schedule.company_id:
                raise ValidationError(
                    "The schedule must belong to the employee's company."
                )

        if self.effective_to and self.effective_to < self.effective_from:
            raise ValidationError(
                {"effective_to": "End date cannot be before start date."}
            )

        if self.employee_id and self.effective_from:
            overlapping = EmployeeScheduleAssignment.objects.filter(
                employee=self.employee,
                effective_from__lte=self.effective_to or date.max,
            ).filter(
                Q(effective_to__isnull=True)
                | Q(effective_to__gte=self.effective_from)
            )

            if self.pk:
                overlapping = overlapping.exclude(pk=self.pk)

            if overlapping.exists():
                raise ValidationError(
                    "This employee already has a schedule assignment covering these dates."
                )

    def __str__(self):
        return f"{self.employee} - {self.schedule}"


class PublicHoliday(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    company = models.ForeignKey(
        "organizations.Company",
        on_delete=models.CASCADE,
        related_name="public_holidays",
    )
    name = models.CharField(max_length=120)
    holiday_date = models.DateField()
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["holiday_date"]
        constraints = [
            models.UniqueConstraint(
                fields=["company", "holiday_date"],
                name="unique_company_public_holiday",
            ),
        ]

    def __str__(self):
        return f"{self.name} - {self.holiday_date}"
