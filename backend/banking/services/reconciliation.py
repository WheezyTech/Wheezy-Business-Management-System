
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import DecimalField, ExpressionWrapper, F, Sum
from django.utils import timezone
from django.db.models import Q
from finance.models import JournalLine

from banking.models import (
    BankAccount,
    BankStatement,
    BankStatementLine,
    BankReconciliation,
    BankTransactionMatch,
)


ZERO = Decimal("0.00")


def calculate_book_balance(bank_account, as_of_date):
    """
    Calculate the bank ledger balance up to a given date.

    BankAccount.opening_balance is treated as the opening balance
    before the journal transactions recorded in WBMS.
    """

    balance_expression = ExpressionWrapper(
        F("debit") - F("credit"),
        output_field=DecimalField(max_digits=18, decimal_places=2),
    )

    movement = (
        JournalLine.objects.filter(
            account=bank_account.ledger_account,
            entry__company=bank_account.company,
            entry__status="POSTED",
            entry__entry_date__lte=as_of_date,
        )
        .aggregate(total=Sum(balance_expression))
        .get("total")
        or ZERO
    )

    return bank_account.opening_balance + movement


def calculate_statement_closing_balance(statement):
    """
    Calculate the expected statement closing balance from its
    opening balance and imported statement transactions.
    """

    totals = statement.lines.aggregate(
        credits=Sum(
            "amount",
            filter=Q(transaction_type="CREDIT"),
        ),
        debits=Sum(
            "amount",
            filter=Q(transaction_type="DEBIT"),
        ),
    )

    credits = totals["credits"] or ZERO
    debits = totals["debits"] or ZERO

    return statement.opening_balance + credits - debits


@transaction.atomic
def create_reconciliation(statement_id, user):
    statement = (
        BankStatement.objects.select_for_update()
        .select_related("bank_account", "bank_account__ledger_account")
        .get(pk=statement_id)
    )

    if statement.status != BankStatement.Status.DRAFT:
        raise ValidationError("Only draft statements can be reconciled.")

    if not statement.bank_account.is_active:
        raise ValidationError("This bank account is inactive.")

    if statement.bank_account.company_id != statement.bank_account.ledger_account.company_id:
        raise ValidationError("Bank account and ledger account company mismatch.")

    existing = BankReconciliation.objects.filter(
        statement=statement
    ).first()

    if existing:
        if existing.status == BankReconciliation.Status.COMPLETED:
            raise ValidationError("This statement is already reconciled.")

        return recalculate_reconciliation(existing.pk)

    expected_closing = calculate_statement_closing_balance(statement)

    if expected_closing != statement.closing_balance:
        raise ValidationError(
            "Imported statement transactions do not agree with the statement closing balance."
        )

    book_balance = calculate_book_balance(
        statement.bank_account,
        statement.end_date,
    )

    statement_balance = statement.closing_balance

    reconciliation = BankReconciliation(
        statement=statement,
        statement_balance=statement_balance,
        book_balance=book_balance,
        adjusted_statement_balance=statement_balance,
        adjusted_book_balance=book_balance,
        difference=statement_balance - book_balance,
        prepared_by=user,
    )

    reconciliation.full_clean()
    reconciliation.save()

    return reconciliation


@transaction.atomic
def match_statement_line(statement_line_id, journal_line_id, user):
    statement_line = (
        BankStatementLine.objects.select_for_update()
        .select_related(
            "statement",
            "statement__bank_account",
            "statement__bank_account__ledger_account",
        )
        .get(pk=statement_line_id)
    )

    journal_line = (
        JournalLine.objects.select_for_update()
        .select_related("entry", "account")
        .get(pk=journal_line_id)
    )

    statement = statement_line.statement
    bank_account = statement.bank_account
    journal_entry = journal_line.entry

    if statement.status != BankStatement.Status.DRAFT:
        raise ValidationError("Transactions can only be matched on draft statements.")

    if not bank_account.is_active:
        raise ValidationError("This bank account is inactive.")

    if journal_entry.status != "POSTED":
        raise ValidationError("Only posted journal entries can be matched.")

    if journal_entry.company_id != bank_account.company_id:
        raise ValidationError("The journal entry belongs to another company.")

    if journal_line.account_id != bank_account.ledger_account_id:
        raise ValidationError(
            "The journal line does not belong to this bank account's ledger account."
        )

    if journal_entry.entry_date > statement.end_date:
        raise ValidationError(
            "The journal entry date cannot be after the statement end date."
        )

    if BankTransactionMatch.objects.filter(
        statement_line=statement_line
    ).exists():
        raise ValidationError("This bank transaction is already matched.")

    if BankTransactionMatch.objects.filter(
        journal_line=journal_line
    ).exists():
        raise ValidationError("This journal line has already been matched.")

    if statement_line.transaction_type == BankStatementLine.TransactionType.CREDIT:
        if (
            journal_line.debit != statement_line.amount
            or journal_line.credit != ZERO
        ):
            raise ValidationError(
                "A bank credit must match an equal debit to the bank ledger."
            )

    elif statement_line.transaction_type == BankStatementLine.TransactionType.DEBIT:
        if (
            journal_line.credit != statement_line.amount
            or journal_line.debit != ZERO
        ):
            raise ValidationError(
                "A bank debit must match an equal credit to the bank ledger."
            )

    match = BankTransactionMatch(
        statement_line=statement_line,
        journal_line=journal_line,
        matched_by=user,
    )

    match.full_clean()
    match.save()

    return match


