import uuid

from django.db import transaction
from django.utils import timezone
from django.core.exceptions import ValidationError as DjangoValidationError
from django.shortcuts import get_object_or_404
from datetime import date
from decimal import Decimal

from django.db.models import Sum

from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.exceptions import PermissionDenied, ValidationError

from finance.services.journals import reverse_journal_entry
from finance.services.periods import (
    close_accounting_period,
    close_fiscal_year,
)

from accounts.permissions.rbac import (
    HasModulePermission,
    get_permission_company_scope,
    user_can_access_company,
)

from finance.models import (
    FiscalYear,
    AccountingPeriod,
    Account,
    JournalEntry,
    JournalLine,
)

from finance.serializers import (
    FiscalYearSerializer,
    AccountingPeriodSerializer,
    AccountSerializer,
    JournalEntrySerializer,
    JournalLineSerializer,
)

from finance.services.journals import post_journal_entry

from finance.models import (
    Customer,
    Invoice,
    InvoiceLine,
    CustomerPayment,
    PaymentAllocation,
)

from finance.serializers import (
    CustomerSerializer,
    InvoiceSerializer,
    InvoiceLineSerializer,
    CustomerPaymentSerializer,
    PaymentAllocationSerializer,
)

from finance.services.receivables import (
    issue_invoice,
    post_customer_payment,
)

from finance.models import (
    Supplier,
    SupplierBill,
    SupplierBillLine,
    SupplierPayment,
    SupplierPaymentAllocation,
)

from finance.serializers import (
    SupplierSerializer,
    SupplierBillSerializer,
    SupplierBillLineSerializer,
    SupplierPaymentSerializer,
    SupplierPaymentAllocationSerializer,
)

from finance.services.payables import (
    post_supplier_bill,
    post_supplier_payment,
)

class FinancePermissionMixin:
    """
    Applies module permissions and company-level data isolation.
    """

    permission_map = {}

    def get_permission_code(self):
        return self.permission_map.get(
            self.request.method,
            self.permission_map.get("default"),
        )

    def get_permissions(self):
        self.required_permission = self.get_permission_code()
        return [IsAuthenticated(), HasModulePermission()]

    def scoped_queryset(self, queryset, permission_code, company_field="company_id"):
        has_global_scope, company_ids = get_permission_company_scope(
            self.request.user,
            permission_code,
        )

        if has_global_scope:
            return queryset

        return queryset.filter(**{f"{company_field}__in": company_ids})

    def check_company_access(self, company_id, permission_code):
        if not user_can_access_company(
            self.request.user,
            permission_code,
            company_id,
        ):
            raise PermissionDenied(
                "You do not have permission to access this company's finance records."
            )


# ---------------------------------------------------------
# FISCAL YEARS
# ---------------------------------------------------------

class FiscalYearListCreateView(FinancePermissionMixin, generics.ListCreateAPIView):
    serializer_class = FiscalYearSerializer

    permission_map = {
        "GET": "accounting_period_view",
        "POST": "accounting_period_manage",
    }

    def get_queryset(self):
        permission_code = self.get_permission_code()
        queryset = FiscalYear.objects.select_related("company")

        queryset = self.scoped_queryset(queryset, permission_code)

        company_id = self.request.query_params.get("company")
        if company_id:
            queryset = queryset.filter(company_id=company_id)

        return queryset

    def perform_create(self, serializer):
        company_id = serializer.validated_data["company"].id
        self.check_company_access(company_id, "accounting_period_manage")
        serializer.save()


class FiscalYearDetailView(FinancePermissionMixin, generics.RetrieveUpdateAPIView):
    serializer_class = FiscalYearSerializer
    lookup_field = "pk"

    permission_map = {
        "GET": "accounting_period_view",
        "PUT": "accounting_period_manage",
        "PATCH": "accounting_period_manage",
    }

    def get_queryset(self):
        return self.scoped_queryset(
            FiscalYear.objects.select_related("company"),
            self.get_permission_code(),
        )

    def perform_update(self, serializer):
        company_id = serializer.instance.company_id
        self.check_company_access(company_id, "accounting_period_manage")
        serializer.save()


# ---------------------------------------------------------
# ACCOUNTING PERIODS
# ---------------------------------------------------------

class AccountingPeriodListCreateView(
    FinancePermissionMixin,
    generics.ListCreateAPIView,
):
    serializer_class = AccountingPeriodSerializer

    permission_map = {
        "GET": "accounting_period_view",
        "POST": "accounting_period_manage",
    }

    def get_queryset(self):
        queryset = AccountingPeriod.objects.select_related(
            "company",
            "fiscal_year",
        )

        queryset = self.scoped_queryset(
            queryset,
            self.get_permission_code(),
        )

        company_id = self.request.query_params.get("company")
        fiscal_year_id = self.request.query_params.get("fiscal_year")

        if company_id:
            queryset = queryset.filter(company_id=company_id)

        if fiscal_year_id:
            queryset = queryset.filter(fiscal_year_id=fiscal_year_id)

        return queryset

    def perform_create(self, serializer):
        company_id = serializer.validated_data["company"].id
        self.check_company_access(company_id, "accounting_period_manage")
        serializer.save()


class AccountingPeriodDetailView(
    FinancePermissionMixin,
    generics.RetrieveUpdateAPIView,
):
    serializer_class = AccountingPeriodSerializer

    permission_map = {
        "GET": "accounting_period_view",
        "PUT": "accounting_period_manage",
        "PATCH": "accounting_period_manage",
    }

    def get_queryset(self):
        return self.scoped_queryset(
            AccountingPeriod.objects.select_related("company", "fiscal_year"),
            self.get_permission_code(),
        )

    def perform_update(self, serializer):
        self.check_company_access(
            serializer.instance.company_id,
            "accounting_period_manage",
        )
        serializer.save()


# ---------------------------------------------------------
# CHART OF ACCOUNTS
# ---------------------------------------------------------

class AccountListCreateView(FinancePermissionMixin, generics.ListCreateAPIView):
    serializer_class = AccountSerializer

    permission_map = {
        "GET": "account_view",
        "POST": "account_manage",
    }

    def get_queryset(self):
        queryset = Account.objects.select_related("company", "parent")

        queryset = self.scoped_queryset(
            queryset,
            self.get_permission_code(),
        )

        company_id = self.request.query_params.get("company")
        account_type = self.request.query_params.get("type")
        search = self.request.query_params.get("search")

        if company_id:
            queryset = queryset.filter(company_id=company_id)

        if account_type:
            queryset = queryset.filter(account_type=account_type.upper())

        if search:
            queryset = queryset.filter(
                name__icontains=search
            ) | queryset.filter(
                code__icontains=search
            )

        return queryset

    def perform_create(self, serializer):
        company_id = serializer.validated_data["company"].id
        self.check_company_access(company_id, "account_manage")
        serializer.save()


class AccountDetailView(FinancePermissionMixin, generics.RetrieveUpdateAPIView):
    serializer_class = AccountSerializer

    permission_map = {
        "GET": "account_view",
        "PUT": "account_manage",
        "PATCH": "account_manage",
    }

    def get_queryset(self):
        return self.scoped_queryset(
            Account.objects.select_related("company", "parent"),
            self.get_permission_code(),
        )

    def perform_update(self, serializer):
        self.check_company_access(
            serializer.instance.company_id,
            "account_manage",
        )
        serializer.save()


