from decimal import Decimal
import uuid

from django.core.exceptions import ValidationError
from django.test import SimpleTestCase

from banking.models import (
    BankAccount,
    BankReconciliation,
    BankStatement,
    ReconciliationAdjustment,
)
from finance.models import Account, JournalEntry


class BankReconciliationBalanceTests(SimpleTestCase):
    def make_reconciliation(self, difference):
        statement = BankStatement(
            id=uuid.uuid4(),
            closing_balance=Decimal("100.00"),
            status=BankStatement.Status.DRAFT,
        )
        return BankReconciliation(
            statement=statement,
            statement_balance=Decimal("100.00"),
            book_balance=Decimal("80.00"),
            adjusted_statement_balance=Decimal("95.00"),
            adjusted_book_balance=Decimal("80.00"),
            difference=difference,
            prepared_by_id=uuid.uuid4(),
        )

    def test_difference_is_adjusted_statement_minus_adjusted_book(self):
        reconciliation = self.make_reconciliation(Decimal("15.00"))

        reconciliation.clean()

    def test_difference_must_use_adjusted_balances(self):
        reconciliation = self.make_reconciliation(Decimal("20.00"))

        with self.assertRaisesRegex(
            ValidationError,
            "Difference must equal adjusted statement balance minus adjusted book balance.",
        ):
            reconciliation.clean()


class ReconciliationAdjustmentCounterAccountTests(SimpleTestCase):
    def setUp(self):
        self.company_id = uuid.uuid4()
        bank_account = BankAccount(
            id=uuid.uuid4(),
            company_id=self.company_id,
            ledger_account_id=uuid.uuid4(),
        )
        statement = BankStatement(
            id=uuid.uuid4(),
            bank_account=bank_account,
            end_date=None,
        )
        reconciliation = BankReconciliation(
            id=uuid.uuid4(),
            statement=statement,
        )
        self.journal_entry = JournalEntry(
            id=uuid.uuid4(),
            company_id=self.company_id,
            status=JournalEntry.Status.POSTED,
        )
        self.reconciliation = reconciliation

    def make_adjustment(self, adjustment_type, counter_account):
        return ReconciliationAdjustment(
            reconciliation=self.reconciliation,
            adjustment_type=adjustment_type,
            description="Bank adjustment",
            amount=Decimal("10.00"),
            counter_account=counter_account,
            journal_entry=self.journal_entry,
            created_by_id=uuid.uuid4(),
        )

    def make_account(self, account_type, company_id=None, is_active=True):
        return Account(
            id=uuid.uuid4(),
            company_id=company_id or self.company_id,
            account_type=account_type,
            is_active=is_active,
        )

    def test_bank_charge_requires_an_expense_counter_account(self):
        adjustment = self.make_adjustment(
            ReconciliationAdjustment.AdjustmentType.BANK_CHARGE,
            None,
        )
        with self.assertRaisesRegex(
            ValidationError,
            "Select an expense account for a bank charge.",
        ):
            adjustment.clean()

        adjustment.counter_account = self.make_account("INCOME")
        with self.assertRaisesRegex(
            ValidationError,
            "Bank charges must use an EXPENSE account.",
        ):
            adjustment.clean()

    def test_bank_interest_requires_an_income_counter_account(self):
        adjustment = self.make_adjustment(
            ReconciliationAdjustment.AdjustmentType.BANK_INTEREST,
            None,
        )
        with self.assertRaisesRegex(
            ValidationError,
            "Select an income account for bank interest.",
        ):
            adjustment.clean()

        adjustment.counter_account = self.make_account("EXPENSE")
        with self.assertRaisesRegex(
            ValidationError,
            "Bank interest must use an INCOME account.",
        ):
            adjustment.clean()

    def test_counter_account_must_belong_to_company_and_be_active(self):
        adjustment = self.make_adjustment(
            ReconciliationAdjustment.AdjustmentType.BANK_CHARGE,
            self.make_account("EXPENSE", company_id=uuid.uuid4()),
        )
        with self.assertRaisesRegex(
            ValidationError,
            "The selected account must belong to the same company.",
        ):
            adjustment.clean()

        adjustment.counter_account = self.make_account(
            "EXPENSE",
            is_active=False,
        )
        with self.assertRaisesRegex(
            ValidationError,
            "The selected account is inactive.",
        ):
            adjustment.clean()
