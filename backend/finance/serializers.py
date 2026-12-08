
from django.db.models import Sum

from rest_framework import serializers

from finance.models import (
    FiscalYear,
    AccountingPeriod,
    Account,
    JournalEntry,
    JournalLine,
)

from finance.models import (
    Supplier,
    SupplierBill,
    SupplierBillLine,
    SupplierPayment,
    SupplierPaymentAllocation,
    Account,
)

def validate_company_unchanged(instance, attrs):
    """
    Company ownership must not change after a financial
    record has been created.
    """
    if instance and "company" in attrs:
        if attrs["company"].id != instance.company_id:
            raise serializers.ValidationError({
                "company": "Company ownership cannot be changed after creation."
            })


class FiscalYearSerializer(serializers.ModelSerializer):
    company_name = serializers.CharField(
        source="company.name",
        read_only=True
    )

    class Meta:
        model = FiscalYear
        fields = "__all__"
        read_only_fields = (
            "id",
            "status",
            "created_at",
            "updated_at",
        )

    def validate(self, attrs):
        validate_company_unchanged(self.instance, attrs)

        company = attrs.get(
            "company",
            getattr(self.instance, "company", None)
        )
        start = attrs.get(
            "start_date",
            getattr(self.instance, "start_date", None)
        )
        end = attrs.get(
            "end_date",
            getattr(self.instance, "end_date", None)
        )

        if start and end and end < start:
            raise serializers.ValidationError(
                "Fiscal year end date cannot precede its start date."
            )

        if self.instance and self.instance.status == "CLOSED":
            raise serializers.ValidationError(
                "A closed fiscal year cannot be edited."
            )

        if company and start and end:
            overlapping = FiscalYear.objects.filter(
                company=company,
                start_date__lte=end,
                end_date__gte=start,
            )

            if self.instance:
                overlapping = overlapping.exclude(
                    pk=self.instance.pk
                )

            if overlapping.exists():
                raise serializers.ValidationError({
                    "start_date": (
                        "This fiscal year overlaps another fiscal year "
                        "belonging to the same company."
                    )
                })

        return attrs


class AccountingPeriodSerializer(serializers.ModelSerializer):
    company_name = serializers.CharField(
        source="company.name",
        read_only=True
    )
    fiscal_year_name = serializers.CharField(
        source="fiscal_year.name",
        read_only=True
    )

    class Meta:
        model = AccountingPeriod
        fields = "__all__"
        read_only_fields = (
            "id",
            "status",
            "created_at",
            "updated_at",
        )

    def validate(self, attrs):
        validate_company_unchanged(self.instance, attrs)

        company = attrs.get(
            "company",
            getattr(self.instance, "company", None)
        )
        fiscal_year = attrs.get(
            "fiscal_year",
            getattr(self.instance, "fiscal_year", None)
        )
        start = attrs.get(
            "start_date",
            getattr(self.instance, "start_date", None)
        )
        end = attrs.get(
            "end_date",
            getattr(self.instance, "end_date", None)
        )

        if self.instance and self.instance.status == "CLOSED":
            raise serializers.ValidationError(
                "A closed accounting period cannot be edited."
            )

        if self.instance:
            has_journals = JournalEntry.objects.filter(
                period=self.instance
            ).exists()

            if has_journals:
                protected_fields = {
                    "fiscal_year",
                    "start_date",
                    "end_date",
                }

                if any(field in attrs for field in protected_fields):
                    raise serializers.ValidationError(
                        "The fiscal year and dates of a period already "
                        "used by journal entries cannot be changed."
                    )

        if company and fiscal_year:
            if fiscal_year.company_id != company.id:
                raise serializers.ValidationError({
                    "fiscal_year": (
                        "Fiscal year must belong to the selected company."
                    )
                })

        if start and end and end < start:
            raise serializers.ValidationError(
                "Period end date cannot precede its start date."
            )

        if fiscal_year and start and end:
            if (
                start < fiscal_year.start_date
                or end > fiscal_year.end_date
            ):
                raise serializers.ValidationError(
                    "Accounting period must fall within its fiscal year."
                )

        if company and start and end:
            overlapping = AccountingPeriod.objects.filter(
                company=company,
                start_date__lte=end,
                end_date__gte=start,
            )

            if self.instance:
                overlapping = overlapping.exclude(
                    pk=self.instance.pk
                )

            if overlapping.exists():
                raise serializers.ValidationError({
                    "start_date": (
                        "This accounting period overlaps another period "
                        "belonging to the same company."
                    )
                })

        return attrs


