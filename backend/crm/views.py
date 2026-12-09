
import copy

from django.shortcuts import get_object_or_404
from django.core.exceptions import ValidationError as DjangoValidationError

from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError, PermissionDenied
from rest_framework.response import Response

from accounts.permissions.rbac import (
    filter_queryset_by_permission,
    user_can_access_company,
)

from .models import (
    CRMAccount,
    Lead,
    CRMContact,
    Opportunity,
    CRMActivity,
    CRMFollowUp,
)
from .serializers import (
    CRMAccountSerializer,
    LeadSerializer,
    CRMContactSerializer,
    OpportunitySerializer,
    CRMActivitySerializer,
    CRMFollowUpSerializer,
)
from .services import (
    convert_lead_to_account,
    change_lead_status,
    change_opportunity_stage,
    complete_follow_up,
    cancel_follow_up,
    create_crm_activity,
    log_crm_action,
)


def require_company_permission(user, permission, company_id):
    if not company_id or not user_can_access_company(
        user, permission, company_id
    ):
        raise PermissionDenied(
            "You do not have permission to access this company's CRM records."
        )


def raise_drf_validation_error(exc):
    if hasattr(exc, "message_dict"):
        raise ValidationError(exc.message_dict)
    raise ValidationError(exc.messages)


def run_crm_service(service, *args, **kwargs):
    try:
        return service(*args, **kwargs)
    except DjangoValidationError as exc:
        raise_drf_validation_error(exc)


class CRMBaseViewSet(viewsets.ModelViewSet):
    company_permission = None
    view_permission = None

    def get_company_id_from_request(self):
        return (
            self.request.query_params.get("company_id")
            or self.request.data.get("company_id")
        )

    def get_queryset(self):
        queryset = super().get_queryset()

        if self.view_permission:
            queryset = filter_queryset_by_permission(
                queryset,
                self.request.user,
                self.view_permission,
                company_field="company_id",
            )

        company_id = self.request.query_params.get("company_id")
        if company_id:
            queryset = queryset.filter(company_id=company_id)

        return queryset

    def get_create_defaults(self):
        return {}

    def perform_create(self, serializer):
        company_id = self.get_company_id_from_request()

        require_company_permission(
            self.request.user,
            self.company_permission,
            company_id,
        )

        from organizations.models import Company

        company = get_object_or_404(Company, pk=company_id)
        create_defaults = {
            "company": company,
            **self.get_create_defaults(),
        }
        candidate = serializer.Meta.model(
            **serializer.validated_data,
            **create_defaults,
        )

        try:
            candidate.full_clean()
        except DjangoValidationError as exc:
            raise_drf_validation_error(exc)

        instance = serializer.save(**create_defaults)
        log_crm_action(
            user=self.request.user,
            action="CREATE",
            company=company,
            description=f"Created {instance.__class__.__name__} {instance}.",
            obj=instance,
        )

    def perform_update(self, serializer):
        instance = self.get_object()

        require_company_permission(
            self.request.user,
            self.company_permission,
            instance.company_id,
        )

        candidate = copy.copy(instance)
        for field, value in serializer.validated_data.items():
            setattr(candidate, field, value)

        try:
            candidate.full_clean()
        except DjangoValidationError as exc:
            raise_drf_validation_error(exc)

        instance = serializer.save()
        log_crm_action(
            user=self.request.user,
            action="UPDATE",
            company=instance.company,
            description=f"Updated {instance.__class__.__name__} {instance}.",
            obj=instance,
        )

    def perform_destroy(self, instance):
        require_company_permission(
            self.request.user,
            self.company_permission,
            instance.company_id,
        )
        log_crm_action(
            user=self.request.user,
            action="DELETE",
            company=instance.company,
            description=f"Deleted {instance.__class__.__name__} {instance}.",
            obj=instance,
        )
        instance.delete()


class CRMAccountViewSet(CRMBaseViewSet):
    from rest_framework.permissions import IsAuthenticated
    from accounts.permissions.rbac import HasModulePermission

    permission_classes = [IsAuthenticated, HasModulePermission]
    permission_map = {
        "GET": "crm_account_view",
        "POST": "crm_account_manage",
        "PUT": "crm_account_manage",
        "PATCH": "crm_account_manage",
        "DELETE": "crm_account_manage",
    }

    queryset = CRMAccount.objects.select_related("company", "owner").all()
    serializer_class = CRMAccountSerializer
    company_permission = "crm_account_manage"
    view_permission = "crm_account_view"


class LeadViewSet(CRMBaseViewSet):
    from rest_framework.permissions import IsAuthenticated
    from accounts.permissions.rbac import HasModulePermission

    permission_classes = [IsAuthenticated, HasModulePermission]
    permission_map = {
        "GET": "crm_lead_view",
        "POST": "crm_lead_manage",
        "PUT": "crm_lead_manage",
        "PATCH": "crm_lead_manage",
        "DELETE": "crm_lead_manage",
    }

    queryset = Lead.objects.select_related(
        "company", "assigned_to", "converted_account"
    ).all()
    serializer_class = LeadSerializer
    company_permission = "crm_lead_manage"
    view_permission = "crm_lead_view"

    @action(detail=True, methods=["post"], url_path="change-status")
    def change_status(self, request, pk=None):
        lead = self.get_object()
        require_company_permission(
            request.user,
            "crm_lead_manage",
            lead.company_id,
        )
        updated = run_crm_service(
            change_lead_status,
            lead.pk,
            request.data.get("status"),
            request.user,
        )
        return Response(self.get_serializer(updated).data)

    @action(detail=True, methods=["post"], url_path="convert")
    def convert(self, request, pk=None):
        lead = self.get_object()

        require_company_permission(
            request.user, "crm_lead_convert", lead.company_id
        )

        account_type = request.data.get(
            "account_type", CRMAccount.AccountType.CUSTOMER
        )

        account = run_crm_service(
            convert_lead_to_account,
            lead.pk,
            request.user,
            account_type=account_type,
        )

        return Response(
            CRMAccountSerializer(account).data,
            status=status.HTTP_201_CREATED,
        )


