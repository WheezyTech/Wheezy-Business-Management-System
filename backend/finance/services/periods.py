
from django.core.exceptions import ValidationError
from django.db import transaction

from finance.models import FiscalYear, AccountingPeriod, JournalEntry
from core.models import AuditLog


@transaction.atomic
def close_accounting_period(period_id, user):
    period = (
        AccountingPeriod.objects
        .select_for_update()
        .select_related("company", "fiscal_year")
        .get(pk=period_id)
    )

    if period.status == AccountingPeriod.Status.CLOSED:
        raise ValidationError("This accounting period is already closed.")

    if period.fiscal_year.status != FiscalYear.Status.OPEN:
        raise ValidationError(
            "The fiscal year is closed. This period cannot be closed separately."
        )

    has_draft_entries = JournalEntry.objects.filter(
        period=period,
        status=JournalEntry.Status.DRAFT,
    ).exists()

    if has_draft_entries:
        raise ValidationError(
            "This period has draft journal entries. Post or resolve them before closing."
        )

    period.status = AccountingPeriod.Status.CLOSED
    period.save(update_fields=["status", "updated_at"])

    AuditLog.objects.create(
        company=period.company,
        actor=user,
        action="OTHER",
        module="FINANCE",
        description=f"Closed accounting period {period.name}",
        object_type="AccountingPeriod",
        object_id=str(period.id),
        metadata={
            "fiscal_year_id": str(period.fiscal_year_id),
            "period_name": period.name,
            "closed_by": str(user.id),
        },
    )

    return period


@transaction.atomic
def close_fiscal_year(fiscal_year_id, user):
    fiscal_year = (
        FiscalYear.objects
        .select_for_update()
        .select_related("company")
        .get(pk=fiscal_year_id)
    )

    if fiscal_year.status == FiscalYear.Status.CLOSED:
        raise ValidationError("This fiscal year is already closed.")

    periods = AccountingPeriod.objects.select_for_update().filter(
        fiscal_year=fiscal_year,
        company=fiscal_year.company,
    )

    if not periods.exists():
        raise ValidationError(
            "A fiscal year must have accounting periods before it can be closed."
        )

    if periods.exclude(
        status=AccountingPeriod.Status.CLOSED
    ).exists():
        raise ValidationError(
            "All accounting periods must be closed before closing the fiscal year."
        )

    has_draft_entries = JournalEntry.objects.filter(
        period__fiscal_year=fiscal_year,
        company=fiscal_year.company,
        status=JournalEntry.Status.DRAFT,
    ).exists()

    if has_draft_entries:
        raise ValidationError(
            "This fiscal year contains draft journal entries."
        )

    fiscal_year.status = FiscalYear.Status.CLOSED
    fiscal_year.save(update_fields=["status", "updated_at"])

    AuditLog.objects.create(
        company=fiscal_year.company,
        actor=user,
        action="OTHER",
        module="FINANCE",
        description=f"Closed fiscal year {fiscal_year.name}",
        object_type="FiscalYear",
        object_id=str(fiscal_year.id),
        metadata={
            "fiscal_year_name": fiscal_year.name,
            "closed_by": str(user.id),
        },
    )

    return fiscal_year
