from datetime import date
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import Mock, patch

from django.core.exceptions import ValidationError as DjangoValidationError
from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient

from accounts.models import (
    AccessPermission,
    Role,
    RolePermission,
    User,
    UserRole,
)
from finance.models import (
    Account,
    AccountingPeriod,
    Customer,
    CustomerPayment,
    FiscalYear,
    Invoice,
    JournalEntry,
    JournalLine,
)
from finance.services.journals import (
    post_journal_entry,
    reverse_journal_entry,
)
from organizations.models import Company


class UnauthorizedJournalLookupTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="finance-user@example.com",
            password="TestPassword123!",
            first_name="Finance",
            last_name="User",
        )
        self.allowed_company = Company.objects.create(name="Allowed Company")
        self.entry_company = Company.objects.create(name="Other Company")

        role = Role.objects.create(
            name="Company Finance User",
            code="COMPANY_FINANCE_USER",
        )
        for codename in (
            "journal_view",
            "journal_post",
            "journal_reverse",
        ):
            permission = AccessPermission.objects.create(
                module="finance",
                name=codename,
                codename=codename,
            )
            RolePermission.objects.create(
                role=role,
                permission=permission,
            )

        UserRole.objects.create(
            user=self.user,
            role=role,
            company=self.allowed_company,
        )

        fiscal_year = FiscalYear.objects.create(
            company=self.entry_company,
            name="2026",
            start_date=date(2026, 1, 1),
            end_date=date(2026, 12, 31),
        )
        period = AccountingPeriod.objects.create(
            company=self.entry_company,
            fiscal_year=fiscal_year,
            name="December 2026",
            start_date=date(2026, 12, 1),
            end_date=date(2026, 12, 31),
        )
        self.entry = JournalEntry.objects.create(
            company=self.entry_company,
            period=period,
            entry_number="JRN-UNAUTHORIZED",
            entry_date=date(2026, 12, 1),
            description="Unauthorized journal",
            created_by=self.user,
        )

        self.client = APIClient()
        self.client.force_authenticate(user=self.user)

    def test_journal_lines_post_and_reverse_hide_out_of_scope_entries(self):
        entry_id = self.entry.id
        requests = (
            (
                "get",
                f"/api/v1/finance/journals/{entry_id}/lines/",
                {},
            ),
            (
                "post",
                f"/api/v1/finance/journals/{entry_id}/post/",
                {},
            ),
            (
                "post",
                f"/api/v1/finance/journals/{entry_id}/reverse/",
                {},
            ),
        )

        for method, url, data in requests:
            with self.subTest(url=url):
                response = getattr(self.client, method)(
                    url,
                    data=data,
                    format="json",
                )
                self.assertEqual(response.status_code, 404)


class ClosingApiViewsTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="closing-user@example.com",
            password="TestPassword123!",
            first_name="Closing",
            last_name="User",
        )
        self.company = Company.objects.create(name="Closing Company")

        role = Role.objects.create(
            name="Period Closing User",
            code="PERIOD_CLOSING_USER",
        )
        for codename in (
            "accounting_period_close",
            "fiscal_year_close",
        ):
            permission = AccessPermission.objects.create(
                module="finance",
                name=codename,
                codename=codename,
            )
            RolePermission.objects.create(
                role=role,
                permission=permission,
            )

        UserRole.objects.create(
            user=self.user,
            role=role,
            company=self.company,
        )

        self.fiscal_year = FiscalYear.objects.create(
            company=self.company,
            name="2026",
            start_date=date(2026, 1, 1),
            end_date=date(2026, 12, 31),
        )
        self.period = AccountingPeriod.objects.create(
            company=self.company,
            fiscal_year=self.fiscal_year,
            name="December 2026",
            start_date=date(2026, 12, 1),
            end_date=date(2026, 12, 31),
        )

        self.client = APIClient()
        self.client.force_authenticate(user=self.user)

    def test_period_and_fiscal_year_can_be_closed_through_api(self):
        period_response = self.client.post(
            reverse(
                "accounting-period-close",
                kwargs={"pk": self.period.pk},
            ),
            data={},
            format="json",
        )
        self.assertEqual(period_response.status_code, 200)

        fiscal_year_response = self.client.post(
            reverse(
                "fiscal-year-close",
                kwargs={"pk": self.fiscal_year.pk},
            ),
            data={},
            format="json",
        )
        self.assertEqual(fiscal_year_response.status_code, 200)

        self.period.refresh_from_db()
        self.fiscal_year.refresh_from_db()
        self.assertEqual(self.period.status, AccountingPeriod.Status.CLOSED)
        self.assertEqual(self.fiscal_year.status, FiscalYear.Status.CLOSED)

    def test_closing_endpoints_hide_out_of_scope_records(self):
        other_company = Company.objects.create(name="Other Closing Company")
        other_year = FiscalYear.objects.create(
            company=other_company,
            name="2026",
            start_date=date(2026, 1, 1),
            end_date=date(2026, 12, 31),
        )
        other_period = AccountingPeriod.objects.create(
            company=other_company,
            fiscal_year=other_year,
            name="December 2026",
            start_date=date(2026, 12, 1),
            end_date=date(2026, 12, 31),
        )

        period_response = self.client.post(
            reverse(
                "accounting-period-close",
                kwargs={"pk": other_period.pk},
            ),
            data={},
            format="json",
        )
        fiscal_year_response = self.client.post(
            reverse(
                "fiscal-year-close",
                kwargs={"pk": other_year.pk},
            ),
            data={},
            format="json",
        )

        self.assertEqual(period_response.status_code, 404)
        self.assertEqual(fiscal_year_response.status_code, 404)


class ClosedFiscalYearJournalGuardsTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="journal-guard-user@example.com",
            password="TestPassword123!",
            first_name="Journal",
            last_name="Guard",
        )
        self.company = Company.objects.create(name="Journal Guard Company")

        role = Role.objects.create(
            name="Journal Guard User",
            code="JOURNAL_GUARD_USER",
        )
        permission = AccessPermission.objects.create(
            module="finance",
            name="Manage journal entries",
            codename="journal_manage",
        )
        RolePermission.objects.create(role=role, permission=permission)
        UserRole.objects.create(
            user=self.user,
            role=role,
            company=self.company,
        )

        self.fiscal_year = FiscalYear.objects.create(
            company=self.company,
            name="2026",
            start_date=date(2026, 1, 1),
            end_date=date(2026, 12, 31),
        )
        self.period = AccountingPeriod.objects.create(
            company=self.company,
            fiscal_year=self.fiscal_year,
            name="December 2026",
            start_date=date(2026, 12, 1),
            end_date=date(2026, 12, 31),
        )

        self.client = APIClient()
        self.client.force_authenticate(user=self.user)

    def create_entry(self, entry_number, status=JournalEntry.Status.DRAFT):
        return JournalEntry.objects.create(
            company=self.company,
            period=self.period,
            entry_number=entry_number,
            entry_date=date(2026, 12, 15),
            description="Test journal",
            created_by=self.user,
            status=status,
        )

    def test_posting_and_reversing_are_blocked_after_fiscal_year_close(self):
        self.fiscal_year.status = FiscalYear.Status.CLOSED
        self.fiscal_year.save(update_fields=["status"])

        draft_entry = self.create_entry("JRN-CLOSED-FY-DRAFT")
        with self.assertRaisesRegex(
            DjangoValidationError,
            "The fiscal year is closed. Journals cannot be posted.",
        ):
            post_journal_entry(draft_entry.id, self.user)

        posted_entry = self.create_entry(
            "JRN-CLOSED-FY-POSTED",
            status=JournalEntry.Status.POSTED,
        )
        with self.assertRaisesRegex(
            DjangoValidationError,
            "The fiscal year is closed. Reversal journals cannot be created.",
        ):
            reverse_journal_entry(
                original_entry_id=posted_entry.id,
                user=self.user,
                period_id=self.period.id,
                reversal_date=date(2026, 12, 15),
            )

    def test_system_accounts_require_explicit_posting_override(self):
        entry = self.create_entry("JRN-SYSTEM-ACCOUNTS")
        debit_account = Account.objects.create(
            company=self.company,
            code="1900",
            name="System debit",
            account_type=Account.AccountType.ASSET,
            allow_manual_entries=False,
        )
        credit_account = Account.objects.create(
            company=self.company,
            code="2900",
            name="System credit",
            account_type=Account.AccountType.LIABILITY,
            allow_manual_entries=False,
        )
        JournalLine.objects.create(
            entry=entry,
            account=debit_account,
            debit="10.00",
        )
        JournalLine.objects.create(
            entry=entry,
            account=credit_account,
            credit="10.00",
        )

        with self.assertRaisesRegex(
            DjangoValidationError,
            "Account System debit does not allow manual journal entries.",
        ):
            post_journal_entry(entry.id, self.user)

        posted_entry = post_journal_entry(
            entry.id,
            self.user,
            allow_system_accounts=True,
        )
        self.assertEqual(posted_entry.status, JournalEntry.Status.POSTED)

    def test_journal_creation_is_blocked_after_fiscal_year_close(self):
        self.fiscal_year.status = FiscalYear.Status.CLOSED
        self.fiscal_year.save(update_fields=["status"])

        response = self.client.post(
            reverse("journal-list"),
            data={
                "company": str(self.company.id),
                "period": str(self.period.id),
                "entry_number": "CLIENT-ENTRY-NUMBER",
                "entry_date": "2026-12-15",
                "description": "Should not be created",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("period", response.data)

    def test_closed_period_blocks_journal_line_mutations(self):
        self.period.status = AccountingPeriod.Status.CLOSED
        self.period.save(update_fields=["status"])

        entry = self.create_entry("JRN-CLOSED-PERIOD")
        account = Account.objects.create(
            company=self.company,
            code="1000",
            name="Cash",
            account_type=Account.AccountType.ASSET,
        )
        line = JournalLine.objects.create(
            entry=entry,
            account=account,
            debit="10.00",
        )
        line_url = reverse(
            "journal-line-detail",
            kwargs={"entry_id": entry.id, "pk": line.id},
        )

        create_response = self.client.post(
            reverse(
                "journal-line-list",
                kwargs={"entry_id": entry.id},
            ),
            data={
                "account": str(account.id),
                "debit": "5.00",
                "credit": "0.00",
            },
            format="json",
        )
        update_response = self.client.patch(
            line_url,
            data={"description": "Should not be changed"},
            format="json",
        )
        delete_response = self.client.delete(line_url)

        self.assertEqual(create_response.status_code, 400)
        self.assertEqual(update_response.status_code, 400)
        self.assertEqual(delete_response.status_code, 400)


class FinancialReportCalculationTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="report-user@example.com",
            password="TestPassword123!",
            first_name="Report",
            last_name="User",
        )
        self.company = Company.objects.create(name="Report Company")

        role = Role.objects.create(
            name="Report Reader",
            code="REPORT_READER",
        )
        permission = AccessPermission.objects.create(
            module="finance",
            name="View financial reports",
            codename="finance_report_view",
        )
        RolePermission.objects.create(role=role, permission=permission)
        UserRole.objects.create(
            user=self.user,
            role=role,
            company=self.company,
        )

        fiscal_year = FiscalYear.objects.create(
            company=self.company,
            name="2026",
            start_date=date(2026, 1, 1),
            end_date=date(2026, 12, 31),
        )
        self.period = AccountingPeriod.objects.create(
            company=self.company,
            fiscal_year=fiscal_year,
            name="2026",
            start_date=date(2026, 1, 1),
            end_date=date(2026, 12, 31),
        )

        self.client = APIClient()
        self.client.force_authenticate(user=self.user)

    def create_account(self, code, name, account_type):
        return Account.objects.create(
            company=self.company,
            code=code,
            name=name,
            account_type=account_type,
        )

    def add_posted_line(
        self,
        account,
        entry_number,
        entry_date,
        debit="0.00",
        credit="0.00",
    ):
        entry = JournalEntry.objects.create(
            company=self.company,
            period=self.period,
            entry_number=entry_number,
            entry_date=entry_date,
            description=entry_number,
            created_by=self.user,
            status=JournalEntry.Status.POSTED,
        )
        return JournalLine.objects.create(
            entry=entry,
            account=account,
            debit=debit,
            credit=credit,
        )

    def test_general_ledger_reports_opening_and_running_balances(self):
        cash = self.create_account(
            "1000",
            "Cash",
            Account.AccountType.ASSET,
        )
        opening_only = self.create_account(
            "1100",
            "Opening-only balance",
            Account.AccountType.ASSET,
        )

        self.add_posted_line(
            cash,
            "GL-OPEN-DEBIT",
            date(2026, 2, 1),
            debit="100.00",
        )
        self.add_posted_line(
            cash,
            "GL-OPEN-CREDIT",
            date(2026, 2, 2),
            credit="30.00",
        )
        self.add_posted_line(
            opening_only,
            "GL-OPENING-ONLY",
            date(2026, 2, 3),
            debit="45.00",
        )
        self.add_posted_line(
            cash,
            "GL-PERIOD-DEBIT",
            date(2026, 3, 1),
            debit="20.00",
        )
        self.add_posted_line(
            cash,
            "GL-PERIOD-CREDIT",
            date(2026, 3, 2),
            credit="5.00",
        )

        response = self.client.get(
            reverse("general-ledger"),
            {
                "company": str(self.company.id),
                "from_date": "2026-03-01",
                "to_date": "2026-03-31",
            },
        )

        self.assertEqual(response.status_code, 200)
        accounts = {
            account["account_code"]: account
            for account in response.data["accounts"]
        }
        cash_ledger = accounts["1000"]
        self.assertEqual(cash_ledger["opening_balance"], "70.00")
        self.assertEqual(
            [
                transaction["running_balance"]
                for transaction in cash_ledger["transactions"]
            ],
            ["90.00", "85.00"],
        )
        self.assertEqual(cash_ledger["total_debit"], "20.00")
        self.assertEqual(cash_ledger["total_credit"], "5.00")
        self.assertEqual(cash_ledger["closing_balance"], "85.00")

        opening_only_ledger = accounts["1100"]
        self.assertEqual(opening_only_ledger["opening_balance"], "45.00")
        self.assertEqual(opening_only_ledger["transactions"], [])
        self.assertEqual(opening_only_ledger["closing_balance"], "45.00")

    def test_balance_sheet_includes_cumulative_earnings_in_equity(self):
        asset = self.create_account(
            "1000",
            "Cash",
            Account.AccountType.ASSET,
        )
        liability = self.create_account(
            "2000",
            "Accounts payable",
            Account.AccountType.LIABILITY,
        )
        equity = self.create_account(
            "3000",
            "Share capital",
            Account.AccountType.EQUITY,
        )
        income = self.create_account(
            "4000",
            "Revenue",
            Account.AccountType.INCOME,
        )
        expense = self.create_account(
            "5000",
            "Expenses",
            Account.AccountType.EXPENSE,
        )

        self.add_posted_line(
            asset,
            "BS-ASSET",
            date(2026, 1, 15),
            debit="100.00",
        )
        self.add_posted_line(
            liability,
            "BS-LIABILITY",
            date(2026, 1, 15),
            credit="30.00",
        )
        self.add_posted_line(
            equity,
            "BS-EQUITY",
            date(2026, 1, 15),
            credit="40.00",
        )
        self.add_posted_line(
            income,
            "BS-INCOME",
            date(2026, 1, 15),
            credit="50.00",
        )
        self.add_posted_line(
            expense,
            "BS-EXPENSE",
            date(2026, 1, 15),
            debit="20.00",
        )
        self.add_posted_line(
            income,
            "BS-FUTURE-INCOME",
            date(2026, 7, 1),
            credit="100.00",
        )

        response = self.client.get(
            reverse("balance-sheet"),
            {
                "company": str(self.company.id),
                "to_date": "2026-06-30",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["cumulative_earnings"], "30.00")
        self.assertEqual(response.data["total_assets"], "100.00")
        self.assertEqual(response.data["total_liabilities"], "30.00")
        self.assertEqual(response.data["total_equity"], "70.00")
        self.assertEqual(
            response.data["total_liabilities_and_equity"],
            "100.00",
        )
        self.assertTrue(response.data["balanced"])
        self.assertEqual(
            response.data["equity"][-1],
            {
                "code": "RETAINED_EARNINGS",
                "name": "Accumulated profits / losses",
                "balance": "30.00",
            },
        )


class InvoicePaymentAndValidationTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="invoice-user@example.com",
            password="TestPassword123!",
            first_name="Invoice",
            last_name="User",
        )
        self.company = Company.objects.create(name="Invoice Company")
        self.other_company = Company.objects.create(name="Other Company")
        self.customer = Customer(
            company=self.company,
            name="Invoice Customer",
        )
        self.receivable_account = Account.objects.create(
            company=self.company,
            code="1200",
            name="Accounts receivable",
            account_type=Account.AccountType.ASSET,
        )
        self.invoice = Invoice(
            company=self.company,
            customer=self.customer,
            invoice_number="INV-TEST-001",
            invoice_date=date(2026, 12, 1),
            due_date=date(2026, 12, 31),
            receivable_account=self.receivable_account,
            created_by=self.user,
        )

    def test_amount_paid_sums_only_posted_invoice_allocations(self):
        allocations = [
            SimpleNamespace(amount=Decimal("25.00")),
            SimpleNamespace(amount=Decimal("12.50")),
        ]
        payment_allocations = Mock()
        payment_allocations.filter.return_value = allocations

        with patch.object(
            Invoice,
            "payment_allocations",
            payment_allocations,
        ):
            self.assertEqual(self.invoice.amount_paid, Decimal("37.50"))

        payment_allocations.filter.assert_called_once_with(
            payment__status=CustomerPayment.Status.POSTED,
        )

    def test_invoice_clean_validates_customer_and_receivable_account(self):
        other_customer = Customer(
            company=self.other_company,
            name="Other Customer",
        )
        other_account = Account.objects.create(
            company=self.other_company,
            code="1200",
            name="Other receivables",
            account_type=Account.AccountType.ASSET,
        )
        income_account = Account.objects.create(
            company=self.company,
            code="4000",
            name="Revenue",
            account_type=Account.AccountType.INCOME,
        )

        self.invoice.customer = other_customer
        with self.assertRaisesRegex(
            DjangoValidationError,
            "Customer must belong to the invoice company.",
        ):
            self.invoice.clean()

        self.invoice.customer = self.customer
        self.invoice.receivable_account = other_account
        with self.assertRaisesRegex(
            DjangoValidationError,
            "Receivable account must belong to the invoice company.",
        ):
            self.invoice.clean()

        self.invoice.receivable_account = income_account
        with self.assertRaisesRegex(
            DjangoValidationError,
            "Receivable account must be an ASSET account.",
        ):
            self.invoice.clean()
