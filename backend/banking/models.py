
import uuid
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q
from django.utils import timezone

from organizations.models import Company
from finance.models import Account, JournalLine


class TimeStampedModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class BankAccount(TimeStampedModel):
    """
    A company's bank account linked to its bank ledger account.

    Only the last four digits of the bank account number are stored here.
    Do not store online banking passwords, PINs or access credentials.
    """

    company = models.ForeignKey(
        Company,
        on_delete=models.PROTECT,
        related_name="bank_accounts",
    )
    name = models.CharField(max_length=150)
    bank_name = models.CharField(max_length=150)
    branch_name = models.CharField(max_length=150, blank=True)
    account_name = models.CharField(max_length=150, blank=True)
    account_number_last4 = models.CharField(max_length=4, blank=True)
    account_reference = models.CharField(max_length=50)
    currency_code = models.CharField(max_length=3, default="KES")

    ledger_account = models.ForeignKey(
        Account,
        on_delete=models.PROTECT,
        related_name="bank_accounts",
    )

    opening_balance = models.DecimalField(
        max_digits=16,
        decimal_places=2,
        default=Decimal("0.00"),
    )
    is_active = models.BooleanField(default=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["bank_name", "name"]
        constraints = [
            models.UniqueConstraint(
                fields=["company", "account_reference"],
                name="unique_company_bank_reference",
            ),
        ]

    def clean(self):
        super().clean()

        if self.ledger_account_id:
            if self.company_id != self.ledger_account.company_id:
                raise ValidationError(
                    {"ledger_account": "The ledger account must belong to this company."}
                )

            if self.ledger_account.account_type != Account.AccountType.ASSET:
                raise ValidationError(
                    {"ledger_account": "A bank account must link to an ASSET ledger account."}
                )

        if self.account_number_last4 and (
            len(self.account_number_last4) != 4
            or not self.account_number_last4.isdigit()
        ):
            raise ValidationError(
                {"account_number_last4": "Enter exactly four digits."}
            )

        if self.opening_balance < 0:
            raise ValidationError(
                {"opening_balance": "Opening balance cannot be negative."}
            )

    def __str__(self):
        return f"{self.bank_name} - {self.name} ({self.account_reference})"


class BankStatement(TimeStampedModel):
    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        RECONCILED = "RECONCILED", "Reconciled"
        VOID = "VOID", "Void"

    bank_account = models.ForeignKey(
        BankAccount,
        on_delete=models.PROTECT,
        related_name="statements",
    )
    statement_reference = models.CharField(max_length=100)
    start_date = models.DateField()
    end_date = models.DateField()

    opening_balance = models.DecimalField(
        max_digits=16,
        decimal_places=2,
    )
    closing_balance = models.DecimalField(
        max_digits=16,
        decimal_places=2,
    )

    import_source = models.CharField(max_length=100, blank=True)
    source_file_name = models.CharField(max_length=255, blank=True)

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
    )

    imported_by = models.ForeignKey(
        "accounts.User",
        on_delete=models.PROTECT,
        related_name="imported_bank_statements",
    )
    reconciled_by = models.ForeignKey(
        "accounts.User",
        on_delete=models.PROTECT,
        related_name="reconciled_bank_statements",
        null=True,
        blank=True,
    )
    reconciled_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-end_date", "-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["bank_account", "statement_reference"],
                name="unique_bank_statement_reference",
            ),
            models.CheckConstraint(
                condition=Q(end_date__gte=models.F("start_date")),
                name="bank_statement_valid_date_range",
            ),
        ]

    def clean(self):
        super().clean()

        if self.end_date and self.start_date and self.end_date < self.start_date:
            raise ValidationError("Statement end date cannot precede its start date.")

        if self.opening_balance is not None and self.closing_balance is not None:
            expected_closing = (
                self.opening_balance
                + sum(
                    (line.amount for line in self.lines.all() if line.transaction_type == "CREDIT"),
                    Decimal("0.00"),
                )
                - sum(
                    (line.amount for line in self.lines.all() if line.transaction_type == "DEBIT"),
                    Decimal("0.00"),
                )
            )

            if self.pk and self.lines.exists() and expected_closing != self.closing_balance:
                raise ValidationError(
                    "Statement closing balance does not agree with its opening balance and transactions."
                )

    def __str__(self):
        return f"{self.bank_account.name} - {self.statement_reference}"


