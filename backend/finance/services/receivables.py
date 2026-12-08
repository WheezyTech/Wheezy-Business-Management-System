
from collections import defaultdict
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from core.models import AuditLog

from finance.models import (
    Account,
    AccountingPeriod,
    Customer,
    CustomerPayment,
    Invoice,
    JournalEntry,
    JournalLine,
    PaymentAllocation,
)

from finance.services.journals import post_journal_entry


ZERO = Decimal("0.00")
SUPPORTED_CURRENCY = "KES"


def get_open_accounting_period(company, entry_date):
    """
    Find and lock the single open accounting period containing entry_date.
    """
    periods = list(
        AccountingPeriod.objects
        .select_for_update()
        .select_related("fiscal_year")
        .filter(
            company=company,
            start_date__lte=entry_date,
            end_date__gte=entry_date,
        )
    )

    if len(periods) == 0:
        raise ValidationError(
            "No accounting period covers this transaction date."
        )

    if len(periods) > 1:
        raise ValidationError(
            "Multiple accounting periods cover this date. "
            "Correct the overlapping periods before posting."
        )

    period = periods[0]

    if period.status != AccountingPeriod.Status.OPEN:
        raise ValidationError(
            "The accounting period is closed."
        )

    if period.fiscal_year.status != period.fiscal_year.Status.OPEN:
        raise ValidationError(
            "The fiscal year is closed."
        )

    return period


def generate_journal_number(prefix):
    return (
        f"{prefix}-{timezone.now():%Y%m%d}-"
        f"{timezone.now().strftime('%H%M%S')}-"
        f"{timezone.now().microsecond:06d}"
    )


def create_and_post_system_journal(
    *,
    company,
    period,
    entry_date,
    description,
    reference,
    user,
    lines,
    prefix,
):
    """
    Create and post a system-generated journal entry.

    lines is a list of dictionaries containing:
    account, description, debit, credit.
    """
    if len(lines) < 2:
        raise ValidationError(
            "A journal entry must contain at least two lines."
        )

    total_debit = sum(
        (line["debit"] for line in lines),
        ZERO,
    )
    total_credit = sum(
        (line["credit"] for line in lines),
        ZERO,
    )

    if total_debit <= ZERO or total_debit != total_credit:
        raise ValidationError(
            "The generated journal entry is not balanced."
        )

    entry = JournalEntry.objects.create(
        company=company,
        period=period,
        entry_number=generate_journal_number(prefix),
        entry_date=entry_date,
        reference=reference,
        description=description,
        status=JournalEntry.Status.DRAFT,
        created_by=user,
    )

    for line in lines:
        account = line["account"]

        if account.company_id != company.id:
            raise ValidationError(
                "All journal accounts must belong to the transaction company."
            )

        if not account.is_active:
            raise ValidationError(
                f"Account {account.code} is inactive."
            )

        JournalLine.objects.create(
            entry=entry,
            account=account,
            description=line["description"],
            debit=line["debit"],
            credit=line["credit"],
        )

    return post_journal_entry(
        entry_id=entry.id,
        user=user,
        allow_system_accounts=True,
    )


def write_receivables_audit(
    *,
    company,
    user,
    description,
    object_type,
    object_id,
    metadata=None,
):
    AuditLog.objects.create(
        company=company,
        actor=user,
        action="OTHER",
        module="FINANCE",
        description=description,
        object_type=object_type,
        object_id=str(object_id),
        metadata=metadata or {},
    )


