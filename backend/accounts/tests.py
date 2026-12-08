
from django.test import TestCase

from accounts.models import (
    User,
    Role,
    AccessPermission,
    RolePermission,
    UserRole,
)
from accounts.serializers import UserProfileSerializer

from accounts.permissions.rbac import (
    get_permission_company_scope,
    user_can_access_company,
    filter_queryset_by_permission,
)

from organizations.models import Company


class RBACPermissionTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            email="manager@example.com",
            password="TestPassword123!",
            first_name="Test",
            last_name="Manager",
        )

        self.company_a = Company.objects.create(
            name="Company A",
        )

        self.company_b = Company.objects.create(
            name="Company B",
        )

        self.role = Role.objects.create(
            name="HR Manager",
            code="TEST_HR_MANAGER",
        )

        self.permission = AccessPermission.objects.create(
            module="accounts",
            name="View Users",
            codename="user_view",
        )

        RolePermission.objects.create(
            role=self.role,
            permission=self.permission,
        )

        UserRole.objects.create(
            user=self.user,
            role=self.role,
            company=self.company_a,
        )

    def test_user_has_permission_in_assigned_company(self):
        result = user_can_access_company(
            self.user,
            "user_view",
            self.company_a.id,
        )

        self.assertTrue(result)

    def test_user_cannot_access_another_company(self):
        result = user_can_access_company(
            self.user,
            "user_view",
            self.company_b.id,
        )

        self.assertFalse(result)

    def test_permission_scope_returns_assigned_company(self):
        has_global_scope, company_ids = (
            get_permission_company_scope(
                self.user,
                "user_view",
            )
        )

        self.assertFalse(has_global_scope)
        self.assertEqual(company_ids, [self.company_a.id])

    def test_queryset_is_restricted_to_authorized_company(self):
        queryset = filter_queryset_by_permission(
            Company.objects.all(),
            self.user,
            "user_view",
            company_field="id",
        )

        self.assertEqual(
            list(queryset.values_list("id", flat=True)),
            [self.company_a.id],
        )

    def test_user_without_permission_is_denied(self):
        result = user_can_access_company(
            self.user,
            "finance_manage",
            self.company_a.id,
        )

        self.assertFalse(result)

    def test_profile_includes_active_roles_and_assignments(self):
        UserRole.objects.create(
            user=self.user,
            role=self.role,
            company=self.company_b,
        )

        global_role = Role.objects.create(
            name="Global Viewer",
            code="GLOBAL_VIEWER",
        )
        UserRole.objects.create(
            user=self.user,
            role=global_role,
        )

        inactive_role = Role.objects.create(
            name="Inactive Role",
            code="INACTIVE_ROLE",
            is_active=False,
        )
        UserRole.objects.create(
            user=self.user,
            role=inactive_role,
        )

        data = UserProfileSerializer(self.user).data

        self.assertEqual(
            data["roles"],
            ["GLOBAL_VIEWER", "TEST_HR_MANAGER"],
        )
        self.assertEqual(
            [assignment["role_code"] for assignment in data["role_assignments"]],
            ["GLOBAL_VIEWER", "TEST_HR_MANAGER", "TEST_HR_MANAGER"],
        )

        global_assignment = data["role_assignments"][0]
        self.assertIsNone(global_assignment["company"])
        self.assertIsNone(global_assignment["company_name"])
