from datetime import date
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import patch

from django.test import SimpleTestCase

from payroll.services.statutory import calculate_kenya_statutory


class RateCollection(list):
    def filter(self, **criteria):
        applies_to = criteria["applies_to__in"]
        return RateCollection(
            rate for rate in self if rate.applies_to in applies_to
        )

    def exists(self):
        return bool(self)

    def first(self):
        return self[0] if self else None


class StatutoryCalculationTests(SimpleTestCase):
    def test_selects_shif_income_band_and_deducts_qualifying_amounts(self):
        rates = {
            "NSSF": RateCollection([
                SimpleNamespace(
                    lower_limit=Decimal("0"),
                    upper_limit=Decimal("108000"),
                    rate=Decimal("6"),
                    fixed_amount=Decimal("0"),
                    applies_to="EMPLOYEE",
                ),
            ]),
            "SHIF": RateCollection([
                SimpleNamespace(
                    lower_limit=Decimal("0"),
                    upper_limit=Decimal("29999"),
                    rate=Decimal("1"),
                    fixed_amount=Decimal("0"),
                    applies_to="EMPLOYEE",
                ),
                SimpleNamespace(
                    lower_limit=Decimal("30000"),
                    upper_limit=None,
                    rate=Decimal("2.75"),
                    fixed_amount=Decimal("0"),
                    applies_to="EMPLOYEE",
                ),
            ]),
            "HOUSING_LEVY": RateCollection([
                SimpleNamespace(
                    lower_limit=Decimal("0"),
                    upper_limit=None,
                    rate=Decimal("1"),
                    fixed_amount=Decimal("0"),
                    applies_to="EMPLOYEE",
                ),
            ]),
            "PAYE": RateCollection(),
            "PERSONAL_RELIEF": RateCollection(),
        }

        with patch(
            "payroll.services.statutory.get_statutory_rates",
            side_effect=lambda company, statutory_type, payroll_date: rates[
                statutory_type
            ],
        ):
            result = calculate_kenya_statutory(
                company=None,
                payroll_date=date(2026, 2, 1),
                gross_pay=Decimal("40000"),
            )

        self.assertEqual(result["shif"], Decimal("1100.00"))
        self.assertEqual(result["taxable_pay"], Decimal("36100.00"))