class CRMContactViewSet(CRMBaseViewSet):
    from rest_framework.permissions import IsAuthenticated
    from accounts.permissions.rbac import HasModulePermission

    permission_classes = [IsAuthenticated, HasModulePermission]
    permission_map = {
        "GET": "crm_contact_view",
        "POST": "crm_contact_manage",
        "PUT": "crm_contact_manage",
        "PATCH": "crm_contact_manage",
        "DELETE": "crm_contact_manage",
    }

    queryset = CRMContact.objects.select_related(
        "company", "account", "lead"
    ).all()
    serializer_class = CRMContactSerializer
    company_permission = "crm_contact_manage"
    view_permission = "crm_contact_view"


class OpportunityViewSet(CRMBaseViewSet):
    from rest_framework.permissions import IsAuthenticated
    from accounts.permissions.rbac import HasModulePermission

    permission_classes = [IsAuthenticated, HasModulePermission]
    permission_map = {
        "GET": "crm_opportunity_view",
        "POST": "crm_opportunity_manage",
        "PUT": "crm_opportunity_manage",
        "PATCH": "crm_opportunity_manage",
        "DELETE": "crm_opportunity_manage",
    }

    queryset = Opportunity.objects.select_related(
        "company", "account", "primary_contact", "assigned_to"
    ).all()
    serializer_class = OpportunitySerializer
    company_permission = "crm_opportunity_manage"
    view_permission = "crm_opportunity_view"

    @action(detail=True, methods=["post"], url_path="change-stage")
    def change_stage(self, request, pk=None):
        opportunity = self.get_object()

        require_company_permission(
            request.user,
            "crm_opportunity_manage",
            opportunity.company_id,
        )

        new_stage = request.data.get("stage")
        lost_reason = request.data.get("lost_reason", "")

        updated = run_crm_service(
            change_opportunity_stage,
            opportunity.pk,
            new_stage,
            request.user,
            lost_reason=lost_reason,
        )

        return Response(self.get_serializer(updated).data)


class CRMActivityViewSet(CRMBaseViewSet):
    from rest_framework.permissions import IsAuthenticated
    from accounts.permissions.rbac import HasModulePermission

    permission_classes = [IsAuthenticated, HasModulePermission]
    permission_map = {
        "GET": "crm_activity_view",
        "POST": "crm_activity_manage",
        "PUT": "crm_activity_manage",
        "PATCH": "crm_activity_manage",
        "DELETE": "crm_activity_manage",
    }

    queryset = CRMActivity.objects.select_related(
        "company", "lead", "account", "contact", "opportunity", "created_by"
    ).all()
    serializer_class = CRMActivitySerializer
    company_permission = "crm_activity_manage"
    view_permission = "crm_activity_view"

    def perform_create(self, serializer):
        company_id = self.get_company_id_from_request()

        require_company_permission(
            self.request.user,
            "crm_activity_manage",
            company_id,
        )

        from organizations.models import Company

        company = get_object_or_404(Company, pk=company_id)
        candidate = CRMActivity(
            **serializer.validated_data,
            company=company,
            created_by=self.request.user,
        )

        try:
            candidate.full_clean()
        except DjangoValidationError as exc:
            raise_drf_validation_error(exc)

        instance = serializer.save(
            company=company,
            created_by=self.request.user,
        )
        log_crm_action(
            user=self.request.user,
            action="CREATE",
            company=company,
            description=f"Created {instance.__class__.__name__} {instance}.",
            obj=instance,
        )


class CRMFollowUpViewSet(CRMBaseViewSet):
    from rest_framework.permissions import IsAuthenticated
    from accounts.permissions.rbac import HasModulePermission

    permission_classes = [IsAuthenticated, HasModulePermission]
    permission_map = {
        "GET": "crm_followup_view",
        "POST": "crm_followup_manage",
        "PUT": "crm_followup_manage",
        "PATCH": "crm_followup_manage",
        "DELETE": "crm_followup_manage",
    }

    queryset = CRMFollowUp.objects.select_related(
        "company", "lead", "account", "opportunity",
        "assigned_to", "completed_by",
    ).all()
    serializer_class = CRMFollowUpSerializer
    company_permission = "crm_followup_manage"
    view_permission = "crm_followup_view"

    @action(detail=True, methods=["post"], url_path="complete")
    def complete(self, request, pk=None):
        follow_up = self.get_object()

        require_company_permission(
            request.user,
            "crm_followup_manage",
            follow_up.company_id,
        )

        updated = run_crm_service(
            complete_follow_up,
            follow_up.pk,
            request.user,
        )

        return Response(self.get_serializer(updated).data)

    @action(detail=True, methods=["post"], url_path="cancel")
    def cancel(self, request, pk=None):
        follow_up = self.get_object()

        require_company_permission(
            request.user,
            "crm_followup_manage",
            follow_up.company_id,
        )

        updated = run_crm_service(
            cancel_follow_up,
            follow_up.pk,
            request.user,
        )

        return Response(self.get_serializer(updated).data)
