
import uuid

from django.conf import settings
from django.db import models
from django.db.models import Q
from decimal import Decimal, ROUND_HALF_UP
from django.core.exceptions import ValidationError

class TimeStampedModel(models.Model):
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class FiscalYear(TimeStampedModel):
    class Status(models.TextChoices):
        OPEN = "OPEN", "Open"
        CLOSED = "CLOSED", "Closed"

    company = models.ForeignKey(
        "organizations.Company",
        on_delete=models.PROTECT,
        related_name="fiscal_years"
    )
    name = models.CharField(max_length=50)
    start_date = models.DateField()
    end_date = models.DateField()
    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.OPEN
    )

    class Meta:
        ordering = ["-start_date"]
        constraints = [
            models.UniqueConstraint(
                fields=["company", "name"],
                name="unique_fiscal_year_name"
            ),
            models.CheckConstraint(
                condition=Q(end_date__gte=models.F("start_date")),
                name="finance_fiscal_year_valid_dates"
            )
        ]

    def __str__(self):
        return f"{self.company.name} - {self.name}"


class AccountingPeriod(TimeStampedModel):
    class Status(models.TextChoices):
        OPEN = "OPEN", "Open"
        CLOSED = "CLOSED", "Closed"

    company = models.ForeignKey(
        "organizations.Company",
        on_delete=models.PROTECT,
        related_name="accounting_periods"
    )
    fiscal_year = models.ForeignKey(
        FiscalYear,
        on_delete=models.PROTECT,
        related_name="periods"
    )
    name = models.CharField(max_length=50)
    start_date = models.DateField()
    end_date = models.DateField()
    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.OPEN
    )

    class Meta:
        ordering = ["-start_date"]
        constraints = [
            models.UniqueConstraint(
                fields=["company", "name"],
                name="unique_accounting_period_name"
            ),
            models.CheckConstraint(
                condition=Q(end_date__gte=models.F("start_date")),
                name="finance_period_valid_dates"
            )
        ]

    def __str__(self):
        return f"{self.name} - {self.company.name}"

    def clean(self):
        from django.core.exceptions import ValidationError

        if self.fiscal_year_id and self.company_id:
            if self.fiscal_year.company_id != self.company_id:
                raise ValidationError(
                    "Fiscal year must belong to the selected company."
                )

            if (
                self.start_date < self.fiscal_year.start_date
                or self.end_date > self.fiscal_year.end_date
            ):
                raise ValidationError(
                    "Accounting period must fall within its fiscal year."
                )


class Account(TimeStampedModel):
    class AccountType(models.TextChoices):
        ASSET = "ASSET", "Asset"
        LIABILITY = "LIABILITY", "Liability"
        EQUITY = "EQUITY", "Equity"
        INCOME = "INCOME", "Income"
        EXPENSE = "EXPENSE", "Expense"

    company = models.ForeignKey(
        "organizations.Company",
        on_delete=models.PROTECT,
        related_name="chart_of_accounts"
    )
    code = models.CharField(max_length=20)
    name = models.CharField(max_length=150)
    account_type = models.CharField(
        max_length=15,
        choices=AccountType.choices
    )
    description = models.TextField(blank=True)

    parent = models.ForeignKey(
        "self",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="children"
    )

    is_control_account = models.BooleanField(default=False)
    allow_manual_entries = models.BooleanField(default=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["code"]
        constraints = [
            models.UniqueConstraint(
                fields=["company", "code"],
                name="unique_company_account_code"
            )
        ]

    def __str__(self):
        return f"{self.code} - {self.name}"

    def clean(self):
        from django.core.exceptions import ValidationError

        if self.parent_id:
            if self.parent.company_id != self.company_id:
                raise ValidationError(
                    "Parent account must belong to the same company."
                )

            if self.pk and self.parent_id == self.pk:
                raise ValidationError(
                    "An account cannot be its own parent."
                )


class JournalEntry(TimeStampedModel):
    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        POSTED = "POSTED", "Posted"
        REVERSED = "REVERSED", "Reversed"

    company = models.ForeignKey(
        "organizations.Company",
        on_delete=models.PROTECT,
        related_name="journal_entries"
    )
    period = models.ForeignKey(
        AccountingPeriod,
        on_delete=models.PROTECT,
        related_name="journal_entries"
    )

    entry_number = models.CharField(max_length=40)
    entry_date = models.DateField()
    reference = models.CharField(max_length=100, blank=True)
    description = models.TextField()

    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.DRAFT
    )

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="created_journal_entries"
    )
    posted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="posted_journal_entries"
    )
    posted_at = models.DateTimeField(null=True, blank=True)

    reversal_of = models.OneToOneField(
        "self",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="reversal_entry"
    )

    class Meta:
        ordering = ["-entry_date", "-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["company", "entry_number"],
                name="unique_company_journal_number"
            )
        ]
        indexes = [
            models.Index(fields=["company", "entry_date"]),
            models.Index(fields=["company", "status"])
        ]

    def __str__(self):
        return self.entry_number

    def clean(self):
        from django.core.exceptions import ValidationError

        if self.period_id and self.company_id:
            if self.period.company_id != self.company_id:
                raise ValidationError(
                    "Journal and accounting period must belong to the same company."
                )

            if not (
                self.period.start_date
                <= self.entry_date
                <= self.period.end_date
            ):
                raise ValidationError(
                    "Journal date must fall within the accounting period."
                )