# ---------------------------------------------------------
# JOURNAL ENTRIES
# ---------------------------------------------------------

class JournalEntryListCreateView(
    FinancePermissionMixin,
    generics.ListCreateAPIView,
):
    serializer_class = JournalEntrySerializer

    permission_map = {
        "GET": "journal_view",
        "POST": "journal_manage",
    }

    def get_queryset(self):
        queryset = JournalEntry.objects.select_related(
            "company",
            "period",
            "created_by",
            "posted_by",
        ).prefetch_related("lines__account")

        queryset = self.scoped_queryset(
            queryset,
            self.get_permission_code(),
        )

        company_id = self.request.query_params.get("company")
        period_id = self.request.query_params.get("period")
        entry_status = self.request.query_params.get("status")

        if company_id:
            queryset = queryset.filter(company_id=company_id)

        if period_id:
            queryset = queryset.filter(period_id=period_id)

        if entry_status:
            queryset = queryset.filter(status=entry_status.upper())

        return queryset

    @transaction.atomic
    def perform_create(self, serializer):
        company = serializer.validated_data["company"]
        period = serializer.validated_data["period"]
        entry_date = serializer.validated_data["entry_date"]

        self.check_company_access(company.id, "journal_manage")

        period = (
            AccountingPeriod.objects
            .select_for_update()
            .select_related("company", "fiscal_year")
            .get(pk=period.id)
        )

        if period.company_id != company.id:
            raise ValidationError(
                {"period": "The accounting period must belong to this company."}
            )

        if period.status != AccountingPeriod.Status.OPEN:
            raise ValidationError(
                {"period": "You cannot create a journal in a closed period."}
            )

        if period.fiscal_year.status != FiscalYear.Status.OPEN:
            raise ValidationError({
                "period": "You cannot create a journal in a closed fiscal year."
            })

        if not period.start_date <= entry_date <= period.end_date:
            raise ValidationError(
                {"entry_date": "The journal date must fall within the accounting period."}
            )

        entry_number = (
            f"JRN-{timezone.now():%Y%m%d}-"
            f"{uuid.uuid4().hex[:8].upper()}"
        )

        serializer.save(
            created_by=self.request.user,
            entry_number=entry_number,
            status=JournalEntry.Status.DRAFT,
            period=period,
        )


class JournalEntryDetailView(
    FinancePermissionMixin,
    generics.RetrieveAPIView,
):
    serializer_class = JournalEntrySerializer

    permission_map = {
        "GET": "journal_view",
    }

    def get_queryset(self):
        return self.scoped_queryset(
            JournalEntry.objects.select_related(
                "company",
                "period",
                "created_by",
                "posted_by",
            ).prefetch_related("lines__account"),
            self.get_permission_code(),
        )


# ---------------------------------------------------------
# JOURNAL LINES
# ---------------------------------------------------------

class JournalLineListCreateView(
    FinancePermissionMixin,
    generics.ListCreateAPIView,
):
    serializer_class = JournalLineSerializer

    permission_map = {
        "GET": "journal_view",
        "POST": "journal_manage",
    }

    def get_entry(self, require_draft=False):
        queryset = JournalEntry.objects.select_related(
            "company",
            "period",
        )
        queryset = self.scoped_queryset(
            queryset,
            self.get_permission_code(),
        )
        entry = get_object_or_404(
            queryset,
            pk=self.kwargs["entry_id"],
        )

        if require_draft and entry.status != JournalEntry.Status.DRAFT:
            raise ValidationError(
                "Journal lines can only be changed while the journal is a draft."
            )

        if (
            require_draft
            and entry.period.status != AccountingPeriod.Status.OPEN
        ):
            raise ValidationError(
                "Journal lines cannot be changed in a closed accounting period."
            )

        return entry

    def get_queryset(self):
        entry = self.get_entry()

        return JournalLine.objects.filter(
            entry=entry
        ).select_related("account", "entry")

    def perform_create(self, serializer):
        entry = self.get_entry(require_draft=True)

        account = serializer.validated_data["account"]

        if account.company_id != entry.company_id:
            raise ValidationError(
                {"account": "The account must belong to the journal's company."}
            )

        if not account.is_active or not account.allow_manual_entries:
            raise ValidationError(
                {
                    "account": (
                        "This account cannot be used for manual entries."
                    )
                }
            )

        serializer.save(entry=entry)


class JournalLineDetailView(
    FinancePermissionMixin,
    generics.RetrieveUpdateDestroyAPIView,
):
    serializer_class = JournalLineSerializer

    permission_map = {
        "GET": "journal_view",
        "PUT": "journal_manage",
        "PATCH": "journal_manage",
        "DELETE": "journal_manage",
    }

    def get_queryset(self):
        queryset = JournalLine.objects.select_related(
            "entry",
            "account",
        )

        permission_code = self.get_permission_code()

        has_global_scope, company_ids = get_permission_company_scope(
            self.request.user,
            permission_code,
        )

        if not has_global_scope:
            queryset = queryset.filter(
                entry__company_id__in=company_ids
            )

        return queryset.filter(entry_id=self.kwargs["entry_id"])

    def perform_update(self, serializer):
        line = serializer.instance

        if line.entry.status != JournalEntry.Status.DRAFT:
            raise ValidationError("Only draft journal lines can be edited.")

        if line.entry.period.status != AccountingPeriod.Status.OPEN:
            raise ValidationError(
                "Journal lines cannot be changed in a closed accounting period."
            )

        account = serializer.validated_data.get("account", line.account)

        if account.company_id != line.entry.company_id:
            raise ValidationError(
                {"account": "The account must belong to the journal's company."}
            )

        if not account.is_active or not account.allow_manual_entries:
            raise ValidationError(
                {"account": "This account cannot be used for manual entries."}
            )

        serializer.save()

    def perform_destroy(self, instance):
        if instance.entry.status != JournalEntry.Status.DRAFT:
            raise ValidationError("Only draft journal lines can be deleted.")

        if instance.entry.period.status != AccountingPeriod.Status.OPEN:
            raise ValidationError(
                "Journal lines cannot be changed in a closed accounting period."
            )

        instance.delete()


# ---------------------------------------------------------
# POST JOURNAL
# ---------------------------------------------------------

class PostJournalEntryView(FinancePermissionMixin, APIView):
    permission_map = {
        "POST": "journal_post",
    }

    def post(self, request, pk):
        queryset = JournalEntry.objects.select_related(
            "company",
            "period",
        )
        queryset = self.scoped_queryset(
            queryset,
            "journal_post",
        )
        entry = get_object_or_404(
            queryset,
            pk=pk,
        )

        try:
            posted_entry = post_journal_entry(
                entry_id=entry.id,
                user=request.user,
            )
        except DjangoValidationError as exc:
            raise ValidationError(
                getattr(exc, "message_dict", None) or exc.messages
            )

        return Response(
            JournalEntrySerializer(posted_entry).data,
            status=status.HTTP_200_OK,
        )

