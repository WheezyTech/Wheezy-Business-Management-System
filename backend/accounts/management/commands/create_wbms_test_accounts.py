
import secrets

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction
from django.utils import timezone

from accounts.models import Role, UserRole
from organizations.models import Company, Department, Team, Position
from hr.models import Employee


# Internal test accounts and their organizational assignments.
TEST_USERS = {
    "SUPER_ADMIN": {
        "department": None,
        "position": None,
        "team": None,
        "employee": True,
        "staff": True,
    },
    "CEO": {
        "department": None,
        "position": "Chief Executive Officer (CEO)",
        "team": None,
        "employee": True,
    },
    "COO": {
        "department": None,
        "position": "Chief Operating Officer (COO)",
        "team": None,
        "employee": True,
    },
    "HR_MANAGER": {
        "department": "Human Resources",
        "position": "HR Manager",
        "team": "HR Operations Team",
        "employee": True,
    },
    "HR_OFFICER": {
        "department": "Human Resources",
        "position": "HR Officer",
        "team": "HR Operations Team",
        "employee": True,
    },
    "FINANCE_MANAGER": {
        "department": "Finance & Administration",
        "position": "Finance Manager",
        "team": "Finance Team",
        "employee": True,
    },
    "ACCOUNTANT": {
        "department": "Finance & Administration",
        "position": "Accountant",
        "team": "Accounts Team",
        "employee": True,
    },
    "PROJECT_MANAGER": {
        "department": None,
        "position": "Project Manager",
        "team": None,
        "employee": True,
    },
    "SOFTWARE_ENGINEER": {
        "department": "Software Development",
        "position": "Software Engineer",
        "team": "Full-Stack Development Team",
        "employee": True,
    },
    "CYBERSECURITY_ANALYST": {
        "department": "Cybersecurity",
        "position": "Cybersecurity Analyst",
        "team": "Security Operations Team",
        "employee": True,
    },
    "NETWORK_ENGINEER": {
        "department": "Networking & Infrastructure",
        "position": "Network Engineer",
        "team": "Network Administration Team",
        "employee": True,
    },
    "DATABASE_ADMIN": {
        "department": "Database Administration",
        "position": "Database Administrator",
        "team": "Database Management Team",
        "employee": True,
    },
    "IT_SUPPORT": {
        "department": "IT Support",
        "position": "IT Support Technician",
        "team": "Technical Support Team",
        "employee": True,
    },
    "SALES_MANAGER": {
        "department": "Sales & Marketing",
        "position": "Sales Manager",
        "team": "Business Development Team",
        "employee": True,
    },
    "SUPPORT_AGENT": {
        "department": "Client Services & Support",
        "position": "Customer Support Agent",
        "team": "Customer Support Team",
        "employee": True,
    },
    "EMPLOYEE": {
        "department": None,
        "position": None,
        "team": None,
        "employee": True,
    },
    "CLIENT_ADMIN": {
        "employee": False,
        "staff": False,
    },
    "CLIENT_USER": {
        "employee": False,
        "staff": False,
    },
}


class Command(BaseCommand):
    help = "Create development-only WBMS test accounts."

    def add_arguments(self, parser):
        parser.add_argument(
            "--confirm-local",
            action="store_true",
            help="Confirm that this command should run on the local development database.",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError(
                "Test accounts can only be created when DEBUG=True."
            )

        if connection.settings_dict.get("NAME") != "wbms_db":
            raise CommandError(
                "This command is restricted to the local wbms_db database."
            )

        if not options["confirm_local"]:
            raise CommandError(
                "Run with --confirm-local to confirm the local test database."
            )

        company = Company.objects.filter(is_active=True).first()

        if not company:
            raise CommandError("No active company was found.")

        missing_roles = [
            code for code in TEST_USERS
            if not Role.objects.filter(code=code, is_active=True).exists()
        ]

        if missing_roles:
            raise CommandError(
                "These roles are missing or inactive: "
                + ", ".join(missing_roles)
            )

        User = __import__(
            "django.contrib.auth",
            fromlist=["get_user_model"]
        ).get_user_model()

        created_credentials = []
        existing_accounts = []

        for role_code, assignment in TEST_USERS.items():
            email = f"test.{role_code.lower()}@wbms.test"
            first_name = "Test"
            last_name = role_code.replace("_", " ").title()

            user = User.objects.filter(email=email).first()
            is_new = user is None

            if is_new:
                password = secrets.token_urlsafe(18)

                user = User.objects.create_user(
                    email=email,
                    password=password,
                    first_name=first_name,
                    last_name=last_name,
                    is_active=True,
                    is_staff=assignment.get("staff", False),
                )

                created_credentials.append({
                    "role": role_code,
                    "email": email,
                    "password": password,
                })
            else:
                existing_accounts.append(email)

            role = Role.objects.get(code=role_code)

            # Client roles are not assigned to the internal company.
            assigned_company = (
                None
                if role_code in ("CLIENT_ADMIN", "CLIENT_USER")
                else company
            )

            UserRole.objects.get_or_create(
                user=user,
                role=role,
                company=assigned_company,
            )

            if assignment.get("employee"):
                department = None
                team = None
                position = None

                if assignment.get("department"):
                    department = Department.objects.get(
                        company=company,
                        name=assignment["department"],
                    )

                if assignment.get("team"):
                    if not department:
                        raise CommandError(
                            f"{role_code} has a team but no department."
                        )

                    team = Team.objects.get(
                        department=department,
                        name=assignment["team"],
                    )

                if assignment.get("position"):
                    position = Position.objects.get(
                        company=company,
                        department=department,
                        title=assignment["position"],
                    )

                Employee.objects.get_or_create(
                    user=user,
                    defaults={
                        "company": company,
                        "employee_number": f"TEST-{role_code}",
                        "first_name": first_name,
                        "last_name": last_name,
                        "work_email": email,
                        "department": department,
                        "team": team,
                        "position": position,
                        "date_hired": timezone.localdate(),
                    },
                )

        self.stdout.write("")
        self.stdout.write(self.style.SUCCESS(
            "WBMS test-account setup completed."
        ))
        self.stdout.write(
            f"New accounts created: {len(created_credentials)}"
        )
        self.stdout.write(
            f"Existing accounts reused: {len(existing_accounts)}"
        )

        if created_credentials:
            self.stdout.write("")
            self.stdout.write(self.style.WARNING(
                "SAVE THESE GENERATED PASSWORDS NOW. "
                "They will not be displayed again."
            ))

            for item in created_credentials:
                self.stdout.write("")
                self.stdout.write(f"ROLE: {item['role']}")
                self.stdout.write(f"EMAIL: {item['email']}")
                self.stdout.write(f"PASSWORD: {item['password']}")

        if existing_accounts:
            self.stdout.write("")
            self.stdout.write("Existing accounts (passwords unchanged):")

            for email in existing_accounts:
                self.stdout.write(email)

        self.stdout.write("")
        self.stdout.write(
            "Client accounts have role assignments only. "
            "They will be linked to client organizations when the CRM "
            "and client portal modules are implemented."
        )