class JournalLine(TimeStampedModel):
    entry = models.ForeignKey(
        JournalEntry,
        on_delete=models.PROTECT,
        related_name="lines"
    )
    account = models.ForeignKey(
        Account,
        on_delete=models.PROTECT,
        related_name="journal_lines"
    )
    description = models.CharField(max_length=255, blank=True)

    debit = models.DecimalField(
        max_digits=16,
        decimal_places=2,
        default=0
    )
    credit = models.DecimalField(
        max_digits=16,
        decimal_places=2,
        default=0
    )

    class Meta:
        ordering = ["created_at"]
        constraints = [
            models.CheckConstraint(
                condition=Q(debit__gte=0) & Q(credit__gte=0),
                name="journal_line_nonnegative_amounts"
            ),
            models.CheckConstraint(
                condition=Q(debit=0) | Q(credit=0),
                name="journal_line_one_side_only"
            )
        ]

    def __str__(self):
        return f"{self.entry.entry_number} - {self.account.name}"

    def clean(self):
        from django.core.exceptions import ValidationError

        if self.entry_id and self.account_id:
            if self.entry.company_id != self.account.company_id:
                raise ValidationError(
                    "Journal account must belong to the same company."
                )

        if self.debit == 0 and self.credit == 0:
            raise ValidationError(
                "Enter either a debit or a credit amount."
            )


# ---------------------------------------------------------
# ACCOUNTS RECEIVABLE
# ---------------------------------------------------------

class Customer(TimeStampedModel):
    company = models.ForeignKey(
        "organizations.Company",
        on_delete=models.PROTECT,
        related_name="finance_customers",
    )

    customer_code = models.CharField(max_length=40, blank=True)
    name = models.CharField(max_length=200)
    contact_person = models.CharField(max_length=150, blank=True)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=30, blank=True)

    tax_number = models.CharField(max_length=100, blank=True)
    billing_address = models.TextField(blank=True)
    country = models.CharField(max_length=100, default="Kenya")

    payment_terms_days = models.PositiveIntegerField(default=30)
    notes = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(
                fields=["company", "customer_code"],
                condition=~Q(customer_code=""),
                name="unique_company_customer_code",
            ),
        ]
        indexes = [
            models.Index(fields=["company", "name"]),
            models.Index(fields=["company", "is_active"]),
        ]

    def __str__(self):
        return f"{self.name} ({self.company.name})"