@transaction.atomic
def issue_invoice(invoice_id, user):
    """
    Issue a draft invoice and post its accounting journal.

    Debit:
        Accounts Receivable

    Credit:
        Income accounts
        Tax liability accounts
    """
    invoice = (
        Invoice.objects
        .select_for_update()
        .select_related(
            "company",
            "customer",
            "receivable_account",
        )
        .get(pk=invoice_id)
    )

    if invoice.status != Invoice.Status.DRAFT:
        raise ValidationError(
            "Only draft invoices can be issued."
        )

    if invoice.customer.company_id != invoice.company_id:
        raise ValidationError(
            "Customer does not belong to the invoice company."
        )

    if invoice.currency_code != SUPPORTED_CURRENCY:
        raise ValidationError(
            f"Only {SUPPORTED_CURRENCY} invoices are supported currently."
        )

    receivable_account = invoice.receivable_account

    if receivable_account.company_id != invoice.company_id:
        raise ValidationError(
            "The receivable account belongs to another company."
        )

    if (
        receivable_account.account_type != Account.AccountType.ASSET
        or not receivable_account.is_active
    ):
        raise ValidationError(
            "Select an active ASSET account for Accounts Receivable."
        )

    period = get_open_accounting_period(
        invoice.company,
        invoice.invoice_date,
    )

    invoice_lines = list(
        invoice.lines.select_related(
            "income_account",
            "tax_account",
        ).all()
    )

    if not invoice_lines:
        raise ValidationError(
            "An invoice must contain at least one line."
        )

    income_totals = defaultdict(lambda: ZERO)
    tax_totals = defaultdict(lambda: ZERO)

    invoice_total = ZERO

    for line in invoice_lines:
        line.calculate_amounts()

        if line.quantity <= ZERO or line.unit_price < ZERO:
            raise ValidationError(
                "Invoice quantities and prices must be valid."
            )

        if line.discount_rate < ZERO or line.discount_rate > Decimal("100"):
            raise ValidationError(
                "Invoice discount rate must be between 0 and 100."
            )

        if line.tax_rate < ZERO or line.tax_rate > Decimal("100"):
            raise ValidationError(
                "Invoice tax rate must be between 0 and 100."
            )

        income_account = line.income_account

        if (
            income_account.company_id != invoice.company_id
            or income_account.account_type != Account.AccountType.INCOME
            or not income_account.is_active
        ):
            raise ValidationError(
                f"Invalid income account on invoice line: {line.description}."
            )

        income_totals[income_account] += line.taxable_amount

        if line.tax_amount > ZERO:
            tax_account = line.tax_account

            if not tax_account:
                raise ValidationError(
                    f"Select a tax account for: {line.description}."
                )

            if (
                tax_account.company_id != invoice.company_id
                or tax_account.account_type != Account.AccountType.LIABILITY
                or not tax_account.is_active
            ):
                raise ValidationError(
                    f"Invalid tax liability account on: {line.description}."
                )

            tax_totals[tax_account] += line.tax_amount

        invoice_total += line.line_total

    if invoice_total <= ZERO:
        raise ValidationError(
            "The invoice total must be greater than zero."
        )

    journal_lines = [
        {
            "account": receivable_account,
            "description": f"Receivable - {invoice.invoice_number}",
            "debit": invoice_total,
            "credit": ZERO,
        }
    ]

    for account, amount in income_totals.items():
        if amount > ZERO:
            journal_lines.append({
                "account": account,
                "description": f"Income - {invoice.invoice_number}",
                "debit": ZERO,
                "credit": amount,
            })

    for account, amount in tax_totals.items():
        if amount > ZERO:
            journal_lines.append({
                "account": account,
                "description": f"Tax payable - {invoice.invoice_number}",
                "debit": ZERO,
                "credit": amount,
            })

    journal = create_and_post_system_journal(
        company=invoice.company,
        period=period,
        entry_date=invoice.invoice_date,
        description=(
            f"Customer invoice {invoice.invoice_number} "
            f"for {invoice.customer.name}"
        ),
        reference=invoice.invoice_number,
        user=user,
        lines=journal_lines,
        prefix="INV",
    )

    invoice.status = Invoice.Status.ISSUED
    invoice.issued_by = user
    invoice.issued_at = timezone.now()
    invoice.journal_entry = journal

    invoice.save(update_fields=[
        "status",
        "issued_by",
        "issued_at",
        "journal_entry",
        "updated_at",
    ])

    write_receivables_audit(
        company=invoice.company,
        user=user,
        description=f"Issued invoice {invoice.invoice_number}",
        object_type="Invoice",
        object_id=invoice.id,
        metadata={
            "invoice_number": invoice.invoice_number,
            "customer_id": str(invoice.customer_id),
            "total_amount": str(invoice_total),
            "currency": invoice.currency_code,
            "journal_entry_id": str(journal.id),
        },
    )

    return invoice


