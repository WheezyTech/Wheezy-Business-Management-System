
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction

from banking.models import (
    BankReconciliation,
    BankTransactionMatch,
    ReconciliationAdjustment,
)
from banking.services.reconciliation import recalculate_reconciliation

from finance.models import JournalEntry, JournalLine
from finance.services.journals import post_journal_entry
from finance.services.receivables import (
    get_open_accounting_period,
    generate_journal_number,
)


TIMING_ADJUSTMENTS = {
    "DEPOSIT_IN_TRANSIT",
    "OUTSTANDING_PAYMENT",
}

BOOK_ADJUSTMENTS = {
    "BANK_CHARGE",
    "BANK_INTEREST",
}


@transaction.atomic
def create_reconciliation_adjustment(
    reconciliation_id,
    user,
    *,
    adjustment_type,
    description,
    amount,
    journal_line_id=None,
    counter_account_id=None,
):
    reconciliation = (
        BankReconciliation.objects
        .select_for_update()
        .select_related(
            "statement__bank_account__ledger_account",
            "statement__bank_account__company",
        )
        .get(pk=reconciliation_id)
    )

    if reconciliation.status != "DRAFT":
        raise ValidationError(
            "Adjustments can only be added to draft reconciliations."
        )

    if adjustment_type not in TIMING_ADJUSTMENTS | BOOK_ADJUSTMENTS:
        raise ValidationError("Invalid reconciliation adjustment type.")

    amount = Decimal(str(amount))

    if amount <= Decimal("0.00"):
        raise ValidationError("Adjustment amount must be greater than zero.")

    if not description or not description.strip():
        raise ValidationError("An adjustment description is required.")

    statement = reconciliation.statement
    bank_account = statement.bank_account
    company = bank_account.company
    bank_ledger = bank_account.ledger_account

    adjustment = ReconciliationAdjustment(
        reconciliation=reconciliation,
        adjustment_type=adjustment_type,
        description=description.strip(),
        amount=amount,
        created_by=user,
    )

    if adjustment_type in TIMING_ADJUSTMENTS:
        if not journal_line_id:
            raise ValidationError(
                "Select the posted bank ledger journal line for this timing adjustment."
            )

        journal_line = (
            JournalLine.objects
            .select_related("entry", "account")
            .get(pk=journal_line_id)
        )

        if journal_line.entry.company_id != company.id:
            raise ValidationError("The journal line belongs to another company.")

        if journal_line.account_id != bank_ledger.id:
            raise ValidationError("The journal line is not from this bank account's ledger.")

        if journal_line.entry.status != "POSTED":
            raise ValidationError("The journal entry must be posted.")

        if journal_line.entry.entry_date > statement.end_date:
            raise ValidationError(
                "The timing adjustment journal entry must be dated on or before the statement end date."
            )

        if journal_line.debit and journal_line.debit > 0:
            expected_type = "DEPOSIT_IN_TRANSIT"
            expected_amount = journal_line.debit
        elif journal_line.credit and journal_line.credit > 0:
            expected_type = "OUTSTANDING_PAYMENT"
            expected_amount = journal_line.credit
        else:
            raise ValidationError("The selected journal line has no valid amount.")

        if adjustment_type != expected_type:
            raise ValidationError(
                "The adjustment type does not match the journal line direction."
            )

        if amount != expected_amount:
            raise ValidationError(
                "The adjustment amount must equal the journal line amount."
            )

        if BankTransactionMatch.objects.filter(
            statement_line__statement__bank_account=bank_account,
            journal_line=journal_line,
        ).exists():
            raise ValidationError(
                "This journal line is already matched to a bank statement transaction."
            )

        if ReconciliationAdjustment.objects.filter(
            journal_line=journal_line
        ).exists():
            raise ValidationError(
                "This journal line is already used by another reconciliation adjustment."
            )

        adjustment.journal_line = journal_line

    else:
        if journal_line_id:
            raise ValidationError(
                "Bank charges and interest use a new journal entry, not an existing journal line."
            )

        if not counter_account_id:
            raise ValidationError(
                "Select the expense or income account for this adjustment."
            )

        from finance.models import Account

        counter_account = Account.objects.get(pk=counter_account_id)

        if counter_account.company_id != company.id:
            raise ValidationError("The selected account belongs to another company.")

        if not counter_account.is_active:
            raise ValidationError("The selected account is inactive.")

        if adjustment_type == "BANK_CHARGE":
            if counter_account.account_type != "EXPENSE":
                raise ValidationError("A bank charge requires an EXPENSE account.")
        else:
            if counter_account.account_type != "INCOME":
                raise ValidationError("Bank interest requires an INCOME account.")

        period = get_open_accounting_period(company, statement.end_date)

        prefix = "BCHG" if adjustment_type == "BANK_CHARGE" else "BINT"

        entry = JournalEntry.objects.create(
            company=company,
            period=period,
            entry_number=generate_journal_number(prefix),
            entry_date=statement.end_date,
            reference=f"BANK-RECON-{reconciliation.pk}",
            description=description.strip(),
            created_by=user,
        )

        if adjustment_type == "BANK_CHARGE":
            JournalLine.objects.create(
                entry=entry,
                account=counter_account,
                description=description.strip(),
                debit=amount,
                credit=Decimal("0.00"),
            )
            JournalLine.objects.create(
                entry=entry,
                account=bank_ledger,
                description=description.strip(),
                debit=Decimal("0.00"),
                credit=amount,
            )
        else:
            JournalLine.objects.create(
                entry=entry,
                account=bank_ledger,
                description=description.strip(),
                debit=amount,
                credit=Decimal("0.00"),
            )
            JournalLine.objects.create(
                entry=entry,
                account=counter_account,
                description=description.strip(),
                debit=Decimal("0.00"),
                credit=amount,
            )

        post_journal_entry(
            entry.pk,
            user,
            allow_system_accounts=True,
        )

        adjustment.counter_account = counter_account
        adjustment.journal_entry = entry

    adjustment.full_clean()
    adjustment.save()

    recalculate_reconciliation(reconciliation.pk)

    return adjustment


@transaction.atomic
def delete_reconciliation_adjustment(adjustment_id, user):
    adjustment = (
        ReconciliationAdjustment.objects
        .select_for_update()
        .select_related("reconciliation")
        .get(pk=adjustment_id)
    )

    reconciliation = (
        BankReconciliation.objects
        .select_for_update()
        .get(pk=adjustment.reconciliation_id)
    )

    if reconciliation.status != "DRAFT":
        raise ValidationError(
            "Adjustments cannot be deleted after reconciliation is completed."
        )

    if adjustment.journal_entry_id:
        raise ValidationError(
            "A posted bank charge or interest journal cannot be deleted. Reverse the journal through the accounting reversal process, then create a correcting adjustment."
        )

    adjustment.delete()

    recalculate_reconciliation(reconciliation.pk)

    return reconciliation