class Invoice(TimeStampedModel):
    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        ISSUED = "ISSUED", "Issued"
        PARTIALLY_PAID = "PARTIALLY_PAID", "Partially paid"
        PAID = "PAID", "Paid"
        VOID = "VOID", "Void"

    company = models.ForeignKey(
        "organizations.Company",
        on_delete=models.PROTECT,
        related_name="customer_invoices",
    )
    customer = models.ForeignKey(
        Customer,
        on_delete=models.PROTECT,
        related_name="invoices",
    )

    invoice_number = models.CharField(max_length=50)
    invoice_date = models.DateField()
    due_date = models.DateField()

    currency_code = models.CharField(max_length=3, default="KES")

    # The accounts receivable control account to debit when issued.
    receivable_account = models.ForeignKey(
        Account,
        on_delete=models.PROTECT,
        related_name="customer_invoices",
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
    )

    reference = models.CharField(max_length=100, blank=True)
    notes = models.TextField(blank=True)
    terms_and_conditions = models.TextField(blank=True)

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="created_customer_invoices",
    )
    issued_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="issued_customer_invoices",
    )
    issued_at = models.DateTimeField(null=True, blank=True)

    journal_entry = models.OneToOneField(
        JournalEntry,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="source_invoice",
    )

    class Meta:
        ordering = ["-invoice_date", "-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["company", "invoice_number"],
                name="unique_company_invoice_number",
            ),
            models.CheckConstraint(
                condition=Q(due_date__gte=models.F("invoice_date")),
                name="invoice_due_date_valid",
            ),
        ]
        indexes = [
            models.Index(fields=["company", "invoice_date"]),
            models.Index(fields=["company", "status"]),
            models.Index(fields=["company", "due_date"]),
        ]

    def clean(self):
        from django.core.exceptions import ValidationError

        if self.customer_id and self.company_id:
            if self.customer.company_id != self.company_id:
                raise ValidationError(
                    "Customer must belong to the invoice company."
                )

        if self.receivable_account_id and self.company_id:
            if self.receivable_account.company_id != self.company_id:
                raise ValidationError(
                    "Receivable account must belong to the invoice company."
                )

            if (
                self.receivable_account.account_type
                != Account.AccountType.ASSET
            ):
                raise ValidationError(
                    "Receivable account must be an ASSET account."
                )

    def __str__(self):
        return self.invoice_number

    @property
    def subtotal(self):
        return sum(
            (line.line_subtotal for line in self.lines.all()),
            Decimal("0.00"),
        )

    @property
    def total_discount(self):
        return sum(
            (line.discount_amount for line in self.lines.all()),
            Decimal("0.00"),
        )

    @property
    def total_tax(self):
        return sum(
            (line.tax_amount for line in self.lines.all()),
            Decimal("0.00"),
        )

    @property
    def total_amount(self):
        return sum(
            (line.line_total for line in self.lines.all()),
            Decimal("0.00"),
        )

    @property
    def amount_paid(self):
        return sum(
            (
                allocation.amount
                for allocation in self.payment_allocations.filter(
                    payment__status=CustomerPayment.Status.POSTED
                )
            ),
            Decimal("0.00"),
        )

    @property
    def balance_due(self):
        return self.total_amount - self.amount_paid

    @property
    def is_overdue(self):
        from django.utils import timezone

        return (
            self.status in [
                self.Status.ISSUED,
                self.Status.PARTIALLY_PAID,
            ]
            and self.due_date < timezone.localdate()
            and self.balance_due > Decimal("0.00")
        )


