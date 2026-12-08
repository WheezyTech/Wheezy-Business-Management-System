
from rest_framework import generics
from rest_framework.exceptions import PermissionDenied

from accounts.permissions.rbac import (
    HasModulePermission,
    filter_queryset_by_permission,
    user_can_access_company,
)

from .models import Company, Branch, Department, Team, Position
from .serializers import (
    CompanySerializer,
    BranchSerializer,
    DepartmentSerializer,
    TeamSerializer,
    PositionSerializer,
)


def has_global_permission(user, permission_codename):
    """
    Check whether the user has a global permission assignment.
    A global assignment has no company attached.
    """
    if user.is_superuser:
        return True

    return user.role_assignments.filter(
        company__isnull=True,
        role__is_active=True,
        role__role_permissions__permission__codename=permission_codename,
    ).exists()


def require_company_access(user, permission, company_id):
    if not user_can_access_company(user, permission, company_id):
        raise PermissionDenied(
            "You are not authorized to manage this company's records."
        )


# =========================================================
# COMPANIES
# =========================================================

class CompanyListCreateView(generics.ListCreateAPIView):
    serializer_class = CompanySerializer
    permission_classes = [HasModulePermission]

    permission_map = {
        "GET": "company_view",
        "POST": "company_manage",
    }

    def get_queryset(self):
        permission = (
            "company_view"
            if self.request.method == "GET"
            else "company_manage"
        )

        return filter_queryset_by_permission(
            Company.objects.all(),
            self.request.user,
            permission,
            company_field="id",
        ).order_by("name")

    def perform_create(self, serializer):
        # Creating a new company is a global operation.
        if not has_global_permission(
            self.request.user,
            "company_manage",
        ):
            raise PermissionDenied(
                "Only users with global company-management access "
                "can create companies."
            )

        serializer.save()


class CompanyDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = CompanySerializer
    permission_classes = [HasModulePermission]

    permission_map = {
        "GET": "company_view",
        "PUT": "company_manage",
        "PATCH": "company_manage",
        "DELETE": "company_manage",
    }

    def get_queryset(self):
        permission = (
            "company_view"
            if self.request.method == "GET"
            else "company_manage"
        )

        return filter_queryset_by_permission(
            Company.objects.all(),
            self.request.user,
            permission,
            company_field="id",
        )


# =========================================================
# BRANCHES
# =========================================================

class BranchListCreateView(generics.ListCreateAPIView):
    serializer_class = BranchSerializer
    permission_classes = [HasModulePermission]

    permission_map = {
        "GET": "company_view",
        "POST": "company_manage",
    }

    def get_queryset(self):
        permission = (
            "company_view"
            if self.request.method == "GET"
            else "company_manage"
        )

        queryset = Branch.objects.select_related("company")

        queryset = filter_queryset_by_permission(
            queryset,
            self.request.user,
            permission,
            company_field="company_id",
        )

        company_id = self.request.query_params.get("company")

        if company_id:
            queryset = queryset.filter(company_id=company_id)

        return queryset.order_by("name")

    def perform_create(self, serializer):
        company = serializer.validated_data.get("company")

        if not company:
            raise PermissionDenied("A company must be selected.")

        require_company_access(
            self.request.user,
            "company_manage",
            company.id,
        )

        serializer.save()


class BranchDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = BranchSerializer
    permission_classes = [HasModulePermission]

    permission_map = {
        "GET": "company_view",
        "PUT": "company_manage",
        "PATCH": "company_manage",
        "DELETE": "company_manage",
    }

    def get_queryset(self):
        permission = (
            "company_view"
            if self.request.method == "GET"
            else "company_manage"
        )

        return filter_queryset_by_permission(
            Branch.objects.select_related("company"),
            self.request.user,
            permission,
            company_field="company_id",
        )

    def perform_update(self, serializer):
        company = serializer.validated_data.get(
            "company",
            self.get_object().company,
        )

        require_company_access(
            self.request.user,
            "company_manage",
            company.id,
        )

        serializer.save()


# =========================================================
# DEPARTMENTS
# =========================================================

class DepartmentListCreateView(generics.ListCreateAPIView):
    serializer_class = DepartmentSerializer
    permission_classes = [HasModulePermission]

    permission_map = {
        "GET": "department_view",
        "POST": "department_manage",
    }

    def get_queryset(self):
        permission = (
            "department_view"
            if self.request.method == "GET"
            else "department_manage"
        )

        queryset = Department.objects.select_related(
            "company",
            "manager",
        )

        queryset = filter_queryset_by_permission(
            queryset,
            self.request.user,
            permission,
            company_field="company_id",
        )

        company_id = self.request.query_params.get("company")
        manager_id = self.request.query_params.get("manager")

        if company_id:
            queryset = queryset.filter(company_id=company_id)

        if manager_id:
            queryset = queryset.filter(manager_id=manager_id)

        return queryset.order_by("name")

    def perform_create(self, serializer):
        company = serializer.validated_data.get("company")

        if not company:
            raise PermissionDenied("A company must be selected.")

        require_company_access(
            self.request.user,
            "department_manage",
            company.id,
        )

        serializer.save()


class DepartmentDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = DepartmentSerializer
    permission_classes = [HasModulePermission]

    permission_map = {
        "GET": "department_view",
        "PUT": "department_manage",
        "PATCH": "department_manage",
        "DELETE": "department_manage",
    }

    def get_queryset(self):
        permission = (
            "department_view"
            if self.request.method == "GET"
            else "department_manage"
        )

        return filter_queryset_by_permission(
            Department.objects.select_related("company", "manager"),
            self.request.user,
            permission,
            company_field="company_id",
        )

    def perform_update(self, serializer):
        company = serializer.validated_data.get(
            "company",
            self.get_object().company,
        )

        require_company_access(
            self.request.user,
            "department_manage",
            company.id,
        )

        serializer.save()


# =========================================================
# TEAMS
# =========================================================

class TeamListCreateView(generics.ListCreateAPIView):
    serializer_class = TeamSerializer
    permission_classes = [HasModulePermission]

    permission_map = {
        "GET": "department_view",
        "POST": "department_manage",
    }

    def get_queryset(self):
        permission = (
            "department_view"
            if self.request.method == "GET"
            else "department_manage"
        )

        queryset = Team.objects.select_related(
            "department",
            "department__company",
            "team_leader",
        )

        queryset = filter_queryset_by_permission(
            queryset,
            self.request.user,
            permission,
            company_field="department__company_id",
        )

        department_id = self.request.query_params.get("department")

        if department_id:
            queryset = queryset.filter(
                department_id=department_id
            )

        return queryset.order_by("name")

    def perform_create(self, serializer):
        department = serializer.validated_data.get("department")

        if not department:
            raise PermissionDenied("A department must be selected.")

        require_company_access(
            self.request.user,
            "department_manage",
            department.company_id,
        )

        serializer.save()


class TeamDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = TeamSerializer
    permission_classes = [HasModulePermission]

    permission_map = {
        "GET": "department_view",
        "PUT": "department_manage",
        "PATCH": "department_manage",
        "DELETE": "department_manage",
    }

    def get_queryset(self):
        permission = (
            "department_view"
            if self.request.method == "GET"
            else "department_manage"
        )

        return filter_queryset_by_permission(
            Team.objects.select_related(
                "department",
                "department__company",
                "team_leader",
            ),
            self.request.user,
            permission,
            company_field="department__company_id",
        )

    def perform_update(self, serializer):
        department = serializer.validated_data.get(
            "department",
            self.get_object().department,
        )

        require_company_access(
            self.request.user,
            "department_manage",
            department.company_id,
        )

        serializer.save()


# =========================================================
# POSITIONS
# =========================================================

class PositionListCreateView(generics.ListCreateAPIView):
    serializer_class = PositionSerializer
    permission_classes = [HasModulePermission]

    permission_map = {
        "GET": "department_view",
        "POST": "department_manage",
    }

    def get_queryset(self):
        permission = (
            "department_view"
            if self.request.method == "GET"
            else "department_manage"
        )

        queryset = Position.objects.select_related(
            "company",
            "department",
        )

        queryset = filter_queryset_by_permission(
            queryset,
            self.request.user,
            permission,
            company_field="company_id",
        )

        company_id = self.request.query_params.get("company")
        department_id = self.request.query_params.get("department")

        if company_id:
            queryset = queryset.filter(company_id=company_id)

        if department_id:
            queryset = queryset.filter(department_id=department_id)

        return queryset.order_by("title")

    def perform_create(self, serializer):
        company = serializer.validated_data.get("company")

        if not company:
            raise PermissionDenied("A company must be selected.")

        require_company_access(
            self.request.user,
            "department_manage",
            company.id,
        )

        serializer.save()


class PositionDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = PositionSerializer
    permission_classes = [HasModulePermission]

    permission_map = {
        "GET": "department_view",
        "PUT": "department_manage",
        "PATCH": "department_manage",
        "DELETE": "department_manage",
    }

    def get_queryset(self):
        permission = (
            "department_view"
            if self.request.method == "GET"
            else "department_manage"
        )

        return filter_queryset_by_permission(
            Position.objects.select_related("company", "department"),
            self.request.user,
            permission,
            company_field="company_id",
        )

    def perform_update(self, serializer):
        company = serializer.validated_data.get(
            "company",
            self.get_object().company,
        )

        require_company_access(
            self.request.user,
            "department_manage",
            company.id,
        )

        serializer.save()
