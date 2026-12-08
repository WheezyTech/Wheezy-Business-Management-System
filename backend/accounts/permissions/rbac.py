
from django.db.models import Q
from rest_framework.permissions import BasePermission


def get_permission_company_scope(user, permission_codename):
    """
    Return the companies in which the user holds a role
    granting the specified permission.

    A global assignment grants global scope.
    A company assignment grants access only to that company.
    """

    if user.is_superuser:
        return True, []

    assignments = user.role_assignments.filter(
        role__is_active=True,
        role__role_permissions__permission__codename=permission_codename,
    )

    has_global_scope = assignments.filter(
        company__isnull=True
    ).exists()

    company_ids = list(
        assignments.filter(
            company__isnull=False
        ).values_list(
            "company_id",
            flat=True,
        ).distinct()
    )

    return has_global_scope, company_ids


def filter_queryset_by_permission(
    queryset,
    user,
    permission_codename,
    company_field="company_id",
):
    """
    Restrict a queryset to companies where the user has
    the permission being used.

    company_field supports relationship paths, for example:
    employee__company_id
    """

    if user.is_superuser:
        return queryset

    has_global_scope, company_ids = get_permission_company_scope(
        user,
        permission_codename,
    )

    if has_global_scope:
        return queryset

    if not company_ids:
        return queryset.none()

    return queryset.filter(
        **{f"{company_field}__in": company_ids}
    )


class HasModulePermission(BasePermission):
    """
    Enforce WBMS permissions.

    Views define:
        permission_map = {
            "GET": "employee_view",
            "POST": "employee_manage",
            "PUT": "employee_manage",
            "PATCH": "employee_manage",
            "DELETE": "employee_manage",
        }

    Alternatively, they can define required_permission.
    """

    message = "You do not have permission to perform this action."

    def has_permission(self, request, view):

        user = request.user

        if not user or not user.is_authenticated:
            return False

        if not user.is_active:
            return False

        # Only an actual Django superuser gets the emergency bypass.
        if user.is_superuser:
            return True

        permission_map = getattr(view, "permission_map", {})

        method = request.method.upper()

        if method == "HEAD":
            method = "GET"

        if method == "OPTIONS":
            method = "GET"

        required_permission = (
            permission_map.get(method)
            or getattr(view, "required_permission", None)
        )

        # Fail closed when no permission is configured.
        if not required_permission:
            return False

        assignments = user.role_assignments.filter(
            role__is_active=True,
            role__role_permissions__permission__codename=required_permission,
        )

        # Only use a company identifier supplied by a view's
        # server-side resolution method, never a query parameter.
        get_company_id = getattr(
            view,
            "get_permission_company_id",
            None,
        )

        company_id = (
            get_company_id()
            if callable(get_company_id)
            else None
        )

        if company_id:
            assignments = assignments.filter(
                Q(company__isnull=True)
                | Q(company_id=company_id)
            )

        return assignments.exists()


def user_can_access_company(user, permission_codename, company_id):
    """
    Check whether a user has a permission within a specific company.
    Global role assignments apply to all companies.
    """
    if not user or not user.is_authenticated or not user.is_active:
        return False

    if user.is_superuser:
        return True

    if not company_id:
        return False

    return user.role_assignments.filter(
        role__is_active=True,
        role__role_permissions__permission__codename=permission_codename,
    ).filter(
        Q(company__isnull=True) | Q(company_id=company_id)
    ).exists()