class AccountSerializer(serializers.ModelSerializer):
    company_name = serializers.CharField(
        source="company.name",
        read_only=True
    )
    parent_name = serializers.CharField(
        source="parent.name",
        read_only=True,
        allow_null=True
    )

    class Meta:
        model = Account
        fields = "__all__"
        read_only_fields = (
            "id",
            "created_at",
            "updated_at",
        )

    def validate(self, attrs):
        validate_company_unchanged(self.instance, attrs)

        company = attrs.get(
            "company",
            getattr(self.instance, "company", None)
        )
        parent = attrs.get(
            "parent",
            getattr(self.instance, "parent", None)
        )

        if parent:
            if company and parent.company_id != company.id:
                raise serializers.ValidationError({
                    "parent": (
                        "Parent account must belong to the same company."
                    )
                })

            if self.instance and parent.id == self.instance.id:
                raise serializers.ValidationError({
                    "parent": "An account cannot be its own parent."
                })

            # Prevent circular account hierarchies.
            current = parent

            while current:
                if self.instance and current.id == self.instance.id:
                    raise serializers.ValidationError({
                        "parent": (
                            "This parent would create a circular "
                            "account hierarchy."
                        )
                    })

                current = current.parent

        if self.instance and self.instance.journal_lines.exists():
            protected_fields = {
                "code",
                "account_type",
                "parent",
            }

            changed = [
                field
                for field in protected_fields
                if field in attrs
                and getattr(self.instance, field) != attrs[field]
            ]

            if changed:
                raise serializers.ValidationError(
                    "Accounts already used in journals cannot have "
                    "their code, type or parent changed."
                )

        return attrs


class JournalLineSerializer(serializers.ModelSerializer):
    account_code = serializers.CharField(
        source="account.code",
        read_only=True
    )
    account_name = serializers.CharField(
        source="account.name",
        read_only=True
    )

    class Meta:
        model = JournalLine
        fields = "__all__"
        read_only_fields = (
            "id",
            "entry",
            "created_at",
            "updated_at",
        )

    def validate(self, attrs):
        debit = attrs.get(
            "debit",
            getattr(self.instance, "debit", 0)
        )
        credit = attrs.get(
            "credit",
            getattr(self.instance, "credit", 0)
        )

        if debit < 0 or credit < 0:
            raise serializers.ValidationError(
                "Debit and credit cannot be negative."
            )

        if (debit > 0) == (credit > 0):
            raise serializers.ValidationError(
                "Enter either a debit or a credit, but not both."
            )

        entry = self.context.get("entry")
        account = attrs.get(
            "account",
            getattr(self.instance, "account", None)
        )

        if entry and account:
            if account.company_id != entry.company_id:
                raise serializers.ValidationError({
                    "account": "Account belongs to another company."
                })

            if not account.is_active:
                raise serializers.ValidationError({
                    "account": "This account is inactive."
                })

        if self.instance and self.instance.entry.status != "DRAFT":
            raise serializers.ValidationError(
                "Lines belonging to a non-draft journal cannot be edited."
            )

        return attrs