class ReverseJournalEntryView(FinancePermissionMixin, APIView):
    permission_map = {
        "POST": "journal_reverse",
    }

    def post(self, request, pk):
        queryset = JournalEntry.objects.select_related("company")
        queryset = self.scoped_queryset(
            queryset,
            "journal_reverse",
        )
        entry = get_object_or_404(
            queryset,
            pk=pk,
        )

        period_id = request.data.get("period_id") or request.data.get("period")
        reversal_date = request.data.get("date") or request.data.get(
            "reversal_date"
        )

        if not period_id or not reversal_date:
            raise ValidationError({
                "period_id": "Select an open accounting period.",
                "date": "Provide the reversal date.",
            })

        try:
            parsed_date = date.fromisoformat(reversal_date)
        except (TypeError, ValueError):
            raise ValidationError({
                "date": "Use YYYY-MM-DD format."
            })

        try:
            reversal = reverse_journal_entry(
                original_entry_id=entry.id,
                user=request.user,
                period_id=period_id,
                reversal_date=parsed_date,
            )
        except DjangoValidationError as exc:
            raise ValidationError(
                getattr(exc, "message_dict", None) or exc.messages
            )

        return Response(
            JournalEntrySerializer(reversal).data,
            status=status.HTTP_201_CREATED,
        )

# ---------------------------------------------------------
# FINANCIAL REPORTS
# ---------------------------------------------------------

class FinancialReportBase(FinancePermissionMixin, APIView):
    permission_map = {
        "GET": "finance_report_view",
    }

    def get_company(self, request):
        company_id = request.query_params.get("company")

        if not company_id:
            raise ValidationError({
                "company": "Provide a company UUID."
            })

        self.check_company_access(
            company_id,
            "finance_report_view",
        )

        from organizations.models import Company

        return get_object_or_404(Company, pk=company_id)

    def get_date(self, value, field_name):
        if not value:
            return None

        try:
            return date.fromisoformat(value)
        except (TypeError, ValueError):
            raise ValidationError({
                field_name: "Use YYYY-MM-DD date format."
            })

    def get_lines(self, company, from_date=None, to_date=None):
        queryset = JournalLine.objects.filter(
            entry__company=company,
            entry__status__in=[
                JournalEntry.Status.POSTED,
                JournalEntry.Status.REVERSED,
            ],
        ).select_related(
            "account",
            "entry",
        )

        if from_date:
            queryset = queryset.filter(entry__entry_date__gte=from_date)

        if to_date:
            queryset = queryset.filter(entry__entry_date__lte=to_date)

        return queryset


class GeneralLedgerView(FinancialReportBase):
    def get(self, request):
        company = self.get_company(request)

        from_date = self.get_date(
            request.query_params.get("from_date"),
            "from_date",
        )
        to_date = self.get_date(
            request.query_params.get("to_date"),
            "to_date",
        )

        account_id = request.query_params.get("account")

        if from_date and to_date and from_date > to_date:
            raise ValidationError("from_date cannot be after to_date.")

        opening_balances = {}
        opening_accounts = {}
        if from_date:
            opening_lines = self.get_lines(company).filter(
                entry__entry_date__lt=from_date,
            )
            if account_id:
                opening_lines = opening_lines.filter(account_id=account_id)

            for line in opening_lines:
                key = str(line.account_id)
                opening_accounts[key] = line.account
                opening_balances[key] = (
                    opening_balances.get(key, Decimal("0.00"))
                    + line.debit
                    - line.credit
                )

        ledger = {}
        for key, account in opening_accounts.items():
            ledger[key] = {
                "account_id": key,
                "account_code": account.code,
                "account_name": account.name,
                "account_type": account.account_type,
                "opening_balance": opening_balances[key],
                "transactions": [],
                "total_debit": Decimal("0.00"),
                "total_credit": Decimal("0.00"),
            }

        lines = self.get_lines(company, from_date, to_date)

        if account_id:
            lines = lines.filter(account_id=account_id)

        lines = lines.order_by(
            "account__code",
            "entry__entry_date",
            "entry__created_at",
            "created_at",
        )

        for line in lines:
            account = line.account
            key = str(account.id)

            if key not in ledger:
                ledger[key] = {
                    "account_id": key,
                    "account_code": account.code,
                    "account_name": account.name,
                    "account_type": account.account_type,
                    "opening_balance": opening_balances.get(
                        key,
                        Decimal("0.00"),
                    ),
                    "transactions": [],
                    "total_debit": Decimal("0.00"),
                    "total_credit": Decimal("0.00"),
                }

            row = ledger[key]
            running_balance = (
                row.get("_running_balance", row["opening_balance"])
                + line.debit
                - line.credit
            )

            row["total_debit"] += line.debit
            row["total_credit"] += line.credit

            row["transactions"].append({
                "date": line.entry.entry_date,
                "journal_number": line.entry.entry_number,
                "reference": line.entry.reference,
                "description": line.description or line.entry.description,
                "debit": str(line.debit),
                "credit": str(line.credit),
                "running_balance": str(running_balance),
            })
            row["_running_balance"] = running_balance

        accounts = []
        for row in ledger.values():
            row.pop("_running_balance", None)
            opening_balance = row["opening_balance"]
            row["opening_balance"] = str(opening_balance)
            row["total_debit"] = str(row["total_debit"])
            row["total_credit"] = str(row["total_credit"])
            row["closing_balance"] = str(
                opening_balance
                + Decimal(row["total_debit"])
                - Decimal(row["total_credit"])
            )
            accounts.append(row)

        accounts.sort(key=lambda item: item["account_code"])

        return Response({
            "company": company.name,
            "from_date": from_date,
            "to_date": to_date,
            "accounts": accounts,
        })


class TrialBalanceView(FinancialReportBase):
    def get(self, request):
        company = self.get_company(request)

        to_date = self.get_date(
            request.query_params.get("to_date"),
            "to_date",
        )

        accounts = Account.objects.filter(
            company=company,
            is_active=True,
        ).order_by("code")

        lines = self.get_lines(
            company,
            to_date=to_date,
        )

        totals = {}

        for line in lines:
            account_id = str(line.account_id)

            if account_id not in totals:
                totals[account_id] = {
                    "debit": Decimal("0.00"),
                    "credit": Decimal("0.00"),
                }

            totals[account_id]["debit"] += line.debit
            totals[account_id]["credit"] += line.credit

        rows = []
        total_debit = Decimal("0.00")
        total_credit = Decimal("0.00")

        for account in accounts:
            values = totals.get(
                str(account.id),
                {
                    "debit": Decimal("0.00"),
                    "credit": Decimal("0.00"),
                },
            )

            net = values["debit"] - values["credit"]

            debit_balance = max(net, Decimal("0.00"))
            credit_balance = max(-net, Decimal("0.00"))

            total_debit += debit_balance
            total_credit += credit_balance

            rows.append({
                "account_id": str(account.id),
                "code": account.code,
                "name": account.name,
                "account_type": account.account_type,
                "debit_balance": str(debit_balance),
                "credit_balance": str(credit_balance),
            })

        return Response({
            "company": company.name,
            "as_at": to_date,
            "accounts": rows,
            "total_debit": str(total_debit),
            "total_credit": str(total_credit),
            "balanced": total_debit == total_credit,
        })


