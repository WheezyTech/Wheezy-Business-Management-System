
from datetime import timedelta
import math

from django.db.models import Q
from django.utils import timezone

from hr.models import EmployeeScheduleAssignment, PublicHoliday


def get_employee_schedule(employee, attendance_date):
    """
    Return the applicable schedule day for an employee.

    Returns None when:
    - The date is a company public holiday.
    - No schedule assignment covers the date.
    - The assigned schedule is inactive.
    - The employee has no working day configured for that weekday.
    """

    is_holiday = PublicHoliday.objects.filter(
        company_id=employee.company_id,
        holiday_date=attendance_date,
        is_active=True,
    ).exists()

    if is_holiday:
        return None

    assignment = (
        EmployeeScheduleAssignment.objects
        .filter(
            employee=employee,
            effective_from__lte=attendance_date,
        )
        .filter(
            Q(effective_to__isnull=True)
            | Q(effective_to__gte=attendance_date)
        )
        .select_related("schedule")
        .order_by("-effective_from")
        .first()
    )

    if not assignment or not assignment.schedule.is_active:
        return None

    return assignment.schedule.days.filter(
        weekday=attendance_date.weekday()
    ).first()


def calculate_lateness(schedule_day, clock_in):
    """
    Calculate lateness in whole minutes after the allowed grace period.
    """

    if not schedule_day or not clock_in:
        return 0

    local_clock_in = timezone.localtime(clock_in)

    scheduled_start = local_clock_in.replace(
        hour=schedule_day.start_time.hour,
        minute=schedule_day.start_time.minute,
        second=0,
        microsecond=0,
    )

    allowed_arrival = scheduled_start + timedelta(
        minutes=schedule_day.grace_minutes
    )

    difference_seconds = (
        local_clock_in - allowed_arrival
    ).total_seconds()

    if difference_seconds <= 0:
        return 0

    return math.ceil(difference_seconds / 60)


def calculate_working_time(schedule_day, clock_in, clock_out):
    """
    Calculate elapsed working minutes and overtime.

    Current break policy:
    - Deduct the configured scheduled break.
    - Overtime is working time exceeding scheduled net working time.
    - Early arrival can contribute to overtime.

    Actual break tracking should be introduced before payroll is finalized.
    """

    if not clock_in or not clock_out:
        return 0, 0

    elapsed_seconds = (
        clock_out - clock_in
    ).total_seconds()

    if elapsed_seconds <= 0:
        return 0, 0

    elapsed_minutes = int(elapsed_seconds // 60)

    if not schedule_day:
        return elapsed_minutes, 0

    break_minutes = min(
        schedule_day.break_minutes,
        elapsed_minutes,
    )

    worked_minutes = max(
        0,
        elapsed_minutes - break_minutes,
    )

    scheduled_minutes = (
        schedule_day.end_time.hour * 60
        + schedule_day.end_time.minute
        - schedule_day.start_time.hour * 60
        - schedule_day.start_time.minute
        - schedule_day.break_minutes
    )

    scheduled_minutes = max(0, scheduled_minutes)

    overtime_minutes = max(
        0,
        worked_minutes - scheduled_minutes,
    )

    return worked_minutes, overtime_minutes