@transaction.atomic
def post_customer_payment(payment_id, user):
    """
    Post a customer payment and allocate it to outstanding invoices.

    Debit:
        Cash / Bank / M-Pesa asset account

    Credit:
        Accounts Receivable accounts for the allocated invoices
    """
    payment = (
        CustomerPayment.objects
        .select_for_update()
        .select_related(
            "company",
            "customer",
            "deposit_account",
        )
        .get(pk=payment_id)
    )

    if payment.status != CustomerPayment.Status.DRAFT:
        raise ValidationError(
            "Only draft customer payments can be posted."
        )

    if payment.amount <= ZERO:
        raise ValidationError(
            "Payment amount must be greater than zero."
        )

    if payment.currency_code != SUPPORTED_CURRENCY:
        raise ValidationError(
            f"Only {SUPPORTED_CURRENCY} payments are supported currently."
        )

    if payment.customer.company_id != payment.company_id:
        raise ValidationError(
            "Customer does not belong to the payment company."
        )

    deposit_account = payment.deposit_account

    if (
        deposit_account.company_id != payment.company_id
        or deposit_account.account_type != Account.AccountType.ASSET
        or not deposit_account.is_active
    ):
        raise ValidationError(
            "Select an active ASSET account belonging to this company."
        )

    period = get_open_accounting_period(
        payment.company,
        payment.payment_date,
    )

    allocations = list(
        PaymentAllocation.objects
        .filter(payment=payment)
        .select_related(
            "invoice",
            "invoice__customer",
            "invoice__receivable_account",
        )
        .order_by("invoice_id")
    )

    if not allocations:
        raise ValidationError(
            "Allocate the payment to at least one invoice."
        )

    allocated_total = sum(
        (allocation.amount for allocation in allocations),
        ZERO,
    )

    if allocated_total != payment.amount:
        raise ValidationError(
            "The total allocation must equal the payment amount. "
            "Unallocated customer credits are not yet supported."
        )

    invoice_ids = sorted({
        allocation.invoice_id for allocation in allocations
    })

    locked_invoices = {
        invoice.id: invoice
        for invoice in (
            Invoice.objects
            .select_for_update()
            .select_related(
                "company",
                "customer",
                "receivable_account",
            )
            .filter(id__in=invoice_ids)
            .order_by("id")
        )
    }

    if len(locked_invoices) != len(invoice_ids):
        raise ValidationError(
            "One or more allocated invoices could not be found."
        )

    allocation_totals = defaultdict(lambda: ZERO)
    receivable_totals = defaultdict(lambda: ZERO)

    for allocation in allocations:
        invoice = locked_invoices[allocation.invoice_id]

        if invoice.company_id != payment.company_id:
            raise ValidationError(
                "Invoice belongs to another company."
            )

        if invoice.customer_id != payment.customer_id:
            raise ValidationError(
                "Payment and invoice must belong to the same customer."
            )

        if invoice.currency_code != payment.currency_code:
            raise ValidationError(
                "Payment and invoice currencies must match."
            )

        if invoice.status not in [
            Invoice.Status.ISSUED,
            Invoice.Status.PARTIALLY_PAID,
        ]:
            raise ValidationError(
                f"Invoice {invoice.invoice_number} is not open for payment."
            )

        if not invoice.journal_entry_id:
            raise ValidationError(
                f"Invoice {invoice.invoice_number} has no posted journal."
            )

        if invoice.journal_entry.status != JournalEntry.Status.POSTED:
            raise ValidationError(
                f"Invoice {invoice.invoice_number} is not properly posted."
            )

        if allocation.amount <= ZERO:
            raise ValidationError(
                "Allocation amounts must be greater than zero."
            )

        allocation_totals[invoice.id] += allocation.amount
        receivable_totals[invoice.receivable_account] += allocation.amount

    # Validate each invoice balance before creating the payment journal.
    for invoice_id, new_allocation in allocation_totals.items():
        invoice = locked_invoices[invoice_id]
        current_balance = invoice.balance_due

        if new_allocation > current_balance:
            raise ValidationError(
                f"Payment allocation exceeds the outstanding balance "
                f"of invoice {invoice.invoice_number}. "
                f"Outstanding: {current_balance}."
            )

    journal_lines = [
        {
            "account": deposit_account,
            "description": f"Customer receipt - {payment.receipt_number}",
            "debit": payment.amount,
            "credit": ZERO,
        }
    ]

    for account, amount in receivable_totals.items():
        if (
            account.company_id != payment.company_id
            or account.account_type != Account.AccountType.ASSET
            or not account.is_active
        ):
            raise ValidationError(
                "An invoice has an invalid receivable account."
            )

        journal_lines.append({
            "account": account,
            "description": f"Receivable settlement - {payment.receipt_number}",
            "debit": ZERO,
            "credit": amount,
        })

    journal = create_and_post_system_journal(
        company=payment.company,
        period=period,
        entry_date=payment.payment_date,
        description=(
            f"Customer payment {payment.receipt_number} "
            f"from {payment.customer.name}"
        ),
        reference=payment.reference or payment.receipt_number,
        user=user,
        lines=journal_lines,
        prefix="RCPT",
    )

    payment.status = CustomerPayment.Status.POSTED
    payment.posted_by = user
    payment.posted_at = timezone.now()
    payment.journal_entry = journal

    payment.save(update_fields=[
        "status",
        "posted_by",
        "posted_at",
        "journal_entry",
        "updated_at",
    ])

    # Refresh invoice payment statuses after the payment is posted.
    for invoice_id in allocation_totals:
        invoice = locked_invoices[invoice_id]
        invoice.refresh_from_db()

        if invoice.balance_due <= ZERO:
            invoice.status = Invoice.Status.PAID
        else:
            invoice.status = Invoice.Status.PARTIALLY_PAID

        invoice.save(update_fields=["status", "updated_at"])

    write_receivables_audit(
        company=payment.company,
        user=user,
        description=f"Posted customer payment {payment.receipt_number}",
        object_type="CustomerPayment",
        object_id=payment.id,
        metadata={
            "receipt_number": payment.receipt_number,
            "customer_id": str(payment.customer_id),
            "amount": str(payment.amount),
            "currency": payment.currency_code,
            "method": payment.method,
            "journal_entry_id": str(journal.id),
            "allocations": [
                {
                    "invoice_id": str(allocation.invoice_id),
                    "amount": str(allocation.amount),
                }
                for allocation in allocations
            ],
        },
    )

    return payment