class ProfitAndLossView(FinancialReportBase):
    def get(self, request):
        company = self.get_company(request)

        from_date = self.get_date(
            request.query_params.get("from_date"),
            "from_date",
        )
        to_date = self.get_date(
            request.query_params.get("to_date"),
            "to_date",
        )

        if not from_date or not to_date:
            raise ValidationError({
                "dates": "Provide both from_date and to_date."
            })

        if from_date > to_date:
            raise ValidationError("from_date cannot be after to_date.")

        lines = self.get_lines(company, from_date, to_date)

        totals = {}

        for line in lines:
            account_id = str(line.account_id)

            if account_id not in totals:
                totals[account_id] = {
                    "account": line.account,
                    "debit": Decimal("0.00"),
                    "credit": Decimal("0.00"),
                }

            totals[account_id]["debit"] += line.debit
            totals[account_id]["credit"] += line.credit

        income = []
        expenses = []

        total_income = Decimal("0.00")
        total_expenses = Decimal("0.00")

        for item in totals.values():
            account = item["account"]

            if account.account_type == Account.AccountType.INCOME:
                amount = item["credit"] - item["debit"]
                total_income += amount

                income.append({
                    "code": account.code,
                    "name": account.name,
                    "amount": str(amount),
                })

            elif account.account_type == Account.AccountType.EXPENSE:
                amount = item["debit"] - item["credit"]
                total_expenses += amount

                expenses.append({
                    "code": account.code,
                    "name": account.name,
                    "amount": str(amount),
                })

        return Response({
            "company": company.name,
            "from_date": from_date,
            "to_date": to_date,
            "income": income,
            "expenses": expenses,
            "total_income": str(total_income),
            "total_expenses": str(total_expenses),
            "net_profit": str(total_income - total_expenses),
        })


class BalanceSheetView(FinancialReportBase):
    def get(self, request):
        company = self.get_company(request)

        to_date = self.get_date(
            request.query_params.get("to_date"),
            "to_date",
        )

        if not to_date:
            raise ValidationError({
                "to_date": "Provide the balance sheet date."
            })

        lines = self.get_lines(company, to_date=to_date)

        totals = {}

        for line in lines:
            account_id = str(line.account_id)

            if account_id not in totals:
                totals[account_id] = {
                    "account": line.account,
                    "debit": Decimal("0.00"),
                    "credit": Decimal("0.00"),
                }

            totals[account_id]["debit"] += line.debit
            totals[account_id]["credit"] += line.credit

        assets = []
        liabilities = []
        equity = []

        total_assets = Decimal("0.00")
        total_liabilities = Decimal("0.00")
        total_equity = Decimal("0.00")
        cumulative_earnings = Decimal("0.00")

        for item in totals.values():
            account = item["account"]
            debit = item["debit"]
            credit = item["credit"]

            if account.account_type == Account.AccountType.ASSET:
                balance = debit - credit
                total_assets += balance
                assets.append({
                    "code": account.code,
                    "name": account.name,
                    "balance": str(balance),
                })

            elif account.account_type == Account.AccountType.LIABILITY:
                balance = credit - debit
                total_liabilities += balance
                liabilities.append({
                    "code": account.code,
                    "name": account.name,
                    "balance": str(balance),
                })

            elif account.account_type == Account.AccountType.EQUITY:
                balance = credit - debit
                total_equity += balance
                equity.append({
                    "code": account.code,
                    "name": account.name,
                    "balance": str(balance),
                })

            elif account.account_type == Account.AccountType.INCOME:
                cumulative_earnings += credit - debit

            elif account.account_type == Account.AccountType.EXPENSE:
                cumulative_earnings -= debit - credit

        # This is a reporting calculation, not a posted closing journal.
        equity.append({
            "code": "RETAINED_EARNINGS",
            "name": "Accumulated profits / losses",
            "balance": str(cumulative_earnings),
        })
        total_equity += cumulative_earnings
        total_liabilities_and_equity = total_liabilities + total_equity

        return Response({
            "company": company.name,
            "as_at": to_date,
            "assets": assets,
            "liabilities": liabilities,
            "equity": equity,
            "cumulative_earnings": str(cumulative_earnings),
            "total_assets": str(total_assets),
            "total_liabilities": str(total_liabilities),
            "total_equity": str(total_equity),
            "total_liabilities_and_equity": str(
                total_liabilities_and_equity
            ),
            "balanced": total_assets == total_liabilities_and_equity,
        })


# ---------------------------------------------------------
# ACCOUNTING PERIOD CLOSING
# ---------------------------------------------------------

class CloseAccountingPeriodView(FinancePermissionMixin, APIView):
    permission_map = {
        "POST": "accounting_period_close",
    }

    def post(self, request, pk):
        queryset = AccountingPeriod.objects.select_related(
            "company",
            "fiscal_year",
        )
        queryset = self.scoped_queryset(
            queryset,
            "accounting_period_close",
        )
        period = get_object_or_404(queryset, pk=pk)

        try:
            closed_period = close_accounting_period(
                period_id=period.id,
                user=request.user,
            )
        except DjangoValidationError as exc:
            raise ValidationError(
                getattr(exc, "message_dict", None) or exc.messages
            )

        return Response(
            AccountingPeriodSerializer(closed_period).data,
            status=status.HTTP_200_OK,
        )


# ---------------------------------------------------------
# FISCAL YEAR CLOSING
# ---------------------------------------------------------

class CloseFiscalYearView(FinancePermissionMixin, APIView):
    permission_map = {
        "POST": "fiscal_year_close",
    }

    def post(self, request, pk):
        queryset = FiscalYear.objects.select_related("company")
        queryset = self.scoped_queryset(
            queryset,
            "fiscal_year_close",
        )
        fiscal_year = get_object_or_404(queryset, pk=pk)

        try:
            closed_year = close_fiscal_year(
                fiscal_year_id=fiscal_year.id,
                user=request.user,
            )
        except DjangoValidationError as exc:
            raise ValidationError(
                getattr(exc, "message_dict", None) or exc.messages
            )

        return Response(
            FiscalYearSerializer(closed_year).data,
            status=status.HTTP_200_OK,
        )


# =========================================================
# ACCOUNTS RECEIVABLE API
# =========================================================


class CustomerListCreateView(FinancePermissionMixin, generics.ListCreateAPIView):
    serializer_class = CustomerSerializer

    permission_map = {
        "GET": "customer_view",
        "POST": "customer_manage",
    }

    def get_queryset(self):
        queryset = Customer.objects.select_related("company")

        queryset = self.scoped_queryset(
            queryset,
            self.get_permission_code(),
        )

        company_id = self.request.query_params.get("company")
        search = self.request.query_params.get("search")
        active = self.request.query_params.get("active")

        if company_id:
            queryset = queryset.filter(company_id=company_id)

        if search:
            from django.db.models import Q
            queryset = queryset.filter(
                Q(name__icontains=search)
                | Q(customer_code__icontains=search)
                | Q(email__icontains=search)
                | Q(phone__icontains=search)
            )

        if active is not None:
            queryset = queryset.filter(
                is_active=active.lower() == "true"
            )

        return queryset.order_by("name")

    def perform_create(self, serializer):
        company = serializer.validated_data["company"]

        self.check_company_access(
            company.id,
            "customer_manage",
        )

        serializer.save()


class CustomerDetailView(FinancePermissionMixin, generics.RetrieveUpdateAPIView):
    serializer_class = CustomerSerializer

    permission_map = {
        "GET": "customer_view",
        "PUT": "customer_manage",
        "PATCH": "customer_manage",
    }

    def get_queryset(self):
        return self.scoped_queryset(
            Customer.objects.select_related("company"),
            self.get_permission_code(),
        )

    def perform_update(self, serializer):
        self.check_company_access(
            serializer.instance.company_id,
            "customer_manage",
        )
        serializer.save()


