
from django.core.management.base import BaseCommand
from django.db import transaction

from accounts.models import (
    User,
    Role,
    AccessPermission,
    RolePermission,
    UserRole,
)


ROLES = {
    "SUPER_ADMIN": "System administrator",
    "CEO": "Chief Executive Officer",
    "COO": "Chief Operating Officer",
    "HR_MANAGER": "Human Resources Manager",
    "HR_OFFICER": "Human Resources Officer",
    "FINANCE_MANAGER": "Finance Manager",
    "ACCOUNTANT": "Accountant",
    "PROJECT_MANAGER": "Project Manager",
    "SOFTWARE_ENGINEER": "Software Engineer",
    "CYBERSECURITY_ANALYST": "Cybersecurity Analyst",
    "NETWORK_ENGINEER": "Network Engineer",
    "DATABASE_ADMIN": "Database Administrator",
    "IT_SUPPORT": "IT Support",
    "SALES_MANAGER": "Sales Manager",
    "SUPPORT_AGENT": "Support Agent",
    "EMPLOYEE": "General Employee",
    "CLIENT_ADMIN": "Client Administrator",
    "CLIENT_USER": "Client User",
}


# Permission format: codename -> (module, display name)
CRM_PERMISSIONS = [
    ("crm_account_view", "View CRM accounts"),
    ("crm_account_manage", "Manage CRM accounts"),
    ("crm_lead_view", "View CRM leads"),
    ("crm_lead_manage", "Manage CRM leads"),
    ("crm_lead_convert", "Convert qualified leads"),
    ("crm_contact_view", "View CRM contacts"),
    ("crm_contact_manage", "Manage CRM contacts"),
    ("crm_opportunity_view", "View sales opportunities"),
    ("crm_opportunity_manage", "Manage sales opportunities"),
    ("crm_activity_view", "View CRM activities"),
    ("crm_activity_manage", "Manage CRM activities"),
    ("crm_followup_view", "View CRM follow-ups"),
    ("crm_followup_manage", "Manage CRM follow-ups"),
]

PERMISSIONS = {
    "dashboard_view": ("dashboard", "View dashboard"),

    "company_view": ("organizations", "View company"),
    "company_manage": ("organizations", "Manage company"),
    "department_view": ("organizations", "View departments"),
    "department_manage": ("organizations", "Manage departments"),

    "employee_view": ("hr", "View employees"),
    "employee_manage": ("hr", "Manage employees"),
    "leave_view": ("hr", "View leave requests"),
    "leave_manage": ("hr", "Manage leave requests"),
    "payroll_view": ("hr", "View payroll"),

    "project_view": ("projects", "View projects"),
    "project_manage": ("projects", "Manage projects"),
    "task_view": ("tasks", "View tasks"),
    "task_manage": ("tasks", "Manage tasks"),

    "finance_view": ("finance", "View financial records"),
    "invoice_manage": ("finance", "Manage invoices"),
    "expense_manage": ("finance", "Manage expenses"),

    "recruitment_view": ("recruitment", "View recruitment"),
    "recruitment_manage": ("recruitment", "Manage recruitment"),

    "client_view": ("crm", "View clients"),
    "client_manage": ("crm", "Manage clients"),

    **{
        codename: ("crm", name)
        for codename, name in CRM_PERMISSIONS
    },

    "support_view": ("support", "View support tickets"),
    "support_manage": ("support", "Manage support tickets"),

    "asset_view": ("assets", "View IT assets"),
    "asset_manage": ("assets", "Manage IT assets"),

    "security_view": ("security", "View security records"),
    "security_manage": ("security", "Manage security records"),

    "report_view": ("reporting", "View reports"),
    "audit_view": ("core", "View audit logs"),
}