class JournalEntrySerializer(serializers.ModelSerializer):
    company_name = serializers.CharField(
        source="company.name",
        read_only=True
    )
    period_name = serializers.CharField(
        source="period.name",
        read_only=True
    )
    created_by_name = serializers.CharField(
        source="created_by.email",
        read_only=True
    )

    lines = JournalLineSerializer(many=True, read_only=True)

    debit_total = serializers.SerializerMethodField()
    credit_total = serializers.SerializerMethodField()

    class Meta:
        model = JournalEntry
        fields = "__all__"
        read_only_fields = (
            "id",
            "status",
            "created_by",
            "posted_by",
            "posted_at",
            "created_at",
            "updated_at",
        )

    def get_debit_total(self, obj):
        return str(
            obj.lines.aggregate(total=Sum("debit"))["total"] or 0
        )

    def get_credit_total(self, obj):
        return str(
            obj.lines.aggregate(total=Sum("credit"))["total"] or 0
        )

    def validate(self, attrs):
        validate_company_unchanged(self.instance, attrs)

        company = attrs.get(
            "company",
            getattr(self.instance, "company", None)
        )
        period = attrs.get(
            "period",
            getattr(self.instance, "period", None)
        )
        entry_date = attrs.get(
            "entry_date",
            getattr(self.instance, "entry_date", None)
        )

        if self.instance and self.instance.status != "DRAFT":
            raise serializers.ValidationError(
                "Only draft journal entries can be edited."
            )

        if company and period:
            if period.company_id != company.id:
                raise serializers.ValidationError(
                    "Accounting period belongs to another company."
                )

            if period.status != "OPEN":
                raise serializers.ValidationError(
                    "Accounting period is closed."
                )

        if period and entry_date:
            if not (
                period.start_date <= entry_date <= period.end_date
            ):
                raise serializers.ValidationError(
                    "Journal date must fall within the accounting period."
                )

        return attrs


# =========================================================
# ACCOUNTS RECEIVABLE SERIALIZERS
# =========================================================

from finance.models import (
    Customer,
    Invoice,
    InvoiceLine,
    CustomerPayment,
    PaymentAllocation,
)


class CustomerSerializer(serializers.ModelSerializer):
    company_name = serializers.CharField(
        source="company.name",
        read_only=True,
    )

    class Meta:
        model = Customer
        fields = "__all__"
        read_only_fields = (
            "id",
            "created_at",
            "updated_at",
        )

    def validate(self, attrs):
        validate_company_unchanged(self.instance, attrs)
        return attrs


class InvoiceLineSerializer(serializers.ModelSerializer):
    income_account_code = serializers.CharField(
        source="income_account.code",
        read_only=True,
    )
    tax_account_code = serializers.CharField(
        source="tax_account.code",
        read_only=True,
        allow_null=True,
    )

    class Meta:
        model = InvoiceLine
        fields = "__all__"
        read_only_fields = (
            "id",
            "invoice",
            "line_subtotal",
            "discount_amount",
            "taxable_amount",
            "tax_amount",
            "line_total",
            "created_at",
            "updated_at",
        )

    def validate(self, attrs):
        invoice = self.context.get("invoice") or getattr(
            self.instance, "invoice", None
        )

        if invoice and invoice.status != Invoice.Status.DRAFT:
            raise serializers.ValidationError(
                "Invoice lines can only be changed on draft invoices."
            )

        quantity = attrs.get(
            "quantity",
            getattr(self.instance, "quantity", 0),
        )
        unit_price = attrs.get(
            "unit_price",
            getattr(self.instance, "unit_price", 0),
        )
        discount_rate = attrs.get(
            "discount_rate",
            getattr(self.instance, "discount_rate", 0),
        )
        tax_rate = attrs.get(
            "tax_rate",
            getattr(self.instance, "tax_rate", 0),
        )

        if quantity <= 0:
            raise serializers.ValidationError({
                "quantity": "Quantity must be greater than zero."
            })

        if unit_price < 0:
            raise serializers.ValidationError({
                "unit_price": "Unit price cannot be negative."
            })

        if not 0 <= discount_rate <= 100:
            raise serializers.ValidationError({
                "discount_rate": "Discount must be between 0 and 100."
            })

        if not 0 <= tax_rate <= 100:
            raise serializers.ValidationError({
                "tax_rate": "Tax rate must be between 0 and 100."
            })

        return attrs