# ---------------------------------------------------------
# INVOICES
# ---------------------------------------------------------

class InvoiceListCreateView(FinancePermissionMixin, generics.ListCreateAPIView):
    serializer_class = InvoiceSerializer

    permission_map = {
        "GET": "invoice_view",
        "POST": "invoice_manage",
    }

    def get_queryset(self):
        queryset = Invoice.objects.select_related(
            "company",
            "customer",
            "receivable_account",
            "created_by",
            "issued_by",
            "journal_entry",
        ).prefetch_related(
            "lines",
            "payment_allocations__payment",
        )

        queryset = self.scoped_queryset(
            queryset,
            self.get_permission_code(),
        )

        company_id = self.request.query_params.get("company")
        customer_id = self.request.query_params.get("customer")
        invoice_status = self.request.query_params.get("status")
        search = self.request.query_params.get("search")

        if company_id:
            queryset = queryset.filter(company_id=company_id)

        if customer_id:
            queryset = queryset.filter(customer_id=customer_id)

        if invoice_status:
            queryset = queryset.filter(status=invoice_status.upper())

        if search:
            from django.db.models import Q
            queryset = queryset.filter(
                Q(invoice_number__icontains=search)
                | Q(customer__name__icontains=search)
                | Q(reference__icontains=search)
            )

        return queryset.order_by("-invoice_date", "-created_at")

    def perform_create(self, serializer):
        company = serializer.validated_data["company"]

        self.check_company_access(
            company.id,
            "invoice_manage",
        )

        serializer.save(created_by=self.request.user)


class InvoiceDetailView(FinancePermissionMixin, generics.RetrieveUpdateAPIView):
    serializer_class = InvoiceSerializer

    permission_map = {
        "GET": "invoice_view",
        "PUT": "invoice_manage",
        "PATCH": "invoice_manage",
    }

    def get_queryset(self):
        return self.scoped_queryset(
            Invoice.objects.select_related(
                "company",
                "customer",
                "receivable_account",
                "created_by",
                "issued_by",
                "journal_entry",
            ).prefetch_related(
                "lines",
                "payment_allocations__payment",
            ),
            self.get_permission_code(),
        )

    def perform_update(self, serializer):
        self.check_company_access(
            serializer.instance.company_id,
            "invoice_manage",
        )
        serializer.save()


class InvoiceLineListCreateView(FinancePermissionMixin, generics.ListCreateAPIView):
    serializer_class = InvoiceLineSerializer

    permission_map = {
        "GET": "invoice_view",
        "POST": "invoice_manage",
    }

    def get_invoice(self):
        queryset = Invoice.objects.select_related("company")

        queryset = self.scoped_queryset(
            queryset,
            self.get_permission_code(),
        )

        return get_object_or_404(
            queryset,
            pk=self.kwargs["invoice_id"],
        )

    def get_queryset(self):
        invoice = self.get_invoice()

        return InvoiceLine.objects.filter(
            invoice=invoice,
        ).select_related(
            "income_account",
            "tax_account",
            "invoice",
        )

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["invoice"] = self.get_invoice()
        return context

    def validate_line_accounts(self, invoice, validated_data):
        income_account = validated_data.get("income_account")
        tax_account = validated_data.get("tax_account")

        if income_account:
            if (
                income_account.company_id != invoice.company_id
                or income_account.account_type != Account.AccountType.INCOME
                or not income_account.is_active
            ):
                raise ValidationError({
                    "income_account": (
                        "Select an active INCOME account belonging to this company."
                    )
                })

        tax_rate = validated_data.get(
            "tax_rate",
            Decimal("0.00"),
        )

        if tax_rate > 0 and not tax_account:
            raise ValidationError({
                "tax_account": "Select a tax liability account when tax is applied."
            })

        if tax_account:
            if (
                tax_account.company_id != invoice.company_id
                or tax_account.account_type != Account.AccountType.LIABILITY
                or not tax_account.is_active
            ):
                raise ValidationError({
                    "tax_account": (
                        "Select an active LIABILITY account belonging to this company."
                    )
                })

    @transaction.atomic
    def perform_create(self, serializer):
        invoice = Invoice.objects.select_for_update().get(
            pk=self.kwargs["invoice_id"],
        )

        if invoice.status != Invoice.Status.DRAFT:
            raise ValidationError(
                "You can only add lines to a draft invoice."
            )

        self.check_company_access(
            invoice.company_id,
            "invoice_manage",
        )

        self.validate_line_accounts(
            invoice,
            serializer.validated_data,
        )

        serializer.save(invoice=invoice)


class InvoiceLineDetailView(FinancePermissionMixin, generics.RetrieveUpdateDestroyAPIView):
    serializer_class = InvoiceLineSerializer

    permission_map = {
        "GET": "invoice_view",
        "PUT": "invoice_manage",
        "PATCH": "invoice_manage",
        "DELETE": "invoice_manage",
    }

    def get_invoice(self):
        queryset = Invoice.objects.select_related("company")

        queryset = self.scoped_queryset(
            queryset,
            self.get_permission_code(),
        )

        return get_object_or_404(
            queryset,
            pk=self.kwargs["invoice_id"],
        )

    def get_queryset(self):
        invoice = self.get_invoice()

        return InvoiceLine.objects.filter(
            invoice=invoice,
        ).select_related(
            "invoice",
            "income_account",
            "tax_account",
        )

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["invoice"] = self.get_invoice()
        return context

    @transaction.atomic
    def perform_update(self, serializer):
        invoice = Invoice.objects.select_for_update().get(
            pk=self.kwargs["invoice_id"],
        )

        if invoice.status != Invoice.Status.DRAFT:
            raise ValidationError(
                "Only draft invoice lines can be edited."
            )

        self.check_company_access(
            invoice.company_id,
            "invoice_manage",
        )

        data = serializer.validated_data
        line = serializer.instance
        income_account = data.get(
            "income_account",
            line.income_account,
        )
        tax_account = data.get(
            "tax_account",
            line.tax_account,
        )
        tax_rate = data.get(
            "tax_rate",
            line.tax_rate,
        )

        if (
            income_account.company_id != invoice.company_id
            or income_account.account_type != Account.AccountType.INCOME
            or not income_account.is_active
        ):
            raise ValidationError({
                "income_account": (
                    "Select an active INCOME account belonging to this company."
                )
            })

        if tax_rate > 0 and not tax_account:
            raise ValidationError({
                "tax_account": (
                    "Select a tax liability account when tax is applied."
                )
            })

        if tax_account and (
            tax_account.company_id != invoice.company_id
            or tax_account.account_type != Account.AccountType.LIABILITY
            or not tax_account.is_active
        ):
            raise ValidationError({
                "tax_account": (
                    "Select an active LIABILITY account belonging to this company."
                )
            })

        serializer.save()

    @transaction.atomic
    def perform_destroy(self, instance):
        invoice = Invoice.objects.select_for_update().get(
            pk=self.kwargs["invoice_id"],
        )

        if invoice.status != Invoice.Status.DRAFT:
            raise ValidationError(
                "Only lines belonging to draft invoices can be deleted."
            )

        self.check_company_access(
            invoice.company_id,
            "invoice_manage",
        )

        instance.delete()


# ---------------------------------------------------------
# ISSUE INVOICE
# ---------------------------------------------------------