class InvoiceLine(TimeStampedModel):
    invoice = models.ForeignKey(
        Invoice,
        on_delete=models.CASCADE,
        related_name="lines",
    )

    description = models.CharField(max_length=255)

    quantity = models.DecimalField(
        max_digits=12,
        decimal_places=3,
        default=Decimal("1.000"),
    )
    unit_price = models.DecimalField(
        max_digits=16,
        decimal_places=2,
    )

    discount_rate = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal("0.00"),
    )
    tax_rate = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal("0.00"),
    )

    # Revenue account credited when the invoice is issued.
    income_account = models.ForeignKey(
        Account,
        on_delete=models.PROTECT,
        related_name="invoice_lines",
    )

    # Required when tax_rate is greater than zero.
    tax_account = models.ForeignKey(
        Account,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="tax_invoice_lines",
    )

    line_subtotal = models.DecimalField(
        max_digits=16,
        decimal_places=2,
        default=Decimal("0.00"),
    )
    discount_amount = models.DecimalField(
        max_digits=16,
        decimal_places=2,
        default=Decimal("0.00"),
    )
    taxable_amount = models.DecimalField(
        max_digits=16,
        decimal_places=2,
        default=Decimal("0.00"),
    )
    tax_amount = models.DecimalField(
        max_digits=16,
        decimal_places=2,
        default=Decimal("0.00"),
    )
    line_total = models.DecimalField(
        max_digits=16,
        decimal_places=2,
        default=Decimal("0.00"),
    )

    class Meta:
        ordering = ["created_at"]

        constraints = [
            models.CheckConstraint(
                condition=Q(quantity__gt=0),
                name="invoice_line_quantity_positive",
            ),
            models.CheckConstraint(
                condition=Q(unit_price__gte=0),
                name="invoice_line_unit_price_nonnegative",
            ),
            models.CheckConstraint(
                condition=Q(discount_rate__gte=0)
                & Q(discount_rate__lte=100),
                name="invoice_line_discount_rate_valid",
            ),
            models.CheckConstraint(
                condition=Q(tax_rate__gte=0)
                & Q(tax_rate__lte=100),
                name="invoice_line_tax_rate_valid",
            ),
        ]

    def calculate_amounts(self):
        cents = Decimal("0.01")

        self.line_subtotal = (
            self.quantity * self.unit_price
        ).quantize(cents, rounding=ROUND_HALF_UP)

        self.discount_amount = (
            self.line_subtotal * self.discount_rate / Decimal("100")
        ).quantize(cents, rounding=ROUND_HALF_UP)

        self.taxable_amount = (
            self.line_subtotal - self.discount_amount
        ).quantize(cents, rounding=ROUND_HALF_UP)

        self.tax_amount = (
            self.taxable_amount * self.tax_rate / Decimal("100")
        ).quantize(cents, rounding=ROUND_HALF_UP)

        self.line_total = (
            self.taxable_amount + self.tax_amount
        ).quantize(cents, rounding=ROUND_HALF_UP)

    def clean(self):
        from django.core.exceptions import ValidationError

        if self.invoice_id and self.income_account_id:
            if self.invoice.company_id != self.income_account.company_id:
                raise ValidationError(
                    "Income account must belong to the invoice company."
                )

            if self.income_account.account_type != Account.AccountType.INCOME:
                raise ValidationError(
                    "The selected income account must be an INCOME account."
                )

        if self.invoice_id and self.tax_account_id:
            if self.invoice.company_id != self.tax_account.company_id:
                raise ValidationError(
                    "Tax account must belong to the invoice company."
                )

            if self.tax_account.account_type != Account.AccountType.LIABILITY:
                raise ValidationError(
                    "The selected tax account must be a LIABILITY account."
                )

        if self.tax_rate > 0 and not self.tax_account_id:
            raise ValidationError(
                "Select a tax liability account when tax is charged."
            )

    def save(self, *args, **kwargs):
        self.calculate_amounts()
        super().save(*args, **kwargs)

    def __str__(self):
        return self.description


