
import uuid
from decimal import Decimal

from django.db import transaction
from django.utils import timezone
from django.core.exceptions import ValidationError

from finance.models import (
    JournalEntry,
    JournalLine,
    AccountingPeriod,
)
from core.models import AuditLog


@transaction.atomic
def post_journal_entry(entry_id, user, *, allow_system_accounts=False):
    entry = (
        JournalEntry.objects
        .select_for_update()
        .select_related("company", "period")
        .get(pk=entry_id)
    )

    if entry.status != JournalEntry.Status.DRAFT:
        raise ValidationError("Only draft journal entries can be posted.")

    period = AccountingPeriod.objects.select_for_update().get(
        pk=entry.period_id
    )

    if period.status != AccountingPeriod.Status.OPEN:
        raise ValidationError("The accounting period is closed.")

    if period.fiscal_year.status != "OPEN":
        raise ValidationError(
            "The fiscal year is closed. Journals cannot be posted."
        )

    if period.company_id != entry.company_id:
        raise ValidationError("Journal and accounting period companies do not match.")

    if not period.start_date <= entry.entry_date <= period.end_date:
        raise ValidationError("Journal date is outside the accounting period.")

    lines = list(
        JournalLine.objects
        .select_related("account")
        .filter(entry=entry)
    )

    if len(lines) < 2:
        raise ValidationError("A journal must contain at least two lines.")

    debit_total = Decimal("0.00")
    credit_total = Decimal("0.00")

    for line in lines:
        if line.account.company_id != entry.company_id:
            raise ValidationError(
                f"Account {line.account.code} belongs to another company."
            )

        if not line.account.is_active:
            raise ValidationError(
                f"Account {line.account.code} is inactive."
            )

        if (
            not line.account.allow_manual_entries
            and not allow_system_accounts
        ):
            raise ValidationError(
                f"Account {line.account.name} does not allow manual journal entries."
            )

        if line.debit < 0 or line.credit < 0:
            raise ValidationError("Journal amounts cannot be negative.")

        if (line.debit > 0 and line.credit > 0) or (
            line.debit == 0 and line.credit == 0
        ):
            raise ValidationError(
                "Each journal line must have either a debit or a credit."
            )

        debit_total += line.debit
        credit_total += line.credit

    if debit_total <= 0 or credit_total <= 0:
        raise ValidationError("The journal must contain debit and credit amounts.")

    if debit_total != credit_total:
        raise ValidationError(
            f"Journal is not balanced. Debits: {debit_total}; Credits: {credit_total}."
        )

    entry.status = JournalEntry.Status.POSTED
    entry.posted_by = user
    entry.posted_at = timezone.now()

    entry.save(
        update_fields=[
            "status",
            "posted_by",
            "posted_at",
            "updated_at",
        ]
    )

    AuditLog.objects.create(
        company=entry.company,
        actor=user,
        action="OTHER",
        module="FINANCE",
        description=f"Posted journal entry {entry.entry_number}",
        object_type="JournalEntry",
        object_id=str(entry.id),
        metadata={
            "debit_total": str(debit_total),
            "credit_total": str(credit_total),
        },
    )

    return entry


@transaction.atomic
def reverse_journal_entry(original_entry_id, user, period_id, reversal_date):
    original = (
        JournalEntry.objects
        .select_for_update()
        .select_related("company", "period")
        .get(pk=original_entry_id)
    )

    if original.status != JournalEntry.Status.POSTED:
        raise ValidationError("Only posted journal entries can be reversed.")

    if JournalEntry.objects.filter(reversal_of=original).exists():
        raise ValidationError("This journal entry has already been reversed.")

    period = AccountingPeriod.objects.select_for_update().get(
        pk=period_id
    )

    if period.company_id != original.company_id:
        raise ValidationError(
            "The reversal period must belong to the original company."
        )

    if period.status != AccountingPeriod.Status.OPEN:
        raise ValidationError("The reversal accounting period is closed.")

    if period.fiscal_year.status != "OPEN":
        raise ValidationError(
            "The fiscal year is closed. Reversal journals cannot be created."
        )

    if not period.start_date <= reversal_date <= period.end_date:
        raise ValidationError(
            "The reversal date must fall within the selected accounting period."
        )

    original_lines = list(
        JournalLine.objects
        .select_related("account")
        .filter(entry=original)
    )

    if len(original_lines) < 2:
        raise ValidationError(
            "The original journal does not have enough lines to reverse."
        )

    reversal = JournalEntry.objects.create(
        company=original.company,
        period=period,
        entry_number=(
            f"REV-{timezone.now():%Y%m%d}-"
            f"{uuid.uuid4().hex[:8].upper()}"
        ),
        entry_date=reversal_date,
        reference=original.entry_number,
        description=(
            f"Reversal of {original.entry_number}: "
            f"{original.description}"
        ),
        status=JournalEntry.Status.POSTED,
        created_by=user,
        posted_by=user,
        posted_at=timezone.now(),
        reversal_of=original,
    )

    reversal_lines = []

    for line in original_lines:
        reversal_lines.append(
            JournalLine(
                entry=reversal,
                account=line.account,
                description=(
                    f"Reversal: {line.description or original.description}"
                ),
                debit=line.credit,
                credit=line.debit,
            )
        )

    JournalLine.objects.bulk_create(reversal_lines)

    original.status = JournalEntry.Status.REVERSED
    original.save(update_fields=["status", "updated_at"])

    AuditLog.objects.create(
        company=original.company,
        actor=user,
        action="OTHER",
        module="FINANCE",
        description=f"Reversed journal entry {original.entry_number}",
        object_type="JournalEntry",
        object_id=str(original.id),
        metadata={
            "reversal_entry_id": str(reversal.id),
            "reversal_entry_number": reversal.entry_number,
            "reversal_period_id": str(period.id),
            "reversal_date": reversal_date.isoformat(),
        },
    )

    return reversal