class IssueInvoiceView(FinancePermissionMixin, APIView):
    permission_map = {
        "POST": "invoice_issue",
    }

    def post(self, request, pk):
        queryset = Invoice.objects.select_related("company")

        queryset = self.scoped_queryset(
            queryset,
            "invoice_issue",
        )

        invoice = get_object_or_404(queryset, pk=pk)

        try:
            issued_invoice = issue_invoice(
                invoice_id=invoice.id,
                user=request.user,
            )
        except DjangoValidationError as exc:
            raise ValidationError(
                getattr(exc, "message_dict", None) or exc.messages
            )

        issued_invoice = Invoice.objects.select_related(
            "company",
            "customer",
            "receivable_account",
            "journal_entry",
        ).prefetch_related("lines").get(pk=issued_invoice.pk)

        return Response(
            InvoiceSerializer(issued_invoice).data,
            status=status.HTTP_200_OK,
        )


# ---------------------------------------------------------
# CUSTOMER PAYMENTS
# ---------------------------------------------------------

class CustomerPaymentListCreateView(
    FinancePermissionMixin,
    generics.ListCreateAPIView,
):
    serializer_class = CustomerPaymentSerializer

    permission_map = {
        "GET": "payment_view",
        "POST": "payment_manage",
    }

    def get_queryset(self):
        queryset = CustomerPayment.objects.select_related(
            "company",
            "customer",
            "deposit_account",
            "created_by",
            "posted_by",
            "journal_entry",
        ).prefetch_related(
            "payment_allocations__invoice",
        )

        queryset = self.scoped_queryset(
            queryset,
            self.get_permission_code(),
        )

        company_id = self.request.query_params.get("company")
        customer_id = self.request.query_params.get("customer")
        payment_status = self.request.query_params.get("status")

        if company_id:
            queryset = queryset.filter(company_id=company_id)

        if customer_id:
            queryset = queryset.filter(customer_id=customer_id)

        if payment_status:
            queryset = queryset.filter(status=payment_status.upper())

        return queryset.order_by("-payment_date", "-created_at")

    def perform_create(self, serializer):
        company = serializer.validated_data["company"]

        self.check_company_access(
            company.id,
            "payment_manage",
        )

        serializer.save(created_by=self.request.user)


class CustomerPaymentDetailView(
    FinancePermissionMixin,
    generics.RetrieveUpdateAPIView,
):
    serializer_class = CustomerPaymentSerializer

    permission_map = {
        "GET": "payment_view",
        "PUT": "payment_manage",
        "PATCH": "payment_manage",
    }

    def get_queryset(self):
        return self.scoped_queryset(
            CustomerPayment.objects.select_related(
                "company",
                "customer",
                "deposit_account",
                "created_by",
                "posted_by",
                "journal_entry",
            ).prefetch_related(
                "payment_allocations__invoice",
            ),
            self.get_permission_code(),
        )

    def perform_update(self, serializer):
        self.check_company_access(
            serializer.instance.company_id,
            "payment_manage",
        )
        serializer.save()


# ---------------------------------------------------------
# PAYMENT ALLOCATIONS
# ---------------------------------------------------------

class PaymentAllocationListCreateView(
    FinancePermissionMixin,
    generics.ListCreateAPIView,
):
    serializer_class = PaymentAllocationSerializer

    permission_map = {
        "GET": "payment_view",
        "POST": "payment_manage",
    }

    def get_payment(self):
        queryset = CustomerPayment.objects.select_related("company")

        queryset = self.scoped_queryset(
            queryset,
            self.get_permission_code(),
        )

        return get_object_or_404(
            queryset,
            pk=self.kwargs["payment_id"],
        )

    def get_queryset(self):
        payment = self.get_payment()

        return PaymentAllocation.objects.filter(
            payment=payment,
        ).select_related("invoice", "payment")

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["payment"] = self.get_payment()
        return context

    @transaction.atomic
    def perform_create(self, serializer):
        payment = CustomerPayment.objects.select_for_update().get(
            pk=self.kwargs["payment_id"],
        )

        if payment.status != CustomerPayment.Status.DRAFT:
            raise ValidationError(
                "Allocations can only be added to draft payments."
            )

        self.check_company_access(
            payment.company_id,
            "payment_manage",
        )

        serializer.save(payment=payment)


class PaymentAllocationDetailView(
    FinancePermissionMixin,
    generics.RetrieveUpdateDestroyAPIView,
):
    serializer_class = PaymentAllocationSerializer

    permission_map = {
        "GET": "payment_view",
        "PUT": "payment_manage",
        "PATCH": "payment_manage",
        "DELETE": "payment_manage",
    }

    def get_payment(self):
        queryset = CustomerPayment.objects.select_related("company")

        queryset = self.scoped_queryset(
            queryset,
            self.get_permission_code(),
        )

        return get_object_or_404(
            queryset,
            pk=self.kwargs["payment_id"],
        )

    def get_queryset(self):
        payment = self.get_payment()

        return PaymentAllocation.objects.filter(
            payment=payment,
        ).select_related("invoice", "payment")

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["payment"] = self.get_payment()
        return context

    @transaction.atomic
    def perform_update(self, serializer):
        payment = CustomerPayment.objects.select_for_update().get(
            pk=self.kwargs["payment_id"],
        )

        if payment.status != CustomerPayment.Status.DRAFT:
            raise ValidationError(
                "Only allocations belonging to draft payments can be edited."
            )

        self.check_company_access(
            payment.company_id,
            "payment_manage",
        )

        serializer.save()

    @transaction.atomic
    def perform_destroy(self, instance):
        payment = CustomerPayment.objects.select_for_update().get(
            pk=self.kwargs["payment_id"],
        )

        if payment.status != CustomerPayment.Status.DRAFT:
            raise ValidationError(
                "Only allocations belonging to draft payments can be deleted."
            )

        self.check_company_access(
            payment.company_id,
            "payment_manage",
        )

        instance.delete()


# ---------------------------------------------------------
# POST CUSTOMER PAYMENT
# ---------------------------------------------------------

class PostCustomerPaymentView(FinancePermissionMixin, APIView):
    permission_map = {
        "POST": "payment_post",
    }

    def post(self, request, pk):
        queryset = CustomerPayment.objects.select_related("company")

        queryset = self.scoped_queryset(
            queryset,
            "payment_post",
        )

        payment = get_object_or_404(queryset, pk=pk)

        try:
            posted_payment = post_customer_payment(
                payment_id=payment.id,
                user=request.user,
            )
        except DjangoValidationError as exc:
            raise ValidationError(
                getattr(exc, "message_dict", None) or exc.messages
            )

        posted_payment = CustomerPayment.objects.select_related(
            "company",
            "customer",
            "deposit_account",
            "journal_entry",
            "posted_by",
        ).prefetch_related(
            "payment_allocations__invoice",
        ).get(pk=posted_payment.pk)

        return Response(
            CustomerPaymentSerializer(posted_payment).data,
            status=status.HTTP_200_OK,
        )


# =========================================================
# ACCOUNTS PAYABLE API
# =========================================================


# ---------------------------------------------------------
# SUPPLIERS
# ---------------------------------------------------------