class CustomerPayment(TimeStampedModel):
    class Method(models.TextChoices):
        CASH = "CASH", "Cash"
        BANK_TRANSFER = "BANK_TRANSFER", "Bank transfer"
        MPESA = "MPESA", "M-Pesa"
        CHEQUE = "CHEQUE", "Cheque"
        CARD = "CARD", "Card"
        OTHER = "OTHER", "Other"

    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        POSTED = "POSTED", "Posted"
        VOID = "VOID", "Void"

    company = models.ForeignKey(
        "organizations.Company",
        on_delete=models.PROTECT,
        related_name="customer_payments",
    )
    customer = models.ForeignKey(
        Customer,
        on_delete=models.PROTECT,
        related_name="payments",
    )

    receipt_number = models.CharField(max_length=50)
    payment_date = models.DateField()

    amount = models.DecimalField(
        max_digits=16,
        decimal_places=2,
    )
    currency_code = models.CharField(max_length=3, default="KES")

    method = models.CharField(
        max_length=20,
        choices=Method.choices,
    )

    # Bank, cash or other asset account receiving the money.
    deposit_account = models.ForeignKey(
        Account,
        on_delete=models.PROTECT,
        related_name="customer_deposits",
    )

    reference = models.CharField(max_length=150, blank=True)
    notes = models.TextField(blank=True)

    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.DRAFT,
    )

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="created_customer_payments",
    )
    posted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="posted_customer_payments",
    )
    posted_at = models.DateTimeField(null=True, blank=True)

    journal_entry = models.OneToOneField(
        JournalEntry,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="source_customer_payment",
    )

    class Meta:
        ordering = ["-payment_date", "-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["company", "receipt_number"],
                name="unique_company_receipt_number",
            ),
            models.CheckConstraint(
                condition=Q(amount__gt=0),
                name="customer_payment_amount_positive",
            ),
        ]
        indexes = [
            models.Index(fields=["company", "payment_date"]),
            models.Index(fields=["company", "status"]),
        ]

    def clean(self):
        from django.core.exceptions import ValidationError

        if self.customer_id and self.company_id:
            if self.customer.company_id != self.company_id:
                raise ValidationError(
                    "Customer must belong to the payment company."
                )

        if self.deposit_account_id and self.company_id:
            if self.deposit_account.company_id != self.company_id:
                raise ValidationError(
                    "Deposit account must belong to the payment company."
                )

            if self.deposit_account.account_type != Account.AccountType.ASSET:
                raise ValidationError(
                    "Deposit account must be an ASSET account."
                )

    def __str__(self):
        return self.receipt_number


class PaymentAllocation(TimeStampedModel):
    payment = models.ForeignKey(
        CustomerPayment,
        on_delete=models.PROTECT,
        related_name="allocations",
    )
    invoice = models.ForeignKey(
        Invoice,
        on_delete=models.PROTECT,
        related_name="payment_allocations",
    )

    amount = models.DecimalField(
        max_digits=16,
        decimal_places=2,
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["payment", "invoice"],
                name="unique_payment_invoice_allocation",
            ),
            models.CheckConstraint(
                condition=Q(amount__gt=0),
                name="payment_allocation_amount_positive",
            ),
        ]

    def clean(self):
        from django.core.exceptions import ValidationError

        if self.payment_id and self.invoice_id:
            if self.payment.company_id != self.invoice.company_id:
                raise ValidationError(
                    "Payment and invoice must belong to the same company."
                )

            if self.payment.customer_id != self.invoice.customer_id:
                raise ValidationError(
                    "Payment and invoice must belong to the same customer."
                )

            if self.payment.currency_code != self.invoice.currency_code:
                raise ValidationError(
                    "Payment and invoice currencies must match."
                )

    def __str__(self):
        return (
            f"{self.payment.receipt_number} -> "
            f"{self.invoice.invoice_number}"
        )


class Supplier(TimeStampedModel):
    company = models.ForeignKey(
        "organizations.Company",
        on_delete=models.PROTECT,
        related_name="finance_suppliers",
    )

    supplier_code = models.CharField(max_length=50, blank=True)
    name = models.CharField(max_length=255)

    contact_person = models.CharField(max_length=255, blank=True)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=30, blank=True)

    tax_number = models.CharField(max_length=100, blank=True)
    registration_number = models.CharField(max_length=100, blank=True)

    billing_address = models.TextField(blank=True)
    country = models.CharField(max_length=100, default="Kenya")

    payment_terms_days = models.PositiveIntegerField(default=30)
    notes = models.TextField(blank=True)

    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(
                fields=["company", "supplier_code"],
                condition=~Q(supplier_code=""),
                name="unique_supplier_code_per_company",
            ),
        ]
        indexes = [
            models.Index(fields=["company", "name"]),
            models.Index(fields=["company", "is_active"]),
        ]

    def __str__(self):
        return f"{self.supplier_code or self.name} - {self.name}"

    def clean(self):
        if self.supplier_code:
            self.supplier_code = self.supplier_code.strip().upper()

        if not self.name.strip():
            raise ValidationError({"name": "Supplier name is required."})


