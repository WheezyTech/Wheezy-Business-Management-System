
from django.contrib.auth import get_user_model
from django.db.models import Q
from django.shortcuts import get_object_or_404

from rest_framework import generics, status
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from rest_framework_simplejwt.views import TokenObtainPairView
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import TokenError

from accounts.models import Role, UserRole, RolePermission
from accounts.serializers import (
    WBMSLoginSerializer,
    UserProfileSerializer,
    AdminUserCreateSerializer,
    AdminUserSerializer,
    RoleSerializer,
    UserRoleAssignmentSerializer,
)

from accounts.permissions.rbac import (
    HasModulePermission,
    filter_queryset_by_permission,
    get_permission_company_scope,
    user_can_access_company,
)
from hr.models import Employee


User = get_user_model()


# =========================================================
# SHARED SECURITY HELPERS
# =========================================================

def get_users_in_permission_scope(user, permission):
    """
    Return users who belong to companies the requesting user
    is authorized to access.

    Global permission assignments allow access to all users.
    """
    has_global_scope, company_ids = get_permission_company_scope(
        user,
        permission,
    )

    queryset = User.objects.all()

    if has_global_scope:
        return queryset

    if not company_ids:
        return queryset.none()

    employee_user_ids = Employee.objects.filter(
        company_id__in=company_ids,
        user__isnull=False,
    ).values_list("user_id", flat=True)

    return queryset.filter(
        Q(role_assignments__company_id__in=company_ids)
        | Q(id__in=employee_user_ids)
    ).distinct()


def validate_target_user_company_membership(target_user, company):
    """
    A company administrator may only assign roles to a user
    who already belongs to that company.
    """
    if Employee.objects.filter(
        user=target_user,
        company=company,
    ).exists():
        return

    if UserRole.objects.filter(
        user=target_user,
        company=company,
    ).exists():
        return

    raise PermissionDenied(
        "This user is not registered as a member of the selected company. "
        "Link the user to the company before assigning a role."
    )


def reject_privilege_changes(request, serializer):
    """
    Ordinary administrators cannot grant Django staff or
    superuser privileges through account serializers.
    """
    if request.user.is_superuser:
        return

    protected_fields = ("is_staff", "is_superuser")

    for field in protected_fields:
        if field in request.data:
            raise PermissionDenied(
                f"Only a Django superuser can change {field}."
            )

    for field in protected_fields:
        if field in serializer.fields:
            serializer.fields[field].read_only = True


def validate_role_assignment_authority(
    requesting_user,
    role,
    company,
):
    """
    Prevent role escalation.

    The target role cannot contain permissions that the
    requesting user does not possess in the target company.
    """
    if requesting_user.is_superuser:
        return

    if role.code == "SUPER_ADMIN":
        raise PermissionDenied(
            "Only a Django superuser can assign SUPER_ADMIN."
        )

    if company is None:
        raise PermissionDenied(
            "Only a Django superuser can assign global roles."
        )

    if not user_can_access_company(
        requesting_user,
        "role_manage",
        company.id,
    ):
        raise PermissionDenied(
            "You cannot manage roles for this company."
        )

    caller_roles = UserRole.objects.filter(
        user=requesting_user,
        role__is_active=True,
    ).filter(
        Q(company__isnull=True) | Q(company_id=company.id)
    ).values_list("role_id", flat=True)

    caller_permissions = set(
        RolePermission.objects.filter(
            role_id__in=caller_roles
        ).values_list(
            "permission__codename",
            flat=True,
        )
    )

    target_permissions = set(
        RolePermission.objects.filter(
            role=role
        ).values_list(
            "permission__codename",
            flat=True,
        )
    )

    if not target_permissions.issubset(caller_permissions):
        raise PermissionDenied(
            "You cannot assign a role containing permissions "
            "that you do not possess."
        )


# =========================================================
# AUTHENTICATION
# =========================================================

class WBMSLoginView(TokenObtainPairView):
    serializer_class = WBMSLoginSerializer
    permission_classes = [AllowAny]


class UserProfileView(generics.RetrieveAPIView):
    serializer_class = UserProfileSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        return self.request.user


class WBMSLogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        refresh_token = request.data.get("refresh")

        if not refresh_token:
            return Response(
                {"detail": "Refresh token is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            token = RefreshToken(refresh_token)
            token.blacklist()

            return Response(
                {"detail": "Successfully logged out."},
                status=status.HTTP_200_OK,
            )

        except TokenError:
            return Response(
                {"detail": "Invalid or expired refresh token."},
                status=status.HTTP_400_BAD_REQUEST,
            )


# =========================================================
# USER MANAGEMENT
# =========================================================

class UserListCreateView(generics.ListCreateAPIView):
    permission_classes = [HasModulePermission]

    permission_map = {
        "GET": "user_view",
        "POST": "user_manage",
    }

    def get_queryset(self):
        permission = (
            "user_view"
            if self.request.method == "GET"
            else "user_manage"
        )

        queryset = get_users_in_permission_scope(
            self.request.user,
            permission,
        )

        return queryset.order_by("-date_joined")

    def get_serializer_class(self):
        if self.request.method == "POST":
            return AdminUserCreateSerializer

        return AdminUserSerializer

    def get_serializer(self, *args, **kwargs):
        serializer = super().get_serializer(*args, **kwargs)

        reject_privilege_changes(
            self.request,
            serializer,
        )

        return serializer


class UserDetailView(generics.RetrieveUpdateAPIView):
    permission_classes = [HasModulePermission]

    permission_map = {
        "GET": "user_view",
        "PUT": "user_manage",
        "PATCH": "user_manage",
    }

    serializer_class = AdminUserSerializer

    def get_queryset(self):
        permission = (
            "user_view"
            if self.request.method == "GET"
            else "user_manage"
        )

        return get_users_in_permission_scope(
            self.request.user,
            permission,
        )

    def get_serializer(self, *args, **kwargs):
        serializer = super().get_serializer(*args, **kwargs)

        reject_privilege_changes(
            self.request,
            serializer,
        )

        return serializer


# =========================================================
# ROLE MANAGEMENT
# =========================================================

class RoleListView(generics.ListAPIView):
    permission_classes = [HasModulePermission]
    permission_map = {
        "GET": "role_view",
    }

    serializer_class = RoleSerializer

    def get_queryset(self):
        queryset = Role.objects.filter(
            is_active=True
        ).order_by("name")

        # Hide the highest-privilege role from ordinary users.
        if not self.request.user.is_superuser:
            queryset = queryset.exclude(code="SUPER_ADMIN")

        return queryset


# =========================================================
# USER ROLE ASSIGNMENTS
# =========================================================

class UserRoleAssignmentListCreateView(
    generics.ListCreateAPIView
):
    permission_classes = [HasModulePermission]

    permission_map = {
        "GET": "role_view",
        "POST": "role_manage",
    }

    serializer_class = UserRoleAssignmentSerializer

    def get_managed_user(self):
        user_permission = (
            "role_view"
            if self.request.method == "GET"
            else "role_manage"
        )

        users = get_users_in_permission_scope(
            self.request.user,
            user_permission,
        )

        # For a new user with no company assignment, a company
        # administrator may assign their first company role.
        if self.request.method == "POST":
            target = get_object_or_404(
                User,
                pk=self.kwargs["user_id"],
            )
            return target

        return get_object_or_404(
            users,
            pk=self.kwargs["user_id"],
        )

    def get_queryset(self):
        managed_user = self.get_managed_user()

        permission = (
            "role_view"
            if self.request.method == "GET"
            else "role_manage"
        )

        queryset = UserRole.objects.filter(
            user=managed_user
        ).select_related(
            "role",
            "company",
            "user",
            "assigned_by",
        )

        return filter_queryset_by_permission(
            queryset,
            self.request.user,
            permission,
            company_field="company_id",
        )

    def get_serializer_context(self):
        context = super().get_serializer_context()

        context["managed_user"] = self.get_managed_user()

        return context

    def perform_create(self, serializer):
        managed_user = self.get_managed_user()

        role = serializer.validated_data.get("role")
        company = serializer.validated_data.get("company")

        if not role:
            raise ValidationError(
                {"role": "A role must be selected."}
            )

        validate_role_assignment_authority(
            self.request.user,
            role,
            company,
        )

        if not self.request.user.is_superuser:
            validate_target_user_company_membership(
                managed_user,
                company,
            )

        # The serializer already sets user and assigned_by.
        serializer.save()


class UserRoleAssignmentDeleteView(generics.DestroyAPIView):
    permission_classes = [HasModulePermission]

    permission_map = {
        "DELETE": "role_manage",
    }

    queryset = UserRole.objects.select_related(
        "user",
        "role",
        "company",
    )

    def get_queryset(self):
        return filter_queryset_by_permission(
            self.queryset,
            self.request.user,
            "role_manage",
            company_field="company_id",
        )

    def perform_destroy(self, instance):
        if (
            instance.role.code == "SUPER_ADMIN"
            and not self.request.user.is_superuser
        ):
            raise PermissionDenied(
                "Only a Django superuser can remove a SUPER_ADMIN assignment."
            )

        if instance.company_id is None and not self.request.user.is_superuser:
            raise PermissionDenied(
                "Only a Django superuser can remove a global role assignment."
            )

        instance.delete()