class BankStatementLine(TimeStampedModel):
    class TransactionType(models.TextChoices):
        CREDIT = "CREDIT", "Credit / Money In"
        DEBIT = "DEBIT", "Debit / Money Out"

    statement = models.ForeignKey(
        BankStatement,
        on_delete=models.PROTECT,
        related_name="lines",
    )

    line_number = models.PositiveIntegerField()
    transaction_date = models.DateField()
    value_date = models.DateField(null=True, blank=True)

    description = models.CharField(max_length=500)
    reference = models.CharField(max_length=150, blank=True)

    transaction_type = models.CharField(
        max_length=10,
        choices=TransactionType.choices,
    )

    amount = models.DecimalField(max_digits=16, decimal_places=2)
    running_balance = models.DecimalField(
        max_digits=16,
        decimal_places=2,
        null=True,
        blank=True,
    )

    class Meta:
        ordering = ["transaction_date", "line_number"]
        constraints = [
            models.UniqueConstraint(
                fields=["statement", "line_number"],
                name="unique_bank_statement_line_number",
            ),
            models.CheckConstraint(
                condition=Q(amount__gt=0),
                name="bank_statement_line_amount_positive",
            ),
        ]

    def clean(self):
        super().clean()

        if self.statement_id:
            if not (
                self.statement.start_date
                <= self.transaction_date
                <= self.statement.end_date
            ):
                raise ValidationError(
                    {"transaction_date": "Transaction date must fall within the statement period."}
                )

    @property
    def signed_amount(self):
        if self.transaction_type == self.TransactionType.CREDIT:
            return self.amount
        return -self.amount

    @property
    def is_matched(self):
        return hasattr(self, "match")

    def __str__(self):
        return f"{self.transaction_date} - {self.description} - {self.amount}"


class BankReconciliation(TimeStampedModel):
    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        COMPLETED = "COMPLETED", "Completed"

    statement = models.OneToOneField(
        BankStatement,
        on_delete=models.PROTECT,
        related_name="reconciliation",
    )

    statement_balance = models.DecimalField(
        max_digits=16,
        decimal_places=2,
    )
    book_balance = models.DecimalField(
        max_digits=16,
        decimal_places=2,
    )
    adjusted_statement_balance = models.DecimalField(
        max_digits=16,
        decimal_places=2,
        default=Decimal("0.00"),
    )
    adjusted_book_balance = models.DecimalField(
        max_digits=16,
        decimal_places=2,
        default=Decimal("0.00"),
    )
    difference = models.DecimalField(
        max_digits=16,
        decimal_places=2,
        default=Decimal("0.00"),
    )

    notes = models.TextField(blank=True)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
    )

    prepared_by = models.ForeignKey(
        "accounts.User",
        on_delete=models.PROTECT,
        related_name="prepared_bank_reconciliations",
    )
    completed_by = models.ForeignKey(
        "accounts.User",
        on_delete=models.PROTECT,
        related_name="completed_bank_reconciliations",
        null=True,
        blank=True,
    )
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def clean(self):
        super().clean()

        if self.statement_id:
            if self.statement.status == BankStatement.Status.VOID:
                raise ValidationError("A void statement cannot be reconciled.")

            if self.statement_balance != self.statement.closing_balance:
                raise ValidationError(
                    {"statement_balance": "This must equal the statement closing balance."}
                )

        expected_difference = (
            self.adjusted_statement_balance - self.adjusted_book_balance
        )

        if self.difference != expected_difference:
            raise ValidationError(
                {
                    "difference": (
                        "Difference must equal adjusted statement balance "
                        "minus adjusted book balance."
                    )
                }
            )

        if self.status == self.Status.COMPLETED:
            if self.difference != Decimal("0.00"):
                raise ValidationError(
                    "A reconciliation can only be completed when the difference is zero."
                )

            if not self.completed_by_id or not self.completed_at:
                raise ValidationError(
                    "Completed reconciliation requires a user and completion timestamp."
                )

    def __str__(self):
        return f"Reconciliation - {self.statement}"