class SupplierBill(TimeStampedModel):
    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        POSTED = "POSTED", "Posted"
        PARTIALLY_PAID = "PARTIALLY_PAID", "Partially Paid"
        PAID = "PAID", "Paid"
        VOID = "VOID", "Void"

    company = models.ForeignKey(
        "organizations.Company",
        on_delete=models.PROTECT,
        related_name="supplier_bills",
    )

    supplier = models.ForeignKey(
        Supplier,
        on_delete=models.PROTECT,
        related_name="bills",
    )

    bill_number = models.CharField(max_length=100)
    supplier_invoice_number = models.CharField(max_length=100, blank=True)

    bill_date = models.DateField()
    due_date = models.DateField()

    currency_code = models.CharField(max_length=3, default="KES")

    payable_account = models.ForeignKey(
        Account,
        on_delete=models.PROTECT,
        related_name="supplier_bills",
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
    )

    reference = models.CharField(max_length=255, blank=True)
    notes = models.TextField(blank=True)
    terms = models.TextField(blank=True)

    created_by = models.ForeignKey(
        "accounts.User",
        on_delete=models.PROTECT,
        related_name="created_supplier_bills",
    )

    posted_by = models.ForeignKey(
        "accounts.User",
        on_delete=models.PROTECT,
        related_name="posted_supplier_bills",
        null=True,
        blank=True,
    )

    posted_at = models.DateTimeField(null=True, blank=True)

    journal_entry = models.OneToOneField(
        JournalEntry,
        on_delete=models.PROTECT,
        related_name="supplier_bill",
        null=True,
        blank=True,
    )

    class Meta:
        ordering = ["-bill_date", "-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["company", "bill_number"],
                name="unique_supplier_bill_number_per_company",
            ),
            models.CheckConstraint(
                condition=Q(due_date__gte=models.F("bill_date")),
                name="supplier_bill_due_date_valid",
            ),
        ]
        indexes = [
            models.Index(fields=["company", "bill_date"]),
            models.Index(fields=["company", "status"]),
            models.Index(fields=["company", "due_date"]),
        ]

    def __str__(self):
        return f"{self.bill_number} - {self.supplier.name}"

    @property
    def subtotal(self):
        return sum(
            (line.line_subtotal for line in self.lines.all()),
            Decimal("0.00"),
        )

    @property
    def total_discount(self):
        return sum(
            (line.discount_amount for line in self.lines.all()),
            Decimal("0.00"),
        )

    @property
    def total_tax(self):
        return sum(
            (line.tax_amount for line in self.lines.all()),
            Decimal("0.00"),
        )

    @property
    def total_amount(self):
        return sum(
            (line.line_total for line in self.lines.all()),
            Decimal("0.00"),
        )

    @property
    def amount_paid(self):
        return sum(
            (
                allocation.amount
                for allocation in self.payment_allocations.filter(
                    payment__status=SupplierPayment.Status.POSTED
                )
            ),
            Decimal("0.00"),
        )

    @property
    def balance_due(self):
        return self.total_amount - self.amount_paid

    @property
    def is_overdue(self):
        from django.utils import timezone

        return (
            self.status in [
                self.Status.POSTED,
                self.Status.PARTIALLY_PAID,
            ]
            and self.balance_due > Decimal("0.00")
            and self.due_date < timezone.localdate()
        )

    def clean(self):
        if self.supplier_id and self.company_id:
            if self.supplier.company_id != self.company_id:
                raise ValidationError(
                    {"supplier": "Supplier must belong to this company."}
                )

        if self.payable_account_id and self.company_id:
            if self.payable_account.company_id != self.company_id:
                raise ValidationError(
                    {"payable_account": "Account must belong to this company."}
                )

            if self.payable_account.account_type != "LIABILITY":
                raise ValidationError(
                    {"payable_account": "Payables account must be a LIABILITY account."}
                )

        if self.due_date < self.bill_date:
            raise ValidationError(
                {"due_date": "Due date cannot be earlier than bill date."}
            )

    def save(self, *args, **kwargs):
        if self.currency_code:
            self.currency_code = self.currency_code.upper()
        super().save(*args, **kwargs)