class InvoiceSerializer(serializers.ModelSerializer):
    company_name = serializers.CharField(
        source="company.name",
        read_only=True,
    )
    customer_name = serializers.CharField(
        source="customer.name",
        read_only=True,
    )
    receivable_account_code = serializers.CharField(
        source="receivable_account.code",
        read_only=True,
    )
    lines = InvoiceLineSerializer(many=True, read_only=True)

    subtotal = serializers.DecimalField(
        max_digits=16,
        decimal_places=2,
        read_only=True,
    )
    total_discount = serializers.DecimalField(
        max_digits=16,
        decimal_places=2,
        read_only=True,
    )
    total_tax = serializers.DecimalField(
        max_digits=16,
        decimal_places=2,
        read_only=True,
    )
    total_amount = serializers.DecimalField(
        max_digits=16,
        decimal_places=2,
        read_only=True,
    )
    amount_paid = serializers.DecimalField(
        max_digits=16,
        decimal_places=2,
        read_only=True,
    )
    balance_due = serializers.DecimalField(
        max_digits=16,
        decimal_places=2,
        read_only=True,
    )
    is_overdue = serializers.BooleanField(read_only=True)

    class Meta:
        model = Invoice
        fields = "__all__"
        read_only_fields = (
            "id",
            "status",
            "issued_by",
            "issued_at",
            "journal_entry",
            "created_at",
            "updated_at",
        )

    def validate(self, attrs):
        validate_company_unchanged(self.instance, attrs)

        if self.instance and self.instance.status != Invoice.Status.DRAFT:
            raise serializers.ValidationError(
                "Only draft invoices can be edited."
            )

        company = attrs.get(
            "company",
            getattr(self.instance, "company", None),
        )
        customer = attrs.get(
            "customer",
            getattr(self.instance, "customer", None),
        )
        account = attrs.get(
            "receivable_account",
            getattr(self.instance, "receivable_account", None),
        )

        if company and customer and customer.company_id != company.id:
            raise serializers.ValidationError({
                "customer": "Customer must belong to the selected company."
            })

        if company and account:
            if account.company_id != company.id:
                raise serializers.ValidationError({
                    "receivable_account": (
                        "Receivable account must belong to the selected company."
                    )
                })

            if account.account_type != Account.AccountType.ASSET:
                raise serializers.ValidationError({
                    "receivable_account": (
                        "Receivable account must be an ASSET account."
                    )
                })

        invoice_date = attrs.get(
            "invoice_date",
            getattr(self.instance, "invoice_date", None),
        )
        due_date = attrs.get(
            "due_date",
            getattr(self.instance, "due_date", None),
        )

        if invoice_date and due_date and due_date < invoice_date:
            raise serializers.ValidationError({
                "due_date": "Due date cannot be before invoice date."
            })

        return attrs


class PaymentAllocationSerializer(serializers.ModelSerializer):
    invoice_number = serializers.CharField(
        source="invoice.invoice_number",
        read_only=True,
    )

    class Meta:
        model = PaymentAllocation
        fields = "__all__"
        read_only_fields = (
            "id",
            "payment",
            "created_at",
            "updated_at",
        )

    def validate(self, attrs):
        payment = self.context.get("payment") or getattr(
            self.instance, "payment", None
        )
        invoice = attrs.get(
            "invoice",
            getattr(self.instance, "invoice", None),
        )
        amount = attrs.get(
            "amount",
            getattr(self.instance, "amount", None),
        )

        if payment and payment.status != CustomerPayment.Status.DRAFT:
            raise serializers.ValidationError(
                "Allocations can only be changed on draft payments."
            )

        if payment and invoice:
            if invoice.company_id != payment.company_id:
                raise serializers.ValidationError({
                    "invoice": "Invoice belongs to another company."
                })

            if invoice.customer_id != payment.customer_id:
                raise serializers.ValidationError({
                    "invoice": "Invoice belongs to another customer."
                })

            if invoice.currency_code != payment.currency_code:
                raise serializers.ValidationError({
                    "invoice": "Payment and invoice currencies must match."
                })

            if invoice.status not in (
                Invoice.Status.ISSUED,
                Invoice.Status.PARTIALLY_PAID,
            ):
                raise serializers.ValidationError({
                    "invoice": "This invoice is not open for payment."
                })

        if amount is not None and amount <= 0:
            raise serializers.ValidationError({
                "amount": "Allocation amount must be greater than zero."
            })

        return attrs


