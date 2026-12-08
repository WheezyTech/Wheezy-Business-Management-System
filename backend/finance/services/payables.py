
from collections import defaultdict
from decimal import Decimal
from uuid import uuid4

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from finance.models import (
    SupplierBill,
    SupplierPayment,
    SupplierPaymentAllocation,
    JournalEntry,
    JournalLine,
    Account,
)
from finance.services.journals import post_journal_entry
from finance.services.receivables import get_open_accounting_period


ZERO = Decimal("0.00")


def generate_payables_journal_number(prefix):
    now = timezone.now()
    return (
        f"{prefix}-{now.strftime('%Y%m%d-%H%M%S-%f')}-"
        f"{uuid4().hex[:6].upper()}"
    )


def create_and_post_payables_journal(
    *,
    company,
    entry_date,
    description,
    reference,
    user,
    lines,
    prefix,
):
    if len(lines) < 2:
        raise ValidationError("A journal requires at least two lines.")

    total_debit = sum(
        (item["debit"] for item in lines),
        ZERO,
    )
    total_credit = sum(
        (item["credit"] for item in lines),
        ZERO,
    )

    if total_debit != total_credit:
        raise ValidationError(
            f"Journal is not balanced. Debit: {total_debit}; "
            f"Credit: {total_credit}."
        )

    for item in lines:
        account = item["account"]

        if account.company_id != company.id:
            raise ValidationError(
                f"Account {account.code} belongs to another company."
            )

        if not account.is_active:
            raise ValidationError(
                f"Account {account.code} is inactive."
            )

    period = get_open_accounting_period(company, entry_date)

    entry = JournalEntry.objects.create(
        company=company,
        period=period,
        entry_number=generate_payables_journal_number(prefix),
        entry_date=entry_date,
        reference=reference,
        description=description,
        status="DRAFT",
        created_by=user,
    )

    JournalLine.objects.bulk_create([
        JournalLine(
            entry=entry,
            account=item["account"],
            description=item["description"],
            debit=item["debit"],
            credit=item["credit"],
        )
        for item in lines
    ])

    return post_journal_entry(
        entry.id,
        user,
        allow_system_accounts=True,
    )


@transaction.atomic
def post_supplier_bill(bill_id, user):
    bill = (
        SupplierBill.objects
        .select_for_update()
        .select_related(
            "company",
            "supplier",
            "payable_account",
        )
        .get(pk=bill_id)
    )

    if bill.status != SupplierBill.Status.DRAFT:
        raise ValidationError("Only draft supplier bills can be posted.")

    if not bill.supplier.is_active:
        raise ValidationError("This supplier is inactive.")

    if bill.currency_code != "KES":
        raise ValidationError(
            "Only KES supplier bills are supported by this posting service."
        )

    if bill.supplier.company_id != bill.company_id:
        raise ValidationError("Supplier belongs to another company.")

    payable = bill.payable_account

    if (
        payable.company_id != bill.company_id
        or payable.account_type != "LIABILITY"
        or not payable.is_active
    ):
        raise ValidationError(
            "The payable account must be an active LIABILITY account "
            "belonging to this company."
        )

    bill_lines = list(
        bill.lines.select_related(
            "expense_account",
            "tax_account",
        ).all()
    )

    if not bill_lines:
        raise ValidationError("Supplier bill must contain at least one line.")

    journal_lines = []
    total_amount = ZERO

    for item in bill_lines:
        expense = item.expense_account

        if (
            expense.company_id != bill.company_id
            or expense.account_type != "EXPENSE"
            or not expense.is_active
        ):
            raise ValidationError(
                f"Invalid expense account for bill line: {item.description}."
            )

        if item.tax_rate > ZERO:
            tax = item.tax_account

            if not tax:
                raise ValidationError(
                    f"Missing recoverable input-tax account: {item.description}."
                )

            if (
                tax.company_id != bill.company_id
                or tax.account_type != "ASSET"
                or not tax.is_active
            ):
                raise ValidationError(
                    f"Invalid input-tax account: {item.description}."
                )

        journal_lines.append({
            "account": expense,
            "description": item.description,
            "debit": item.taxable_amount,
            "credit": ZERO,
        })

        if item.tax_amount > ZERO:
            journal_lines.append({
                "account": item.tax_account,
                "description": f"Recoverable input tax - {item.description}",
                "debit": item.tax_amount,
                "credit": ZERO,
            })

        total_amount += item.line_total

    if total_amount <= ZERO:
        raise ValidationError("Supplier bill total must be greater than zero.")

    journal_lines.append({
        "account": payable,
        "description": f"Supplier payable - {bill.supplier.name}",
        "debit": ZERO,
        "credit": total_amount,
    })

    journal = create_and_post_payables_journal(
        company=bill.company,
        entry_date=bill.bill_date,
        description=f"Supplier bill {bill.bill_number}",
        reference=bill.supplier_invoice_number or bill.bill_number,
        user=user,
        lines=journal_lines,
        prefix="BILL",
    )

    bill.status = SupplierBill.Status.POSTED
    bill.posted_by = user
    bill.posted_at = timezone.now()
    bill.journal_entry = journal

    bill.save(update_fields=[
        "status",
        "posted_by",
        "posted_at",
        "journal_entry",
        "updated_at",
    ])

    return bill


