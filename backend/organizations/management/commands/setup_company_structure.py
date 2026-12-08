
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils.text import slugify

from organizations.models import Company, Department, Team, Position


COMPANY_STRUCTURE = {
    "Software Development": {
        "teams": [
            "Backend Development Team",
            "Frontend Development Team",
            "Full-Stack Development Team",
            "Software Testing & Quality Assurance Team",
        ],
        "positions": [
            "Software Engineer",
            "Backend Developer",
            "Frontend Developer",
            "Full-Stack Developer",
            "QA Engineer",
        ],
    },
    "Web Development": {
        "teams": [
            "Website Development Team",
            "Web Applications Team",
            "Web Maintenance Team",
        ],
        "positions": [
            "Web Developer",
            "WordPress Developer",
            "Web Application Developer",
        ],
    },
    "Mobile Application Development": {
        "teams": [
            "Android Development Team",
            "iOS Development Team",
            "Mobile Testing Team",
        ],
        "positions": [
            "Android Developer",
            "iOS Developer",
            "Mobile App Developer",
        ],
    },
    "Cybersecurity": {
        "teams": [
            "Security Assessment Team",
            "Security Operations Team",
            "Incident Response Team",
        ],
        "positions": [
            "Cybersecurity Analyst",
            "Security Engineer",
            "Penetration Tester",
        ],
    },
    "Networking & Infrastructure": {
        "teams": [
            "Network Administration Team",
            "Cloud & Server Administration Team",
        ],
        "positions": [
            "Network Engineer",
            "Systems Administrator",
            "Cloud Engineer",
        ],
    },
    "UI/UX & Graphic Design": {
        "teams": [
            "UI/UX Design Team",
            "Graphic Design Team",
        ],
        "positions": [
            "UI/UX Designer",
            "Graphic Designer",
        ],
    },
    "Database Administration": {
        "teams": [
            "Database Management Team",
            "Database Security & Backup Team",
        ],
        "positions": [
            "Database Administrator",
            "Database Engineer",
        ],
    },
    "IT Support": {
        "teams": [
            "Technical Support Team",
            "Helpdesk Team",
            "IT Maintenance Team",
        ],
        "positions": [
            "IT Support Technician",
            "IT Manager",
            "Helpdesk Technician",
        ],
    },
    "Sales & Marketing": {
        "teams": [
            "Business Development Team",
            "Digital Marketing Team",
            "Customer Acquisition Team",
        ],
        "positions": [
            "Sales Executive",
            "Sales Manager",
            "Marketing Officer",
        ],
    },
    "Finance & Administration": {
        "teams": [
            "Finance Team",
            "Accounts Team",
            "Administration Team",
        ],
        "positions": [
            "Accountant",
            "Finance Manager",
            "Finance Officer",
        ],
    },
    "Human Resources": {
        "teams": [
            "Recruitment Team",
            "Employee Relations Team",
            "HR Operations Team",
        ],
        "positions": [
            "HR Manager",
            "HR Officer",
            "Recruiter",
        ],
    },
    "Client Services & Support": {
        "teams": [
            "Customer Support Team",
            "Client Relationship Team",
            "Technical Client Support Team",
        ],
        "positions": [
            "Customer Support Agent",
            "Client Relationship Manager",
        ],
    },
}


MANAGEMENT_POSITIONS = [
    "Chief Executive Officer (CEO)",
    "Chief Operating Officer (COO)",
    "Project Manager",
]


class Command(BaseCommand):
    help = "Create the initial Wheezy Systems organizational structure."

    @transaction.atomic
    def handle(self, *args, **options):
        company = Company.objects.filter(is_active=True).first()

        if not company:
            raise CommandError(
                "No active company found. Create your company in Django Admin first."
            )

        departments_created = 0
        teams_created = 0
        positions_created = 0

        for department_name, details in COMPANY_STRUCTURE.items():
            department, created = Department.objects.get_or_create(
                company=company,
                code=slugify(department_name).upper().replace("-", "_"),
                defaults={
                    "name": department_name,
                    "description": (
                        f"Responsible for {department_name.lower()} "
                        "operations within the company."
                    ),
                    "is_active": True,
                },
            )

            if created:
                departments_created += 1
                self.stdout.write(f"Created department: {department.name}")

            for team_name in details["teams"]:
                _, created = Team.objects.get_or_create(
                    department=department,
                    name=team_name,
                    defaults={"is_active": True},
                )

                if created:
                    teams_created += 1

            for position_title in details["positions"]:
                _, created = Position.objects.get_or_create(
                    company=company,
                    department=department,
                    title=position_title,
                    defaults={"is_active": True},
                )

                if created:
                    positions_created += 1

        for title in MANAGEMENT_POSITIONS:
            _, created = Position.objects.get_or_create(
                company=company,
                department=None,
                title=title,
                defaults={"is_active": True},
            )

            if created:
                positions_created += 1

        self.stdout.write("")
        self.stdout.write(self.style.SUCCESS(
            "Company structure setup completed successfully."
        ))
        self.stdout.write(f"Company: {company.name}")
        self.stdout.write(f"New departments: {departments_created}")
        self.stdout.write(f"New teams: {teams_created}")
        self.stdout.write(f"New positions: {positions_created}")