class CustomerPaymentSerializer(serializers.ModelSerializer):
    company_name = serializers.CharField(
        source="company.name",
        read_only=True,
    )
    customer_name = serializers.CharField(
        source="customer.name",
        read_only=True,
    )
    deposit_account_code = serializers.CharField(
        source="deposit_account.code",
        read_only=True,
    )
    allocations = PaymentAllocationSerializer(
        source="payment_allocations",
        many=True,
        read_only=True,
    )

    class Meta:
        model = CustomerPayment
        fields = "__all__"
        read_only_fields = (
            "id",
            "status",
            "posted_by",
            "posted_at",
            "journal_entry",
            "created_at",
            "updated_at",
        )

    def validate(self, attrs):
        validate_company_unchanged(self.instance, attrs)

        if self.instance and self.instance.status != CustomerPayment.Status.DRAFT:
            raise serializers.ValidationError(
                "Only draft customer payments can be edited."
            )

        company = attrs.get(
            "company",
            getattr(self.instance, "company", None),
        )
        customer = attrs.get(
            "customer",
            getattr(self.instance, "customer", None),
        )
        account = attrs.get(
            "deposit_account",
            getattr(self.instance, "deposit_account", None),
        )

        if company and customer and customer.company_id != company.id:
            raise serializers.ValidationError({
                "customer": "Customer must belong to the selected company."
            })

        if company and account:
            if account.company_id != company.id:
                raise serializers.ValidationError({
                    "deposit_account": (
                        "Deposit account must belong to the selected company."
                    )
                })

            if account.account_type != Account.AccountType.ASSET:
                raise serializers.ValidationError({
                    "deposit_account": "Deposit account must be an ASSET account."
                })

        amount = attrs.get(
            "amount",
            getattr(self.instance, "amount", None),
        )

        if amount is not None and amount <= 0:
            raise serializers.ValidationError({
                "amount": "Payment amount must be greater than zero."
            })

        return attrs


class SupplierSerializer(serializers.ModelSerializer):
    class Meta:
        model = Supplier
        fields = [
            "id",
            "company",
            "supplier_code",
            "name",
            "contact_person",
            "email",
            "phone",
            "tax_number",
            "registration_number",
            "billing_address",
            "country",
            "payment_terms_days",
            "notes",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "company",
            "created_at",
            "updated_at",
        ]

    def validate_supplier_code(self, value):
        return value.strip().upper()

    def validate_name(self, value):
        if not value.strip():
            raise serializers.ValidationError("Supplier name is required.")
        return value.strip()

    def validate_payment_terms_days(self, value):
        if value < 0:
            raise serializers.ValidationError(
                "Payment terms cannot be negative."
            )
        return value


