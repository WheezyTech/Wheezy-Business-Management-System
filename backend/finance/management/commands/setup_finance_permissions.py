
from django.core.management.base import BaseCommand

from accounts.models import Role, AccessPermission, RolePermission


FINANCE_PERMISSIONS = [
    ("finance_view", "View finance module"),
    ("account_view", "View chart of accounts"),
    ("account_manage", "Manage chart of accounts"),
    ("accounting_period_view", "View accounting periods"),
    ("accounting_period_manage", "Manage accounting periods"),
    ("accounting_period_close", "Close accounting periods"),
    ("fiscal_year_close", "Close fiscal years"),
    ("journal_view", "View journal entries"),
    ("journal_manage", "Create and manage draft journals"),
    ("journal_post", "Post journal entries"),
    ("journal_reverse", "Reverse posted journal entries"),
    ("finance_report_view", "View financial reports"),
    ("customer_view", "View customers"),
    ("customer_manage", "Manage customers"),
    ("invoice_view", "View customer invoices"),
    ("invoice_manage", "Create and manage draft invoices"),
    ("invoice_issue", "Issue customer invoices"),
    ("payment_view", "View customer payments"),
    ("payment_manage", "Create and manage draft payments"),
    ("payment_post", "Post customer payments"),
]

AP_PERMISSIONS = [
    ("supplier_view", "View suppliers"),
    ("supplier_manage", "Manage suppliers"),
    ("supplier_bill_view", "View supplier bills"),
    ("supplier_bill_manage", "Manage supplier bills"),
    ("supplier_bill_post", "Post supplier bills"),
    ("supplier_payment_view", "View supplier payments"),
    ("supplier_payment_manage", "Manage supplier payments"),
    ("supplier_payment_post", "Post supplier payments"),
]

BANKING_PERMISSIONS = [
    ("bank_account_view", "View bank accounts"),
    ("bank_account_manage", "Create and manage bank accounts"),
    ("bank_statement_view", "View bank statements"),
    ("bank_statement_manage", "Import and manage bank statements"),
    ("bank_reconciliation_view", "View bank reconciliations"),
    ("bank_reconciliation_manage", "Prepare and manage reconciliations"),
    ("bank_reconciliation_complete", "Complete bank reconciliations"),
]


ROLE_PERMISSIONS = {
    "CEO": [
        "finance_view",
        "account_view",
        "accounting_period_view",
        "journal_view",
        "finance_report_view",
        "customer_view",
        "invoice_view",
        "payment_view",
        "supplier_view",
        "supplier_bill_view",
        "supplier_payment_view",
        "bank_account_view",
        "bank_statement_view",
        "bank_reconciliation_view",
    ],
    "FINANCE_MANAGER": [
        *[code for code, _ in FINANCE_PERMISSIONS],
        *[code for code, _ in AP_PERMISSIONS],
        *[code for code, _ in BANKING_PERMISSIONS],
    ],
    "ACCOUNTANT": [
        "finance_view",
        "account_view",
        "accounting_period_view",
        "journal_view",
        "journal_manage",
        "finance_report_view",
        "customer_view",
        "customer_manage",
        "invoice_view",
        "invoice_manage",
        "invoice_issue",
        "payment_view",
        "payment_manage",
        "payment_post",
        *[code for code, _ in AP_PERMISSIONS],
        *[
            code
            for code, _ in BANKING_PERMISSIONS
            if code != "bank_reconciliation_complete"
        ],
    ],
    "SUPER_ADMIN": [
        *[code for code, _ in FINANCE_PERMISSIONS],
        *[code for code, _ in AP_PERMISSIONS],
        *[code for code, _ in BANKING_PERMISSIONS],
    ],
}


class Command(BaseCommand):
    help = "Create WBMS finance permissions and assign them to finance roles."

    def handle(self, *args, **options):
        created_count = 0

        for codename, name in (
            FINANCE_PERMISSIONS + AP_PERMISSIONS + BANKING_PERMISSIONS
        ):
            permission, created = AccessPermission.objects.get_or_create(
                codename=codename,
                defaults={
                    "module": "FINANCE",
                    "name": name,
                    "description": name,
                },
            )

            if created:
                created_count += 1

        for role_code, permission_codes in ROLE_PERMISSIONS.items():
            role = Role.objects.filter(code=role_code).first()

            if not role:
                self.stdout.write(
                    self.style.WARNING(
                        f"Role {role_code} was not found. Skipping."
                    )
                )
                continue

            for codename in permission_codes:
                permission = AccessPermission.objects.get(
                    codename=codename
                )

                _, created = RolePermission.objects.get_or_create(
                    role=role,
                    permission=permission,
                )

                if created:
                    created_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Finance permissions setup completed. "
                f"{created_count} records created."
            )
        )
