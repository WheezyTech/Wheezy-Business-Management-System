
from datetime import date
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction

from payroll.models import StatutoryRate


class Command(BaseCommand):
    help = "Load Kenya statutory payroll rates."

    def handle(self, *args, **options):
        rates = [
            # PAYE monthly progressive tax bands.
            {
                "statutory_type": "PAYE",
                "name": "PAYE 10% - First 24,000",
                "lower_limit": "0",
                "upper_limit": "24000",
                "rate": "10",
                "fixed_amount": "0",
                "effective_from": date(2023, 7, 1),
                "applies_to": "EMPLOYEE",
            },
            {
                "statutory_type": "PAYE",
                "name": "PAYE 25% - Next 8,333",
                "lower_limit": "24000",
                "upper_limit": "32333",
                "rate": "25",
                "fixed_amount": "0",
                "effective_from": date(2023, 7, 1),
                "applies_to": "EMPLOYEE",
            },
            {
                "statutory_type": "PAYE",
                "name": "PAYE 30% - Next 467,667",
                "lower_limit": "32333",
                "upper_limit": "500000",
                "rate": "30",
                "fixed_amount": "0",
                "effective_from": date(2023, 7, 1),
                "applies_to": "EMPLOYEE",
            },
            {
                "statutory_type": "PAYE",
                "name": "PAYE 32.5% - Next 300,000",
                "lower_limit": "500000",
                "upper_limit": "800000",
                "rate": "32.5",
                "fixed_amount": "0",
                "effective_from": date(2023, 7, 1),
                "applies_to": "EMPLOYEE",
            },
            {
                "statutory_type": "PAYE",
                "name": "PAYE 35% - Above 800,000",
                "lower_limit": "800000",
                "upper_limit": None,
                "rate": "35",
                "fixed_amount": "0",
                "effective_from": date(2023, 7, 1),
                "applies_to": "EMPLOYEE",
            },

            # Personal relief.
            {
                "statutory_type": "PERSONAL_RELIEF",
                "name": "Monthly Personal Relief",
                "lower_limit": "0",
                "upper_limit": None,
                "rate": "0",
                "fixed_amount": "2400",
                "effective_from": date(2020, 1, 1),
                "applies_to": "EMPLOYEE",
            },

            # SHIF: 2.75%, minimum KSh 300.
            {
                "statutory_type": "SHIF",
                "name": "SHIF Monthly Contribution",
                "lower_limit": "0",
                "upper_limit": None,
                "rate": "2.75",
                "fixed_amount": "300",
                "effective_from": date(2024, 10, 1),
                "applies_to": "EMPLOYEE",
            },

            # Affordable Housing Levy - employee.
            {
                "statutory_type": "HOUSING_LEVY",
                "name": "Affordable Housing Levy - Employee",
                "lower_limit": "0",
                "upper_limit": None,
                "rate": "1.5",
                "fixed_amount": "0",
                "effective_from": date(2024, 3, 19),
                "applies_to": "EMPLOYEE",
            },

            # Affordable Housing Levy - employer.
            {
                "statutory_type": "HOUSING_LEVY",
                "name": "Affordable Housing Levy - Employer",
                "lower_limit": "0",
                "upper_limit": None,
                "rate": "1.5",
                "fixed_amount": "0",
                "effective_from": date(2024, 3, 19),
                "applies_to": "EMPLOYER",
            },

            # NSSF Year 4 - Tier I employee.
            {
                "statutory_type": "NSSF",
                "name": "NSSF Year 4 Tier I - Employee",
                "lower_limit": "0",
                "upper_limit": "9000",
                "rate": "6",
                "fixed_amount": "0",
                "effective_from": date(2026, 2, 1),
                "applies_to": "EMPLOYEE",
            },

            # NSSF Year 4 - Tier II employee.
            {
                "statutory_type": "NSSF",
                "name": "NSSF Year 4 Tier II - Employee",
                "lower_limit": "9000",
                "upper_limit": "108000",
                "rate": "6",
                "fixed_amount": "0",
                "effective_from": date(2026, 2, 1),
                "applies_to": "EMPLOYEE",
            },

            # NSSF Year 4 - Tier I employer.
            {
                "statutory_type": "NSSF",
                "name": "NSSF Year 4 Tier I - Employer",
                "lower_limit": "0",
                "upper_limit": "9000",
                "rate": "6",
                "fixed_amount": "0",
                "effective_from": date(2026, 2, 1),
                "applies_to": "EMPLOYER",
            },

            # NSSF Year 4 - Tier II employer.
            {
                "statutory_type": "NSSF",
                "name": "NSSF Year 4 Tier II - Employer",
                "lower_limit": "9000",
                "upper_limit": "108000",
                "rate": "6",
                "fixed_amount": "0",
                "effective_from": date(2026, 2, 1),
                "applies_to": "EMPLOYER",
            },
        ]

        created = 0
        updated = 0

        with transaction.atomic():
            for item in rates:
                values = item.copy()
                statutory_type = values.pop("statutory_type")
                name = values.pop("name")

                values["company"] = None
                values["is_active"] = True

                obj, was_created = StatutoryRate.objects.update_or_create(
                    company=None,
                    statutory_type=statutory_type,
                    name=name,
                    effective_from=values["effective_from"],
                    defaults=values,
                )

                if was_created:
                    created += 1
                else:
                    updated += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Kenyan statutory rates loaded. "
                f"Created: {created}; Updated: {updated}"
            )
        )