class SupplierBillLineSerializer(serializers.ModelSerializer):
    class Meta:
        model = SupplierBillLine
        fields = [
            "id",
            "bill",
            "description",
            "quantity",
            "unit_price",
            "discount_rate",
            "tax_rate",
            "expense_account",
            "tax_account",
            "line_subtotal",
            "discount_amount",
            "taxable_amount",
            "tax_amount",
            "line_total",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "bill",
            "line_subtotal",
            "discount_amount",
            "taxable_amount",
            "tax_amount",
            "line_total",
            "created_at",
            "updated_at",
        ]

    def validate(self, attrs):
        bill = self.context.get("bill")

        if not bill:
            raise serializers.ValidationError(
                "Supplier bill context is required."
            )

        if bill.status != SupplierBill.Status.DRAFT:
            raise serializers.ValidationError(
                "Only draft supplier bills can be edited."
            )

        expense = attrs.get(
            "expense_account",
            getattr(self.instance, "expense_account", None),
        )

        tax = attrs.get(
            "tax_account",
            getattr(self.instance, "tax_account", None),
        )

        tax_rate = attrs.get(
            "tax_rate",
            getattr(self.instance, "tax_rate", 0),
        )

        if not expense:
            raise serializers.ValidationError(
                {"expense_account": "An expense account is required."}
            )

        if (
            expense.company_id != bill.company_id
            or expense.account_type != "EXPENSE"
            or not expense.is_active
        ):
            raise serializers.ValidationError(
                {"expense_account": "Select an active expense account belonging to this company."}
            )

        if tax:
            if (
                tax.company_id != bill.company_id
                or tax.account_type != "ASSET"
                or not tax.is_active
            ):
                raise serializers.ValidationError(
                    {"tax_account": "Select an active recoverable input-tax asset account belonging to this company."}
                )

        if tax_rate > 0 and not tax:
            raise serializers.ValidationError(
                {"tax_account": "A recoverable input-tax account is required when tax is applied."}
            )

        return attrs


class SupplierBillSerializer(serializers.ModelSerializer):
    lines = SupplierBillLineSerializer(many=True, read_only=True)

    subtotal = serializers.DecimalField(
        max_digits=16, decimal_places=2, read_only=True
    )
    total_discount = serializers.DecimalField(
        max_digits=16, decimal_places=2, read_only=True
    )
    total_tax = serializers.DecimalField(
        max_digits=16, decimal_places=2, read_only=True
    )
    total_amount = serializers.DecimalField(
        max_digits=16, decimal_places=2, read_only=True
    )
    amount_paid = serializers.DecimalField(
        max_digits=16, decimal_places=2, read_only=True
    )
    balance_due = serializers.DecimalField(
        max_digits=16, decimal_places=2, read_only=True
    )
    is_overdue = serializers.BooleanField(read_only=True)

    class Meta:
        model = SupplierBill
        fields = [
            "id",
            "company",
            "supplier",
            "bill_number",
            "supplier_invoice_number",
            "bill_date",
            "due_date",
            "currency_code",
            "payable_account",
            "status",
            "reference",
            "notes",
            "terms",
            "created_by",
            "posted_by",
            "posted_at",
            "journal_entry",
            "subtotal",
            "total_discount",
            "total_tax",
            "total_amount",
            "amount_paid",
            "balance_due",
            "is_overdue",
            "lines",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "company",
            "status",
            "created_by",
            "posted_by",
            "posted_at",
            "journal_entry",
            "subtotal",
            "total_discount",
            "total_tax",
            "total_amount",
            "amount_paid",
            "balance_due",
            "is_overdue",
            "lines",
            "created_at",
            "updated_at",
        ]

    def validate(self, attrs):
        company = self.context.get("company")

        supplier = attrs.get(
            "supplier",
            getattr(self.instance, "supplier", None),
        )
        payable = attrs.get(
            "payable_account",
            getattr(self.instance, "payable_account", None),
        )

        if supplier and company and supplier.company_id != company.id:
            raise serializers.ValidationError(
                {"supplier": "Supplier belongs to another company."}
            )

        if payable:
            if (
                company
                and payable.company_id != company.id
            ) or payable.account_type != "LIABILITY" or not payable.is_active:
                raise serializers.ValidationError(
                    {"payable_account": "Select an active liability account belonging to this company."}
                )

        bill_date = attrs.get(
            "bill_date",
            getattr(self.instance, "bill_date", None),
        )
        due_date = attrs.get(
            "due_date",
            getattr(self.instance, "due_date", None),
        )

        if bill_date and due_date and due_date < bill_date:
            raise serializers.ValidationError(
                {"due_date": "Due date cannot be earlier than bill date."}
            )

        if self.instance and self.instance.status != SupplierBill.Status.DRAFT:
            raise serializers.ValidationError(
                "Only draft supplier bills can be edited."
            )

        currency = attrs.get("currency_code", "KES")
        if currency.upper() != "KES":
            raise serializers.ValidationError(
                {"currency_code": "Supplier bill posting currently supports KES only."}
            )

        return attrs

    def validate_currency_code(self, value):
        return value.upper()