@transaction.atomic
def post_supplier_payment(payment_id, user):
    payment = (
        SupplierPayment.objects
        .select_for_update()
        .select_related(
            "company",
            "supplier",
            "deposit_account",
        )
        .get(pk=payment_id)
    )

    if payment.status != SupplierPayment.Status.DRAFT:
        raise ValidationError("Only draft supplier payments can be posted.")

    if not payment.supplier.is_active:
        raise ValidationError("This supplier is inactive.")

    if payment.currency_code != "KES":
        raise ValidationError(
            "Only KES supplier payments are supported by this service."
        )

    if payment.amount <= ZERO:
        raise ValidationError("Payment amount must be greater than zero.")

    deposit = payment.deposit_account

    if (
        deposit.company_id != payment.company_id
        or deposit.account_type != "ASSET"
        or not deposit.is_active
    ):
        raise ValidationError(
            "Deposit account must be an active ASSET account "
            "belonging to this company."
        )

    allocations = list(
        SupplierPaymentAllocation.objects
        .filter(payment=payment)
        .select_related("bill", "bill__payable_account")
        .order_by("bill_id")
    )

    if not allocations:
        raise ValidationError(
            "Allocate this payment to at least one supplier bill."
        )

    allocated_total = sum(
        (allocation.amount for allocation in allocations),
        ZERO,
    )

    if allocated_total != payment.amount:
        raise ValidationError(
            f"Payment amount ({payment.amount}) must equal "
            f"the total allocated amount ({allocated_total})."
        )

    bill_ids = sorted({
        allocation.bill_id for allocation in allocations
    })

    locked_bills = {
        bill.id: bill
        for bill in SupplierBill.objects
        .select_for_update()
        .select_related("supplier", "payable_account")
        .filter(id__in=bill_ids)
        .order_by("id")
    }

    debit_by_account = defaultdict(lambda: ZERO)
    allocated_by_bill = defaultdict(lambda: ZERO)

    for allocation in allocations:
        bill = locked_bills.get(allocation.bill_id)

        if not bill:
            raise ValidationError("A supplier bill could not be found.")

        if bill.company_id != payment.company_id:
            raise ValidationError("Bill belongs to another company.")

        if bill.supplier_id != payment.supplier_id:
            raise ValidationError("Bill belongs to another supplier.")

        if bill.currency_code != payment.currency_code:
            raise ValidationError("Payment and bill currencies must match.")

        if bill.status not in [
            SupplierBill.Status.POSTED,
            SupplierBill.Status.PARTIALLY_PAID,
        ]:
            raise ValidationError(
                f"Bill {bill.bill_number} is not available for payment."
            )

        if allocation.amount <= ZERO:
            raise ValidationError("Allocation amount must be positive.")

        payable = bill.payable_account

        if (
            payable.company_id != payment.company_id
            or payable.account_type != "LIABILITY"
            or not payable.is_active
        ):
            raise ValidationError(
                f"Invalid payable account on bill {bill.bill_number}."
            )

        allocated_by_bill[bill.id] += allocation.amount
        debit_by_account[payable.id] += allocation.amount

    for bill_id, allocated_amount in allocated_by_bill.items():
        bill = locked_bills[bill_id]

        current_balance = bill.balance_due

        if allocated_amount > current_balance:
            raise ValidationError(
                f"Payment exceeds the outstanding balance of "
                f"bill {bill.bill_number}. Balance: {current_balance}."
            )

    journal_lines = []

    for allocation in allocations:
        bill = locked_bills[allocation.bill_id]

        journal_lines.append({
            "account": bill.payable_account,
            "description": (
                f"Payment against supplier bill {bill.bill_number}"
            ),
            "debit": allocation.amount,
            "credit": ZERO,
        })

    journal_lines.append({
        "account": deposit,
        "description": f"Supplier payment - {payment.supplier.name}",
        "debit": ZERO,
        "credit": payment.amount,
    })

    journal = create_and_post_payables_journal(
        company=payment.company,
        entry_date=payment.payment_date,
        description=f"Supplier payment {payment.receipt_number}",
        reference=payment.reference or payment.receipt_number,
        user=user,
        lines=journal_lines,
        prefix="SPAY",
    )

    payment.status = SupplierPayment.Status.POSTED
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

    for bill_id in allocated_by_bill:
        bill = locked_bills[bill_id]
        new_balance = bill.balance_due

        if new_balance <= ZERO:
            bill.status = SupplierBill.Status.PAID
        else:
            bill.status = SupplierBill.Status.PARTIALLY_PAID

        bill.save(update_fields=["status", "updated_at"])

    return payment
