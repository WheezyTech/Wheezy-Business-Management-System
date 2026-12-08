
from collections import defaultdict
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db.models import Sum

from finance.models import (
    Account,
    FiscalYear,
    JournalEntry,
    JournalLine,
)


ZERO = Decimal("0.00")


def _posted_lines(company, start_date=None, end_date=None):
    queryset = JournalLine.objects.filter(
        entry__company=company,
        entry__status="POSTED",
    ).select_related("account", "entry")

    if start_date:
        queryset = queryset.filter(entry__entry_date__gte=start_date)

    if end_date:
        queryset = queryset.filter(entry__entry_date__lte=end_date)

    return queryset.order_by(
        "entry__entry_date",
        "entry__entry_number",
        "id",
    )


def _account_totals(company, end_date, start_date=None):
    queryset = _posted_lines(
        company,
        start_date=start_date,
        end_date=end_date,
    )

    totals = defaultdict(lambda: {
        "debit": ZERO,
        "credit": ZERO,
    })

    for line in queryset:
        totals[line.account_id]["debit"] += line.debit
        totals[line.account_id]["credit"] += line.credit

    return totals


def trial_balance(company, as_of_date):
    accounts = Account.objects.filter(
        company=company,
        is_active=True,
    ).order_by("code")

    totals = _account_totals(company, as_of_date)

    rows = []
    total_debits = ZERO
    total_credits = ZERO

    for account in accounts:
        amounts = totals[account.pk]
        debit = amounts["debit"]
        credit = amounts["credit"]

        if account.account_type in ("ASSET", "EXPENSE"):
            balance = debit - credit
        else:
            balance = credit - debit

        if balance >= ZERO:
            debit_balance = balance
            credit_balance = ZERO
        else:
            debit_balance = ZERO
            credit_balance = abs(balance)

        total_debits += debit_balance
        total_credits += credit_balance

        rows.append({
            "account_id": str(account.pk),
            "account_code": account.code,
            "account_name": account.name,
            "account_type": account.account_type,
            "total_debits": debit,
            "total_credits": credit,
            "debit_balance": debit_balance,
            "credit_balance": credit_balance,
        })

    return {
        "as_of_date": as_of_date,
        "rows": rows,
        "total_debits": total_debits,
        "total_credits": total_credits,
        "is_balanced": total_debits == total_credits,
    }


def general_ledger(
    company,
    account_id,
    start_date,
    end_date,
):
    account = Account.objects.filter(
        pk=account_id,
        company=company,
    ).first()

    if not account:
        raise ValidationError("Account not found for this company.")

    opening = _posted_lines(
        company,
        end_date=None,
    ).filter(
        account=account,
        entry__entry_date__lt=start_date,
    ).aggregate(
        debit=Sum("debit"),
        credit=Sum("credit"),
    )

    opening_debit = opening["debit"] or ZERO
    opening_credit = opening["credit"] or ZERO

    if account.account_type in ("ASSET", "EXPENSE"):
        opening_balance = opening_debit - opening_credit
    else:
        opening_balance = opening_credit - opening_debit

    running_balance = opening_balance
    rows = []

    lines = _posted_lines(
        company,
        start_date=start_date,
        end_date=end_date,
    ).filter(account=account)

    for line in lines:
        if account.account_type in ("ASSET", "EXPENSE"):
            running_balance += line.debit - line.credit
        else:
            running_balance += line.credit - line.debit

        rows.append({
            "journal_line_id": str(line.pk),
            "date": line.entry.entry_date,
            "entry_number": line.entry.entry_number,
            "reference": line.entry.reference,
            "description": line.description or line.entry.description,
            "debit": line.debit,
            "credit": line.credit,
            "running_balance": running_balance,
        })

    return {
        "account": {
            "id": str(account.pk),
            "code": account.code,
            "name": account.name,
            "type": account.account_type,
        },
        "start_date": start_date,
        "end_date": end_date,
        "opening_balance": opening_balance,
        "rows": rows,
        "closing_balance": running_balance,
    }


