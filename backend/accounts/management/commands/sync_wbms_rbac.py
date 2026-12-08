
from django.core.management.base import BaseCommand, CommandError

from accounts.models import (
    Role,
    AccessPermission,
    RolePermission,
)


class Command(BaseCommand):
    help = "Synchronize WBMS permissions and SUPER_ADMIN access."

    def handle(self, *args, **options):

        permission_definitions = [
            ("accounts", "View users", "user_view"),
            ("accounts", "Manage users", "user_manage"),
            ("accounts", "View roles", "role_view"),
            ("accounts", "Manage roles", "role_manage"),
        ]

        created_permissions = 0

        for module, name, codename in permission_definitions:

            permission, created = AccessPermission.objects.get_or_create(
                codename=codename,
                defaults={
                    "module": module,
                    "name": name,
                },
            )

            if created:
                created_permissions += 1
                self.stdout.write(
                    self.style.SUCCESS(
                        f"Created permission: {codename}"
                    )
                )

        try:
            super_admin = Role.objects.get(code="SUPER_ADMIN")
        except Role.DoesNotExist:
            raise CommandError(
                "SUPER_ADMIN role was not found. "
                "Run seed_wbms first."
            )

        created_assignments = 0

        for permission in AccessPermission.objects.all():

            _, created = RolePermission.objects.get_or_create(
                role=super_admin,
                permission=permission,
            )

            if created:
                created_assignments += 1

        self.stdout.write("")
        self.stdout.write(
            self.style.SUCCESS(
                "WBMS RBAC synchronization completed."
            )
        )
        self.stdout.write(
            f"New permissions: {created_permissions}"
        )
        self.stdout.write(
            f"New SUPER_ADMIN permission assignments: "
            f"{created_assignments}"
        )
        self.stdout.write(
            f"Total active permissions: "
            f"{AccessPermission.objects.count()}"
        )