class SupplierListCreateView(FinancePermissionMixin, generics.ListCreateAPIView):
    serializer_class = SupplierSerializer

    permission_map = {
        "GET": "supplier_view",
        "POST": "supplier_manage",
    }

    def get_queryset(self):
        queryset = Supplier.objects.select_related("company")

        queryset = self.scoped_queryset(
            queryset,
            self.get_permission_code(),
        )

        company_id = self.request.query_params.get("company")
        search = self.request.query_params.get("search")
        active = self.request.query_params.get("active")

        if company_id:
            queryset = queryset.filter(company_id=company_id)

        if search:
            from django.db.models import Q
            queryset = queryset.filter(
                Q(name__icontains=search)
                | Q(supplier_code__icontains=search)
                | Q(email__icontains=search)
                | Q(phone__icontains=search)
            )

        if active is not None:
            queryset = queryset.filter(
                is_active=active.lower() == "true"
            )

        return queryset.order_by("name")

    def perform_create(self, serializer):
        company = serializer.validated_data["company"]

        self.check_company_access(
            company.id,
            "supplier_manage",
        )

        serializer.save()


class SupplierDetailView(FinancePermissionMixin, generics.RetrieveUpdateAPIView):
    serializer_class = SupplierSerializer

    permission_map = {
        "GET": "supplier_view",
        "PUT": "supplier_manage",
        "PATCH": "supplier_manage",
    }

    def get_queryset(self):
        return self.scoped_queryset(
            Supplier.objects.select_related("company"),
            self.get_permission_code(),
        )

    def perform_update(self, serializer):
        self.check_company_access(
            serializer.instance.company_id,
            "supplier_manage",
        )
        serializer.save()


# ---------------------------------------------------------
# SUPPLIER BILLS
# ---------------------------------------------------------

class SupplierBillListCreateView(
    FinancePermissionMixin,
    generics.ListCreateAPIView,
):
    serializer_class = SupplierBillSerializer

    permission_map = {
        "GET": "supplier_bill_view",
        "POST": "supplier_bill_manage",
    }

    def get_queryset(self):
        queryset = SupplierBill.objects.select_related(
            "company",
            "supplier",
            "payable_account",
            "created_by",
            "posted_by",
            "journal_entry",
        ).prefetch_related(
            "lines",
            "payment_allocations__payment",
        )

        queryset = self.scoped_queryset(
            queryset,
            self.get_permission_code(),
        )

        company_id = self.request.query_params.get("company")
        supplier_id = self.request.query_params.get("supplier")
        bill_status = self.request.query_params.get("status")
        search = self.request.query_params.get("search")

        if company_id:
            queryset = queryset.filter(company_id=company_id)

        if supplier_id:
            queryset = queryset.filter(supplier_id=supplier_id)

        if bill_status:
            queryset = queryset.filter(status=bill_status.upper())

        if search:
            from django.db.models import Q
            queryset = queryset.filter(
                Q(bill_number__icontains=search)
                | Q(supplier_invoice_number__icontains=search)
                | Q(supplier__name__icontains=search)
                | Q(reference__icontains=search)
            )

        return queryset.order_by("-bill_date", "-created_at")

    def perform_create(self, serializer):
        company = serializer.validated_data["company"]

        self.check_company_access(
            company.id,
            "supplier_bill_manage",
        )

        serializer.save(created_by=self.request.user)


class SupplierBillDetailView(
    FinancePermissionMixin,
    generics.RetrieveUpdateAPIView,
):
    serializer_class = SupplierBillSerializer

    permission_map = {
        "GET": "supplier_bill_view",
        "PUT": "supplier_bill_manage",
        "PATCH": "supplier_bill_manage",
    }

    def get_queryset(self):
        return self.scoped_queryset(
            SupplierBill.objects.select_related(
                "company",
                "supplier",
                "payable_account",
                "created_by",
                "posted_by",
                "journal_entry",
            ).prefetch_related(
                "lines",
                "payment_allocations__payment",
            ),
            self.get_permission_code(),
        )

    def perform_update(self, serializer):
        self.check_company_access(
            serializer.instance.company_id,
            "supplier_bill_manage",
        )
        serializer.save()


# ---------------------------------------------------------
# SUPPLIER BILL LINES
# ---------------------------------------------------------

class SupplierBillLineListCreateView(
    FinancePermissionMixin,
    generics.ListCreateAPIView,
):
    serializer_class = SupplierBillLineSerializer

    permission_map = {
        "GET": "supplier_bill_view",
        "POST": "supplier_bill_manage",
    }

    def get_bill(self):
        queryset = SupplierBill.objects.select_related(
            "company",
            "supplier",
        )

        queryset = self.scoped_queryset(
            queryset,
            self.get_permission_code(),
        )

        return get_object_or_404(
            queryset,
            pk=self.kwargs["bill_id"],
        )

    def get_queryset(self):
        bill = self.get_bill()

        return SupplierBillLine.objects.filter(
            bill=bill,
        ).select_related(
            "bill",
            "expense_account",
            "tax_account",
        )

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["bill"] = self.get_bill()
        return context

    @transaction.atomic
    def perform_create(self, serializer):
        bill = (
            SupplierBill.objects
            .select_for_update()
            .get(pk=self.kwargs["bill_id"])
        )

        if bill.status != SupplierBill.Status.DRAFT:
            raise ValidationError(
                "You can only add lines to a draft supplier bill."
            )

        self.check_company_access(
            bill.company_id,
            "supplier_bill_manage",
        )

        serializer.save(bill=bill)


class SupplierBillLineDetailView(
    FinancePermissionMixin,
    generics.RetrieveUpdateDestroyAPIView,
):
    serializer_class = SupplierBillLineSerializer

    permission_map = {
        "GET": "supplier_bill_view",
        "PUT": "supplier_bill_manage",
        "PATCH": "supplier_bill_manage",
        "DELETE": "supplier_bill_manage",
    }

    def get_bill(self):
        queryset = SupplierBill.objects.select_related("company")

        queryset = self.scoped_queryset(
            queryset,
            self.get_permission_code(),
        )

        return get_object_or_404(
            queryset,
            pk=self.kwargs["bill_id"],
        )

    def get_queryset(self):
        bill = self.get_bill()

        return SupplierBillLine.objects.filter(
            bill=bill,
        ).select_related(
            "bill",
            "expense_account",
            "tax_account",
        )

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["bill"] = self.get_bill()
        return context

    @transaction.atomic
    def perform_update(self, serializer):
        bill = (
            SupplierBill.objects
            .select_for_update()
            .get(pk=self.kwargs["bill_id"])
        )

        if bill.status != SupplierBill.Status.DRAFT:
            raise ValidationError(
                "Only lines belonging to draft supplier bills can be edited."
            )

        self.check_company_access(
            bill.company_id,
            "supplier_bill_manage",
        )

        serializer.save()

    @transaction.atomic
    def perform_destroy(self, instance):
        bill = (
            SupplierBill.objects
            .select_for_update()
            .get(pk=self.kwargs["bill_id"])
        )

        if bill.status != SupplierBill.Status.DRAFT:
            raise ValidationError(
                "Only lines belonging to draft supplier bills can be deleted."
            )

        self.check_company_access(
            bill.company_id,
            "supplier_bill_manage",
        )

        instance.delete()


# ---------------------------------------------------------
# POST SUPPLIER BILL
# ---------------------------------------------------------

