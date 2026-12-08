
from django.core.management.base import BaseCommand

from accounts.models import AccessPermission


PAYROLL_PERMISSIONS = [
    ("payroll_view", "View payroll"),
    ("payroll_manage", "Manage payroll periods"),
    ("payroll_process", "Process payroll"),
    ("payroll_approve", "Approve payroll"),
    ("payslip_view", "View employee payslips"),
    ("payroll_payment_manage", "Manage payroll payments"),
]


class Command(BaseCommand):
    help = "Register WBMS payroll permissions."

    def handle(self, *args, **options):
        for codename, name in PAYROLL_PERMISSIONS:
            AccessPermission.objects.update_or_create(
                codename=codename,
                defaults={
                    "module": "PAYROLL",
                    "name": name,
                    "description": name,
                },
            )

        self.stdout.write(
            self.style.SUCCESS(
                "Payroll permissions registered successfully."
            )
        )
