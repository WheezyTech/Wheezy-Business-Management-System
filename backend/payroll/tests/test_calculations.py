
from decimal import Decimal
from types import SimpleNamespace

from django.test import SimpleTestCase

from payroll.services.statutory import (
    money,
    calculate_progressive_tax,
    calculate_capped_contribution,
)


class PayrollCalculationTests(SimpleTestCase):

    def test_money_rounding(self):
        self.assertEqual(
            money("100.456"),
            Decimal("100.46"),
        )

    def test_progressive_tax(self):
        bands = [
            SimpleNamespace(
                lower_limit=Decimal("0"),
                upper_limit=Decimal("24000"),
                rate=Decimal("10"),
            ),
            SimpleNamespace(
                lower_limit=Decimal("24000"),
                upper_limit=Decimal("32333"),
                rate=Decimal("25"),
            ),
            SimpleNamespace(
                lower_limit=Decimal("32333"),
                upper_limit=Decimal("500000"),
                rate=Decimal("30"),
            ),
            SimpleNamespace(
                lower_limit=Decimal("500000"),
                upper_limit=Decimal("800000"),
                rate=Decimal("32.5"),
            ),
            SimpleNamespace(
                lower_limit=Decimal("800000"),
                upper_limit=None,
                rate=Decimal("35"),
            ),
        ]

        self.assertEqual(
            calculate_progressive_tax(
                Decimal("24000"), bands
            ),
            Decimal("2400.00"),
        )

        self.assertEqual(
            calculate_progressive_tax(
                Decimal("100000"), bands
            ),
            Decimal("24783.35"),
        )

    def test_progressive_tax_above_top_band(self):
        bands = [
            SimpleNamespace(
                lower_limit=Decimal("0"),
                upper_limit=Decimal("24000"),
                rate=Decimal("10"),
            ),
            SimpleNamespace(
                lower_limit=Decimal("24000"),
                upper_limit=Decimal("32333"),
                rate=Decimal("25"),
            ),
            SimpleNamespace(
                lower_limit=Decimal("32333"),
                upper_limit=Decimal("500000"),
                rate=Decimal("30"),
            ),
            SimpleNamespace(
                lower_limit=Decimal("500000"),
                upper_limit=Decimal("800000"),
                rate=Decimal("32.5"),
            ),
            SimpleNamespace(
                lower_limit=Decimal("800000"),
                upper_limit=None,
                rate=Decimal("35"),
            ),
        ]

        self.assertEqual(
            calculate_progressive_tax(
                Decimal("1000000"), bands
            ),
            Decimal("312283.35"),
        )

    def test_nssf_tier_calculation(self):
        tiers = [
            SimpleNamespace(
                lower_limit=Decimal("0"),
                upper_limit=Decimal("9000"),
                rate=Decimal("6"),
            ),
            SimpleNamespace(
                lower_limit=Decimal("9000"),
                upper_limit=Decimal("108000"),
                rate=Decimal("6"),
            ),
        ]

        self.assertEqual(
            calculate_capped_contribution(
                Decimal("5000"), tiers
            ),
            Decimal("300.00"),
        )

        self.assertEqual(
            calculate_capped_contribution(
                Decimal("10000"), tiers
            ),
            Decimal("600.00"),
        )

        self.assertEqual(
            calculate_capped_contribution(
                Decimal("108000"), tiers
            ),
            Decimal("6480.00"),
        )

        self.assertEqual(
            calculate_capped_contribution(
                Decimal("150000"), tiers
            ),
            Decimal("6480.00"),
        )