class PostSupplierBillView(FinancePermissionMixin, APIView):
    permission_map = {
        "POST": "supplier_bill_post",
    }

    def post(self, request, pk):
        queryset = SupplierBill.objects.select_related(
            "company",
            "supplier",
        )

        queryset = self.scoped_queryset(
            queryset,
            "supplier_bill_post",
        )

        bill = get_object_or_404(queryset, pk=pk)

        try:
            posted_bill = post_supplier_bill(
                bill_id=bill.id,
                user=request.user,
            )
        except DjangoValidationError as exc:
            raise ValidationError(
                getattr(exc, "message_dict", None) or exc.messages
            )

        posted_bill = SupplierBill.objects.select_related(
            "company",
            "supplier",
            "payable_account",
            "journal_entry",
            "posted_by",
        ).prefetch_related("lines").get(pk=posted_bill.pk)

        return Response(
            SupplierBillSerializer(posted_bill).data,
            status=status.HTTP_200_OK,
        )


# ---------------------------------------------------------
# SUPPLIER PAYMENTS
# ---------------------------------------------------------

class SupplierPaymentListCreateView(
    FinancePermissionMixin,
    generics.ListCreateAPIView,
):
    serializer_class = SupplierPaymentSerializer

    permission_map = {
        "GET": "supplier_payment_view",
        "POST": "supplier_payment_manage",
    }

    def get_queryset(self):
        queryset = SupplierPayment.objects.select_related(
            "company",
            "supplier",
            "deposit_account",
            "created_by",
            "posted_by",
            "journal_entry",
        ).prefetch_related(
            "payment_allocations__bill",
        )

        queryset = self.scoped_queryset(
            queryset,
            self.get_permission_code(),
        )

        company_id = self.request.query_params.get("company")
        supplier_id = self.request.query_params.get("supplier")
        payment_status = self.request.query_params.get("status")

        if company_id:
            queryset = queryset.filter(company_id=company_id)

        if supplier_id:
            queryset = queryset.filter(supplier_id=supplier_id)

        if payment_status:
            queryset = queryset.filter(status=payment_status.upper())

        return queryset.order_by("-payment_date", "-created_at")

    def perform_create(self, serializer):
        company = serializer.validated_data["company"]

        self.check_company_access(
            company.id,
            "supplier_payment_manage",
        )

        serializer.save(created_by=self.request.user)


class SupplierPaymentDetailView(
    FinancePermissionMixin,
    generics.RetrieveUpdateAPIView,
):
    serializer_class = SupplierPaymentSerializer

    permission_map = {
        "GET": "supplier_payment_view",
        "PUT": "supplier_payment_manage",
        "PATCH": "supplier_payment_manage",
    }

    def get_queryset(self):
        return self.scoped_queryset(
            SupplierPayment.objects.select_related(
                "company",
                "supplier",
                "deposit_account",
                "created_by",
                "posted_by",
                "journal_entry",
            ).prefetch_related(
                "payment_allocations__bill",
            ),
            self.get_permission_code(),
        )

    def perform_update(self, serializer):
        self.check_company_access(
            serializer.instance.company_id,
            "supplier_payment_manage",
        )
        serializer.save()


# ---------------------------------------------------------
# SUPPLIER PAYMENT ALLOCATIONS
# ---------------------------------------------------------

class SupplierPaymentAllocationListCreateView(
    FinancePermissionMixin,
    generics.ListCreateAPIView,
):
    serializer_class = SupplierPaymentAllocationSerializer

    permission_map = {
        "GET": "supplier_payment_view",
        "POST": "supplier_payment_manage",
    }

    def get_payment(self):
        queryset = SupplierPayment.objects.select_related("company")

        queryset = self.scoped_queryset(
            queryset,
            self.get_permission_code(),
        )

        return get_object_or_404(
            queryset,
            pk=self.kwargs["payment_id"],
        )

    def get_queryset(self):
        payment = self.get_payment()

        return SupplierPaymentAllocation.objects.filter(
            payment=payment,
        ).select_related(
            "payment",
            "bill",
        )

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["payment"] = self.get_payment()
        return context

    @transaction.atomic
    def perform_create(self, serializer):
        payment = (
            SupplierPayment.objects
            .select_for_update()
            .get(pk=self.kwargs["payment_id"])
        )

        if payment.status != SupplierPayment.Status.DRAFT:
            raise ValidationError(
                "Allocations can only be added to draft supplier payments."
            )

        self.check_company_access(
            payment.company_id,
            "supplier_payment_manage",
        )

        serializer.save(payment=payment)


class SupplierPaymentAllocationDetailView(
    FinancePermissionMixin,
    generics.RetrieveUpdateDestroyAPIView,
):
    serializer_class = SupplierPaymentAllocationSerializer

    permission_map = {
        "GET": "supplier_payment_view",
        "PUT": "supplier_payment_manage",
        "PATCH": "supplier_payment_manage",
        "DELETE": "supplier_payment_manage",
    }

    def get_payment(self):
        queryset = SupplierPayment.objects.select_related("company")

        queryset = self.scoped_queryset(
            queryset,
            self.get_permission_code(),
        )

        return get_object_or_404(
            queryset,
            pk=self.kwargs["payment_id"],
        )

    def get_queryset(self):
        payment = self.get_payment()

        return SupplierPaymentAllocation.objects.filter(
            payment=payment,
        ).select_related(
            "payment",
            "bill",
        )

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["payment"] = self.get_payment()
        return context

    @transaction.atomic
    def perform_update(self, serializer):
        payment = (
            SupplierPayment.objects
            .select_for_update()
            .get(pk=self.kwargs["payment_id"])
        )

        if payment.status != SupplierPayment.Status.DRAFT:
            raise ValidationError(
                "Only allocations belonging to draft payments can be edited."
            )

        self.check_company_access(
            payment.company_id,
            "supplier_payment_manage",
        )

        serializer.save()

    @transaction.atomic
    def perform_destroy(self, instance):
        payment = (
            SupplierPayment.objects
            .select_for_update()
            .get(pk=self.kwargs["payment_id"])
        )

        if payment.status != SupplierPayment.Status.DRAFT:
            raise ValidationError(
                "Only allocations belonging to draft payments can be deleted."
            )

        self.check_company_access(
            payment.company_id,
            "supplier_payment_manage",
        )

        instance.delete()


# ---------------------------------------------------------
# POST SUPPLIER PAYMENT
# ---------------------------------------------------------

class PostSupplierPaymentView(FinancePermissionMixin, APIView):
    permission_map = {
        "POST": "supplier_payment_post",
    }

    def post(self, request, pk):
        queryset = SupplierPayment.objects.select_related(
            "company",
            "supplier",
        )

        queryset = self.scoped_queryset(
            queryset,
            "supplier_payment_post",
        )

        payment = get_object_or_404(queryset, pk=pk)

        try:
            posted_payment = post_supplier_payment(
                payment_id=payment.id,
                user=request.user,
            )
        except DjangoValidationError as exc:
            raise ValidationError(
                getattr(exc, "message_dict", None) or exc.messages
            )

        posted_payment = SupplierPayment.objects.select_related(
            "company",
            "supplier",
            "deposit_account",
            "journal_entry",
            "posted_by",
        ).prefetch_related(
            "payment_allocations__bill",
        ).get(pk=posted_payment.pk)

        return Response(
            SupplierPaymentSerializer(posted_payment).data,
            status=status.HTTP_200_OK,
        )