class SupplierBillLine(TimeStampedModel):
    bill = models.ForeignKey(
        SupplierBill,
        on_delete=models.CASCADE,
        related_name="lines",
    )

    description = models.CharField(max_length=255)

    quantity = models.DecimalField(
        max_digits=12,
        decimal_places=3,
        default=Decimal("1.000"),
    )

    unit_price = models.DecimalField(
        max_digits=16,
        decimal_places=2,
    )

    discount_rate = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal("0.00"),
    )

    tax_rate = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal("0.00"),
    )

    expense_account = models.ForeignKey(
        Account,
        on_delete=models.PROTECT,
        related_name="supplier_bill_lines",
    )

    tax_account = models.ForeignKey(
        Account,
        on_delete=models.PROTECT,
        related_name="supplier_bill_tax_lines",
        null=True,
        blank=True,
    )

    line_subtotal = models.DecimalField(
        max_digits=16,
        decimal_places=2,
        default=Decimal("0.00"),
    )

    discount_amount = models.DecimalField(
        max_digits=16,
        decimal_places=2,
        default=Decimal("0.00"),
    )

    taxable_amount = models.DecimalField(
        max_digits=16,
        decimal_places=2,
        default=Decimal("0.00"),
    )

    tax_amount = models.DecimalField(
        max_digits=16,
        decimal_places=2,
        default=Decimal("0.00"),
    )

    line_total = models.DecimalField(
        max_digits=16,
        decimal_places=2,
        default=Decimal("0.00"),
    )

    class Meta:
        ordering = ["created_at"]
        constraints = [
            models.CheckConstraint(
                condition=Q(quantity__gt=0),
                name="supplier_bill_line_quantity_positive",
            ),
            models.CheckConstraint(
                condition=Q(unit_price__gte=0),
                name="supplier_bill_line_price_nonnegative",
            ),
            models.CheckConstraint(
                condition=Q(discount_rate__gte=0) & Q(discount_rate__lte=100),
                name="supplier_bill_discount_rate_valid",
            ),
            models.CheckConstraint(
                condition=Q(tax_rate__gte=0) & Q(tax_rate__lte=100),
                name="supplier_bill_tax_rate_valid",
            ),
        ]

    def calculate_amounts(self):
        self.line_subtotal = (
            self.quantity * self.unit_price
        ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

        self.discount_amount = (
            self.line_subtotal * self.discount_rate / Decimal("100")
        ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

        self.taxable_amount = self.line_subtotal - self.discount_amount

        self.tax_amount = (
            self.taxable_amount * self.tax_rate / Decimal("100")
        ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

        self.line_total = self.taxable_amount + self.tax_amount

    def clean(self):
        if not self.bill_id:
            return

        if self.bill.status != SupplierBill.Status.DRAFT:
            raise ValidationError(
                "You can only edit lines on draft supplier bills."
            )

        if self.expense_account_id:
            if self.expense_account.company_id != self.bill.company_id:
                raise ValidationError(
                    {"expense_account": "Expense account belongs to another company."}
                )

            if self.expense_account.account_type != "EXPENSE":
                raise ValidationError(
                    {"expense_account": "Account must be an EXPENSE account."}
                )

        if self.tax_account_id:
            if self.tax_account.company_id != self.bill.company_id:
                raise ValidationError(
                    {"tax_account": "Tax account belongs to another company."}
                )

            if self.tax_account.account_type != "ASSET":
                raise ValidationError(
                    {"tax_account": "Recoverable input tax account must be an ASSET account."}
                )

        if self.tax_rate > 0 and not self.tax_account_id:
            raise ValidationError(
                {"tax_account": "A recoverable input tax account is required when tax is applied."}
            )

    def save(self, *args, **kwargs):
        self.calculate_amounts()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.bill.bill_number} - {self.description}"


class SupplierPayment(TimeStampedModel):
    class Method(models.TextChoices):
        CASH = "CASH", "Cash"
        BANK_TRANSFER = "BANK_TRANSFER", "Bank Transfer"
        MPESA = "MPESA", "M-Pesa"
        CHEQUE = "CHEQUE", "Cheque"
        CARD = "CARD", "Card"
        OTHER = "OTHER", "Other"

    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        POSTED = "POSTED", "Posted"
        VOID = "VOID", "Void"

    company = models.ForeignKey(
        "organizations.Company",
        on_delete=models.PROTECT,
        related_name="supplier_payments",
    )

    supplier = models.ForeignKey(
        Supplier,
        on_delete=models.PROTECT,
        related_name="payments",
    )

    receipt_number = models.CharField(max_length=100)
    payment_date = models.DateField()

    amount = models.DecimalField(
        max_digits=16,
        decimal_places=2,
    )

    currency_code = models.CharField(max_length=3, default="KES")

    method = models.CharField(
        max_length=20,
        choices=Method.choices,
        default=Method.BANK_TRANSFER,
    )

    deposit_account = models.ForeignKey(
        Account,
        on_delete=models.PROTECT,
        related_name="supplier_payments",
    )

    reference = models.CharField(max_length=255, blank=True)
    notes = models.TextField(blank=True)

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
    )

    created_by = models.ForeignKey(
        "accounts.User",
        on_delete=models.PROTECT,
        related_name="created_supplier_payments",
    )

    posted_by = models.ForeignKey(
        "accounts.User",
        on_delete=models.PROTECT,
        related_name="posted_supplier_payments",
        null=True,
        blank=True,
    )

    posted_at = models.DateTimeField(null=True, blank=True)

    journal_entry = models.OneToOneField(
        JournalEntry,
        on_delete=models.PROTECT,
        related_name="supplier_payment",
        null=True,
        blank=True,
    )

    class Meta:
        ordering = ["-payment_date", "-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["company", "receipt_number"],
                name="unique_supplier_payment_number_per_company",
            ),
            models.CheckConstraint(
                condition=Q(amount__gt=0),
                name="supplier_payment_amount_positive",
            ),
        ]
        indexes = [
            models.Index(fields=["company", "payment_date"]),
            models.Index(fields=["company", "status"]),
        ]

    def clean(self):
        if self.supplier_id and self.company_id:
            if self.supplier.company_id != self.company_id:
                raise ValidationError(
                    {"supplier": "Supplier must belong to this company."}
                )

        if self.deposit_account_id and self.company_id:
            if self.deposit_account.company_id != self.company_id:
                raise ValidationError(
                    {"deposit_account": "Account must belong to this company."}
                )

            if self.deposit_account.account_type != "ASSET":
                raise ValidationError(
                    {"deposit_account": "Payment account must be an ASSET account."}
                )

        if self.amount is not None and self.amount <= 0:
            raise ValidationError(
                {"amount": "Payment amount must be greater than zero."}
            )

    def save(self, *args, **kwargs):
        if self.currency_code:
            self.currency_code = self.currency_code.upper()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.receipt_number} - {self.supplier.name}"