def profit_and_loss(company, start_date, end_date):
    accounts = Account.objects.filter(
        company=company,
        is_active=True,
        account_type__in=["INCOME", "EXPENSE"],
    ).order_by("code")

    totals = _account_totals(company, end_date, start_date)

    income_rows = []
    expense_rows = []
    total_income = ZERO
    total_expenses = ZERO

    for account in accounts:
        amounts = totals[account.pk]

        if account.account_type == "INCOME":
            balance = amounts["credit"] - amounts["debit"]
            total_income += balance
            income_rows.append({
                "account_id": str(account.pk),
                "code": account.code,
                "name": account.name,
                "amount": balance,
            })
        else:
            balance = amounts["debit"] - amounts["credit"]
            total_expenses += balance
            expense_rows.append({
                "account_id": str(account.pk),
                "code": account.code,
                "name": account.name,
                "amount": balance,
            })

    return {
        "start_date": start_date,
        "end_date": end_date,
        "income": income_rows,
        "expenses": expense_rows,
        "total_income": total_income,
        "total_expenses": total_expenses,
        "net_profit": total_income - total_expenses,
    }


def balance_sheet(company, as_of_date):
    accounts = Account.objects.filter(
        company=company,
        is_active=True,
        account_type__in=["ASSET", "LIABILITY", "EQUITY"],
    ).order_by("code")

    totals = _account_totals(company, as_of_date)

    sections = {
        "ASSET": [],
        "LIABILITY": [],
        "EQUITY": [],
    }

    section_totals = {
        "ASSET": ZERO,
        "LIABILITY": ZERO,
        "EQUITY": ZERO,
    }

    for account in accounts:
        amounts = totals[account.pk]

        if account.account_type == "ASSET":
            balance = amounts["debit"] - amounts["credit"]
        else:
            balance = amounts["credit"] - amounts["debit"]

        sections[account.account_type].append({
            "account_id": str(account.pk),
            "code": account.code,
            "name": account.name,
            "balance": balance,
        })

        section_totals[account.account_type] += balance

    # Include the current fiscal year's profit or loss in equity.
    fiscal_year = FiscalYear.objects.filter(
        company=company,
        start_date__lte=as_of_date,
        end_date__gte=as_of_date,
    ).first()

    current_year_profit = ZERO

    if fiscal_year:
        pnl = profit_and_loss(
            company,
            fiscal_year.start_date,
            as_of_date,
        )
        current_year_profit = pnl["net_profit"]

    section_totals["EQUITY"] += current_year_profit

    total_assets = section_totals["ASSET"]
    total_liabilities = section_totals["LIABILITY"]
    total_equity = section_totals["EQUITY"]

    return {
        "as_of_date": as_of_date,
        "assets": sections["ASSET"],
        "liabilities": sections["LIABILITY"],
        "equity": sections["EQUITY"],
        "current_year_profit": current_year_profit,
        "total_assets": total_assets,
        "total_liabilities": total_liabilities,
        "total_equity": total_equity,
        "total_liabilities_and_equity": (
            total_liabilities + total_equity
        ),
        "difference": (
            total_assets - total_liabilities - total_equity
        ),
        "is_balanced": (
            total_assets == total_liabilities + total_equity
        ),
    }


def cash_bank_movement(company, account_ids, start_date, end_date):
    """
    Reports movements for selected cash/bank ledger accounts.

    This is a cash and bank movement report, not a fully classified
    indirect-method statement of cash flows.
    """
    accounts = Account.objects.filter(
        company=company,
        pk__in=account_ids,
        account_type="ASSET",
        is_active=True,
    )

    if accounts.count() != len(set(account_ids)):
        raise ValidationError(
            "One or more selected accounts are invalid, inactive, "
            "or do not belong to this company."
        )

    results = []

    for account in accounts:
        totals = _posted_lines(
            company,
            start_date=start_date,
            end_date=end_date,
        ).filter(
            account=account,
        ).aggregate(
            total_debits=Sum("debit"),
            total_credits=Sum("credit"),
        )

        debit = totals["total_debits"] or ZERO
        credit = totals["total_credits"] or ZERO

        results.append({
            "account_id": str(account.pk),
            "account_code": account.code,
            "account_name": account.name,
            "total_increases": debit,
            "total_decreases": credit,
            "net_movement": debit - credit,
        })

    return {
        "start_date": start_date,
        "end_date": end_date,
        "accounts": results,
        "total_net_movement": sum(
            (item["net_movement"] for item in results),
            ZERO,
        ),
    }