ROLE_PERMISSIONS = {
    "CEO": [
        "dashboard_view",
        "company_view",
        "employee_view",
        "project_view",
        "finance_view",
        "client_view",
        "report_view",
        *[codename for codename, _ in CRM_PERMISSIONS],
    ],

    "COO": [
        "dashboard_view",
        "company_view",
        "department_view",
        "employee_view",
        "project_view",
        "project_manage",
        "task_view",
        "task_manage",
        "report_view",
    ],

    "HR_MANAGER": [
        "dashboard_view",
        "employee_view",
        "employee_manage",
        "leave_view",
        "leave_manage",
        "payroll_view",
        "recruitment_view",
        "recruitment_manage",
        "report_view",
    ],

    "HR_OFFICER": [
        "employee_view",
        "employee_manage",
        "leave_view",
        "leave_manage",
        "recruitment_view",
        "recruitment_manage",
    ],

    "FINANCE_MANAGER": [
        "dashboard_view",
        "finance_view",
        "invoice_manage",
        "expense_manage",
        "payroll_view",
        "report_view",
    ],

    "ACCOUNTANT": [
        "finance_view",
        "invoice_manage",
        "expense_manage",
    ],

    "PROJECT_MANAGER": [
        "dashboard_view",
        "project_view",
        "project_manage",
        "task_view",
        "task_manage",
        "client_view",
        "report_view",
    ],

    "SOFTWARE_ENGINEER": [
        "project_view",
        "task_view",
        "task_manage",
    ],

    "CYBERSECURITY_ANALYST": [
        "security_view",
        "security_manage",
        "audit_view",
        "asset_view",
    ],

    "NETWORK_ENGINEER": [
        "asset_view",
        "asset_manage",
        "security_view",
    ],

    "DATABASE_ADMIN": [
        "asset_view",
        "security_view",
        "audit_view",
    ],

    "IT_SUPPORT": [
        "asset_view",
        "support_view",
        "support_manage",
    ],

    "SALES_MANAGER": [
        "dashboard_view",
        "client_view",
        "client_manage",
        "report_view",
        *[codename for codename, _ in CRM_PERMISSIONS],
    ],

    "SUPPORT_AGENT": [
        "support_view",
        "support_manage",
    ],

    "EMPLOYEE": [
        "dashboard_view",
        "project_view",
        "task_view",
    ],

    "CLIENT_ADMIN": [
        "project_view",
        "task_view",
        "support_view",
    ],

    "CLIENT_USER": [
        "project_view",
        "task_view",
        "support_view",
    ],
}


class Command(BaseCommand):
    help = "Create initial WBMS system roles and permissions."

    @transaction.atomic
    def handle(self, *args, **options):

        created_roles = 0
        created_permissions = 0
        created_assignments = 0

        roles = {}

        for code, description in ROLES.items():
            role, created = Role.objects.get_or_create(
                code=code,
                defaults={
                    "name": code.replace("_", " ").title(),
                    "description": description,
                    "is_system_role": True,
                    "is_active": True,
                },
            )

            roles[code] = role

            if created:
                created_roles += 1

        permissions = {}

        for codename, details in PERMISSIONS.items():
            module, name = details

            permission, created = AccessPermission.objects.get_or_create(
                codename=codename,
                defaults={
                    "module": module,
                    "name": name,
                    "description": f"{name} permission",
                },
            )

            permissions[codename] = permission

            if created:
                created_permissions += 1

        for role_code, permission_codes in ROLE_PERMISSIONS.items():

            role = roles[role_code]

            for permission_code in permission_codes:

                _, created = RolePermission.objects.get_or_create(
                    role=role,
                    permission=permissions[permission_code],
                )

                if created:
                    created_assignments += 1

        # Give the first existing superuser a global SUPER_ADMIN role.
        superuser = User.objects.filter(
            is_superuser=True
        ).order_by("date_joined").first()

        if superuser:
            _, created = UserRole.objects.get_or_create(
                user=superuser,
                role=roles["SUPER_ADMIN"],
                company=None,
            )

            if created:
                created_assignments += 1

        self.stdout.write(
            self.style.SUCCESS(
                "WBMS initial role setup completed."
            )
        )

        self.stdout.write(f"New roles: {created_roles}")
        self.stdout.write(f"New permissions: {created_permissions}")
        self.stdout.write(f"New assignments: {created_assignments}")

        if not superuser:
            self.stdout.write(
                self.style.WARNING(
                    "No superuser found. SUPER_ADMIN role was not assigned."
                )
            )