class SupplierPaymentAllocation(TimeStampedModel):
    payment = models.ForeignKey(
        SupplierPayment,
        on_delete=models.PROTECT,
        related_name="allocations",
    )

    bill = models.ForeignKey(
        SupplierBill,
        on_delete=models.PROTECT,
        related_name="payment_allocations",
    )

    amount = models.DecimalField(
        max_digits=16,
        decimal_places=2,
    )

    class Meta:
        ordering = ["created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["payment", "bill"],
                name="unique_supplier_payment_bill_allocation",
            ),
            models.CheckConstraint(
                condition=Q(amount__gt=0),
                name="supplier_payment_allocation_positive",
            ),
        ]

    def clean(self):
        if not self.payment_id or not self.bill_id:
            return

        if self.payment.company_id != self.bill.company_id:
            raise ValidationError(
                "Payment and bill must belong to the same company."
            )

        if self.payment.supplier_id != self.bill.supplier_id:
            raise ValidationError(
                "Payment and bill must belong to the same supplier."
            )

        if self.payment.currency_code != self.bill.currency_code:
            raise ValidationError(
                "Payment and bill currencies must match."
            )

        if self.bill.status not in [
            SupplierBill.Status.POSTED,
            SupplierBill.Status.PARTIALLY_PAID,
        ]:
            raise ValidationError(
                "Payments can only be allocated to posted or partially paid bills."
            )

        if self.amount <= 0:
            raise ValidationError(
                {"amount": "Allocation amount must be greater than zero."}
            )

    def __str__(self):
        return (
            f"{self.payment.receipt_number} -> "
            f"{self.bill.bill_number}"
        )