class SupplierPaymentAllocationSerializer(serializers.ModelSerializer):
    class Meta:
        model = SupplierPaymentAllocation
        fields = [
            "id",
            "payment",
            "bill",
            "amount",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "payment",
            "created_at",
            "updated_at",
        ]

    def validate(self, attrs):
        payment = self.context.get("payment")
        bill = attrs.get("bill")
        amount = attrs.get("amount")

        if not payment:
            raise serializers.ValidationError(
                "Supplier payment context is required."
            )

        if payment.status != SupplierPayment.Status.DRAFT:
            raise serializers.ValidationError(
                "Only draft supplier payments can be allocated."
            )

        if not bill:
            raise serializers.ValidationError(
                {"bill": "Select a supplier bill."}
            )

        if bill.company_id != payment.company_id:
            raise serializers.ValidationError(
                {"bill": "Bill belongs to another company."}
            )

        if bill.supplier_id != payment.supplier_id:
            raise serializers.ValidationError(
                {"bill": "Bill belongs to another supplier."}
            )

        if bill.currency_code != payment.currency_code:
            raise serializers.ValidationError(
                {"bill": "Payment and bill currencies must match."}
            )

        if bill.status not in [
            SupplierBill.Status.POSTED,
            SupplierBill.Status.PARTIALLY_PAID,
        ]:
            raise serializers.ValidationError(
                {"bill": "Only posted or partially paid bills can receive payments."}
            )

        if amount is None or amount <= 0:
            raise serializers.ValidationError(
                {"amount": "Allocation must be greater than zero."}
            )

        if self.instance is None and amount > bill.balance_due:
            raise serializers.ValidationError(
                {"amount": f"Allocation exceeds the outstanding balance of {bill.balance_due}."}
            )

        return attrs


class SupplierPaymentSerializer(serializers.ModelSerializer):
    allocations = SupplierPaymentAllocationSerializer(
        many=True,
        read_only=True,
    )

    class Meta:
        model = SupplierPayment
        fields = [
            "id",
            "company",
            "supplier",
            "receipt_number",
            "payment_date",
            "amount",
            "currency_code",
            "method",
            "deposit_account",
            "reference",
            "notes",
            "status",
            "created_by",
            "posted_by",
            "posted_at",
            "journal_entry",
            "allocations",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "company",
            "status",
            "created_by",
            "posted_by",
            "posted_at",
            "journal_entry",
            "allocations",
            "created_at",
            "updated_at",
        ]

    def validate(self, attrs):
        company = self.context.get("company")

        supplier = attrs.get(
            "supplier",
            getattr(self.instance, "supplier", None),
        )
        deposit = attrs.get(
            "deposit_account",
            getattr(self.instance, "deposit_account", None),
        )

        if supplier and company and supplier.company_id != company.id:
            raise serializers.ValidationError(
                {"supplier": "Supplier belongs to another company."}
            )

        if supplier and not supplier.is_active:
            raise serializers.ValidationError(
                {"supplier": "This supplier is inactive."}
            )

        if deposit:
            if (
                company
                and deposit.company_id != company.id
            ) or deposit.account_type != "ASSET" or not deposit.is_active:
                raise serializers.ValidationError(
                    {"deposit_account": "Select an active asset account belonging to this company."}
                )

        if self.instance and self.instance.status != SupplierPayment.Status.DRAFT:
            raise serializers.ValidationError(
                "Only draft supplier payments can be edited."
            )

        if attrs.get("amount", getattr(self.instance, "amount", 0)) <= 0:
            raise serializers.ValidationError(
                {"amount": "Payment amount must be greater than zero."}
            )

        currency = attrs.get("currency_code", "KES")
        if currency.upper() != "KES":
            raise serializers.ValidationError(
                {"currency_code": "Supplier payment posting currently supports KES only."}
            )

        return attrs

    def validate_currency_code(self, value):
        return value.upper()