class BankTransactionMatch(TimeStampedModel):
    """
    Matches one bank statement line to one posted journal line.

    A statement CREDIT should match a journal debit to the bank ledger.
    A statement DEBIT should match a journal credit to the bank ledger.
    """

    statement_line = models.OneToOneField(
        BankStatementLine,
        on_delete=models.PROTECT,
        related_name="match",
    )

    journal_line = models.OneToOneField(
        JournalLine,
        on_delete=models.PROTECT,
        related_name="bank_reconciliation_match",
    )

    matched_by = models.ForeignKey(
        "accounts.User",
        on_delete=models.PROTECT,
        related_name="bank_transaction_matches",
    )
    matched_at = models.DateTimeField(default=timezone.now)
    notes = models.CharField(max_length=500, blank=True)

    class Meta:
        ordering = ["-matched_at"]

    def clean(self):
        super().clean()

        if not self.statement_line_id or not self.journal_line_id:
            return

        bank_account = self.statement_line.statement.bank_account
        journal_line = self.journal_line
        journal_entry = journal_line.entry

        if journal_entry.company_id != bank_account.company_id:
            raise ValidationError(
                {"journal_line": "Journal entry belongs to another company."}
            )

        if journal_line.account_id != bank_account.ledger_account_id:
            raise ValidationError(
                {"journal_line": "Journal line must use this bank account's ledger account."}
            )

        if journal_entry.status != "POSTED":
            raise ValidationError(
                {"journal_line": "Only posted journal entries can be matched."}
            )

        statement_line = self.statement_line

        if statement_line.transaction_type == BankStatementLine.TransactionType.CREDIT:
            if journal_line.debit != statement_line.amount or journal_line.credit != 0:
                raise ValidationError(
                    "A bank credit must match an equal debit to the bank ledger."
                )
        else:
            if journal_line.credit != statement_line.amount or journal_line.debit != 0:
                raise ValidationError(
                    "A bank debit must match an equal credit to the bank ledger."
                )

    def __str__(self):
        return f"Bank match - {self.statement_line_id}"