@transaction.atomic
def unmatch_statement_line(statement_line_id, user):
    statement_line = (
        BankStatementLine.objects.select_for_update()
        .select_related("statement")
        .get(pk=statement_line_id)
    )

    if statement_line.statement.status != BankStatement.Status.DRAFT:
        raise ValidationError("Only draft statements can have matches removed.")

    match = BankTransactionMatch.objects.select_for_update().filter(
        statement_line=statement_line
    ).first()

    if not match:
        raise ValidationError("This bank transaction has no match to remove.")

    match.delete()

    return True


@transaction.atomic
def recalculate_reconciliation(reconciliation_id):
    reconciliation = (
        BankReconciliation.objects.select_for_update()
        .select_related(
            "statement",
            "statement__bank_account",
        )
        .get(pk=reconciliation_id)
    )

    if reconciliation.status != BankReconciliation.Status.DRAFT:
        raise ValidationError(
            "Only draft reconciliations can be recalculated."
        )

    statement = reconciliation.statement
    deposits = sum(
        reconciliation.adjustments.filter(
            adjustment_type="DEPOSIT_IN_TRANSIT"
        ).values_list("amount", flat=True),
        Decimal("0.00"),
    )
    outstanding = sum(
        reconciliation.adjustments.filter(
            adjustment_type="OUTSTANDING_PAYMENT"
        ).values_list("amount", flat=True),
        Decimal("0.00"),
    )

    book_balance = calculate_book_balance(
        statement.bank_account,
        statement.end_date,
    )
    adjusted_statement = (
        reconciliation.statement_balance + deposits - outstanding
    )
    # Bank charges and interest have already been posted to the ledger.
    adjusted_book = book_balance
    reconciliation.book_balance = book_balance
    reconciliation.adjusted_statement_balance = adjusted_statement
    reconciliation.adjusted_book_balance = adjusted_book
    reconciliation.difference = adjusted_statement - adjusted_book

    reconciliation.save(
        update_fields=[
            "book_balance",
            "adjusted_statement_balance",
            "adjusted_book_balance",
            "difference",
            "updated_at",
        ]
    )

    return reconciliation


@transaction.atomic
def complete_reconciliation(reconciliation_id, user):
    reconciliation = (
        BankReconciliation.objects.select_for_update()
        .select_related("statement", "statement__bank_account")
        .get(pk=reconciliation_id)
    )

    if reconciliation.status == BankReconciliation.Status.COMPLETED:
        raise ValidationError("This reconciliation is already completed.")

    statement = BankStatement.objects.select_for_update().get(
        pk=reconciliation.statement_id
    )

    if statement.status != BankStatement.Status.DRAFT:
        raise ValidationError("Only draft statements can be completed.")

    total_lines = statement.lines.count()

    if total_lines == 0:
        raise ValidationError("The statement has no imported transactions.")

    matched_lines = BankTransactionMatch.objects.filter(
        statement_line__statement=statement
    ).count()

    if matched_lines != total_lines:
        unmatched = total_lines - matched_lines
        raise ValidationError(
            f"{unmatched} statement transaction(s) are still unmatched."
        )

    expected_closing = calculate_statement_closing_balance(statement)

    if expected_closing != statement.closing_balance:
        raise ValidationError(
            "Statement closing balance does not agree with its transactions."
        )

    # Refresh the book balance before final completion.
    reconciliation = recalculate_reconciliation(reconciliation.pk)

    if reconciliation.difference != ZERO:
        raise ValidationError(
            f"Reconciliation difference is {reconciliation.difference}. "
            "The difference must be zero before completion."
        )

    reconciliation.status = BankReconciliation.Status.COMPLETED
    reconciliation.completed_by = user
    reconciliation.completed_at = timezone.now()
    reconciliation.full_clean()
    reconciliation.save()

    statement.status = BankStatement.Status.RECONCILED
    statement.reconciled_by = user
    statement.reconciled_at = timezone.now()
    statement.save(
        update_fields=[
            "status",
            "reconciled_by",
            "reconciled_at",
            "updated_at",
        ]
    )

    return reconciliation