class ReconciliationAdjustment(TimeStampedModel):
    class AdjustmentType(models.TextChoices):
        DEPOSIT_IN_TRANSIT = "DEPOSIT_IN_TRANSIT", "Deposit in Transit"
        OUTSTANDING_PAYMENT = "OUTSTANDING_PAYMENT", "Outstanding Payment"
        BANK_CHARGE = "BANK_CHARGE", "Bank Charge"
        BANK_INTEREST = "BANK_INTEREST", "Bank Interest"

    reconciliation = models.ForeignKey(
        BankReconciliation,
        on_delete=models.PROTECT,
        related_name="adjustments",
    )

    adjustment_type = models.CharField(
        max_length=30,
        choices=AdjustmentType.choices,
    )

    description = models.CharField(max_length=300)

    amount = models.DecimalField(
        max_digits=16,
        decimal_places=2,
    )

    counter_account = models.ForeignKey(
        "finance.Account",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="bank_reconciliation_adjustments",
    )

    # Used for deposits in transit and outstanding payments.
    # This links to the original posted bank ledger transaction.
    journal_line = models.ForeignKey(
        JournalLine,
        on_delete=models.PROTECT,
        related_name="reconciliation_adjustments",
        null=True,
        blank=True,
    )

    # Used for bank charges and bank interest after the
    # corresponding adjustment journal has been posted.
    journal_entry = models.ForeignKey(
        "finance.JournalEntry",
        on_delete=models.PROTECT,
        related_name="reconciliation_adjustments",
        null=True,
        blank=True,
    )

    created_by = models.ForeignKey(
        "accounts.User",
        on_delete=models.PROTECT,
        related_name="created_reconciliation_adjustments",
    )

    class Meta:
        ordering = ["created_at"]
        constraints = [
            models.CheckConstraint(
                condition=Q(amount__gt=0),
                name="reconciliation_adjustment_amount_positive",
            ),
            models.UniqueConstraint(
                fields=["journal_line"],
                condition=models.Q(journal_line__isnull=False),
                name="unique_bank_reconciliation_adjustment_line",
            ),
        ]

    def clean(self):
        super().clean()

        if self.amount is not None and self.amount <= 0:
            raise ValidationError({
                "amount": "Adjustment amount must be greater than zero."
            })

        if not self.reconciliation_id:
            return

        statement = self.reconciliation.statement
        bank_account = statement.bank_account

        timing_types = {
            self.AdjustmentType.DEPOSIT_IN_TRANSIT,
            self.AdjustmentType.OUTSTANDING_PAYMENT,
        }

        book_types = {
            self.AdjustmentType.BANK_CHARGE,
            self.AdjustmentType.BANK_INTEREST,
        }

        if self.adjustment_type == self.AdjustmentType.BANK_CHARGE:
            if not self.counter_account:
                raise ValidationError({
                    "counter_account": (
                        "Select an expense account for a bank charge."
                    )
                })

            if self.counter_account.account_type != "EXPENSE":
                raise ValidationError({
                    "counter_account": (
                        "Bank charges must use an EXPENSE account."
                    )
                })

        elif self.adjustment_type == self.AdjustmentType.BANK_INTEREST:
            if not self.counter_account:
                raise ValidationError({
                    "counter_account": (
                        "Select an income account for bank interest."
                    )
                })

            if self.counter_account.account_type != "INCOME":
                raise ValidationError({
                    "counter_account": (
                        "Bank interest must use an INCOME account."
                    )
                })

        if self.counter_account:
            if self.counter_account.company_id != bank_account.company_id:
                raise ValidationError({
                    "counter_account": (
                        "The selected account must belong to the same company."
                    )
                })

            if not self.counter_account.is_active:
                raise ValidationError({
                    "counter_account": "The selected account is inactive."
                })

        if self.adjustment_type in timing_types:
            if not self.journal_line_id:
                raise ValidationError({
                    "journal_line": "A posted bank ledger journal line is required."
                })

            if self.journal_entry_id:
                raise ValidationError({
                    "journal_entry": "Timing differences must not create another journal entry."
                })

            line = self.journal_line

            if line.account_id != bank_account.ledger_account_id:
                raise ValidationError({
                    "journal_line": "The journal line must belong to this bank account."
                })

            if line.entry.company_id != bank_account.company_id:
                raise ValidationError({
                    "journal_line": "The journal entry belongs to another company."
                })

            if line.entry.status != "POSTED":
                raise ValidationError({
                    "journal_line": "Only posted journal entries can be used."
                })

            if line.entry.entry_date > statement.end_date:
                raise ValidationError({
                    "journal_line": "The journal entry is after the statement period."
                })

            if self.adjustment_type == self.AdjustmentType.DEPOSIT_IN_TRANSIT:
                if line.debit != self.amount or line.credit != 0:
                    raise ValidationError({
                        "journal_line": "A deposit in transit must match a bank ledger debit."
                    })

            if self.adjustment_type == self.AdjustmentType.OUTSTANDING_PAYMENT:
                if line.credit != self.amount or line.debit != 0:
                    raise ValidationError({
                        "journal_line": "An outstanding payment must match a bank ledger credit."
                    })

        elif self.adjustment_type in book_types:
            if not self.journal_entry_id:
                raise ValidationError({
                    "journal_entry": "A posted adjustment journal entry is required."
                })

            if self.journal_line_id:
                raise ValidationError({
                    "journal_line": "Bank charges and interest use an adjustment journal entry."
                })

            if self.journal_entry.company_id != bank_account.company_id:
                raise ValidationError({
                    "journal_entry": "The journal entry belongs to another company."
                })

            if self.journal_entry.status != "POSTED":
                raise ValidationError({
                    "journal_entry": "The adjustment journal must be posted."
                })

    def __str__(self):
        return (
            f"{self.get_adjustment_type_display()} - "
            f"{self.amount} - {self.reconciliation_id}"
        )
