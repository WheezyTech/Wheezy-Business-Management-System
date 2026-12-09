
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.db import models
from django.db.models import Count, Exists, OuterRef
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import generics, status
from rest_framework.exceptions import ValidationError as DRFValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.parsers import MultiPartParser, FormParser

from .services.imports import import_bank_statement_csv

from accounts.permissions.rbac import (
    HasModulePermission,
    filter_queryset_by_permission,
    user_can_access_company,
)

from .models import (
    BankAccount,
    BankStatement,
    BankStatementLine,
    BankReconciliation,
    BankTransactionMatch,
    ReconciliationAdjustment,
)
from .serializers import (
    BankAccountSerializer,
    BankStatementSerializer,
    BankStatementLineSerializer,
    BankReconciliationSerializer,
    BankTransactionMatchSerializer,
    ReconciliationAdjustmentSerializer,
    ReconciliationAdjustmentCreateSerializer,
    BankMatchingCandidateSerializer,
)
from .services.reconciliation import (
    create_reconciliation,
    match_statement_line,
    unmatch_statement_line,
    recalculate_reconciliation,
    complete_reconciliation,
)
from .services.adjustments import (
    create_reconciliation_adjustment,
    delete_reconciliation_adjustment,
)
from finance.models import JournalLine


def run_banking_service(service, *args, **kwargs):
    try:
        return service(*args, **kwargs)
    except DjangoValidationError as exc:
        detail = getattr(exc, "message_dict", None) or exc.messages
        raise DRFValidationError(detail)


class BankingPermissionMixin:
    permission_map = {}

    def get_permissions(self):
        permission_code = self.permission_map.get(
            self.request.method,
            self.permission_map.get("DEFAULT"),
        )
        self.required_permission = permission_code
        return [IsAuthenticated(), HasModulePermission()]

    def scope_queryset(self, queryset, permission_code, company_field):
        return filter_queryset_by_permission(
            queryset,
            self.request.user,
            permission_code,
            company_field=company_field,
        )

    def check_company(self, company_id, permission_code):
        if not user_can_access_company(
            self.request.user,
            permission_code,
            company_id,
        ):
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied(
                "You do not have permission to access this company's banking records."
            )


class BankAccountListCreateView(BankingPermissionMixin, generics.ListCreateAPIView):
    serializer_class = BankAccountSerializer
    permission_map = {
        "GET": "bank_account_view",
        "POST": "bank_account_manage",
    }

    def get_queryset(self):
        permission = self.permission_map[self.request.method]
        queryset = self.scope_queryset(
            BankAccount.objects.select_related("company", "ledger_account"),
            permission,
            "company_id",
        )
        company_id = self.request.query_params.get("company_id")
        if company_id:
            queryset = queryset.filter(company_id=company_id)
        return queryset

    def perform_create(self, serializer):
        company = serializer.validated_data["company"]
        self.check_company(company.id, "bank_account_manage")
        serializer.save()


class BankAccountDetailView(BankingPermissionMixin, generics.RetrieveUpdateDestroyAPIView):
    serializer_class = BankAccountSerializer
    permission_map = {
        "GET": "bank_account_view",
        "PUT": "bank_account_manage",
        "PATCH": "bank_account_manage",
        "DELETE": "bank_account_manage",
    }

    def get_queryset(self):
        permission = self.permission_map[self.request.method]
        return self.scope_queryset(
            BankAccount.objects.select_related("company", "ledger_account"),
            permission,
            "company_id",
        )

    def perform_destroy(self, instance):
        if instance.statements.exists():
            from rest_framework.exceptions import ValidationError
            raise ValidationError(
                "This bank account has statements and cannot be deleted. Deactivate it instead."
            )
        instance.delete()


class BankStatementListCreateView(BankingPermissionMixin, generics.ListCreateAPIView):
    serializer_class = BankStatementSerializer
    permission_map = {
        "GET": "bank_statement_view",
        "POST": "bank_statement_manage",
    }

    def get_queryset(self):
        permission = self.permission_map[self.request.method]
        queryset = self.scope_queryset(
            BankStatement.objects.select_related("bank_account"),
            permission,
            "bank_account__company_id",
        )
        company_id = self.request.query_params.get("company_id")
        if company_id:
            queryset = queryset.filter(
                bank_account__company_id=company_id,
            )
        return queryset

    def perform_create(self, serializer):
        bank_account = serializer.validated_data["bank_account"]
        self.check_company(bank_account.company_id, "bank_statement_manage")
        serializer.save(imported_by=self.request.user)


class BankStatementDetailView(BankingPermissionMixin, generics.RetrieveUpdateDestroyAPIView):
    serializer_class = BankStatementSerializer
    permission_map = {
        "GET": "bank_statement_view",
        "PUT": "bank_statement_manage",
        "PATCH": "bank_statement_manage",
        "DELETE": "bank_statement_manage",
    }

    def get_queryset(self):
        permission = self.permission_map[self.request.method]
        queryset = self.scope_queryset(
            BankStatement.objects.select_related("bank_account"),
            permission,
            "bank_account__company_id",
        )
        company_id = self.request.query_params.get("company_id")
        if company_id:
            queryset = queryset.filter(
                bank_account__company_id=company_id,
            )
        return queryset

    def perform_destroy(self, instance):
        if instance.status != BankStatement.Status.DRAFT:
            from rest_framework.exceptions import ValidationError
            raise ValidationError("Only draft statements can be deleted.")

        if instance.lines.exists():
            from rest_framework.exceptions import ValidationError
            raise ValidationError(
                "Delete the statement's transactions before deleting the statement."
            )

        instance.delete()


class BankStatementLineListCreateView(
    BankingPermissionMixin,
    generics.ListCreateAPIView,
):
    serializer_class = BankStatementLineSerializer
    permission_map = {
        "GET": "bank_statement_view",
        "POST": "bank_statement_manage",
    }

    def get_queryset(self):
        permission = self.permission_map[self.request.method]
        queryset = BankStatementLine.objects.select_related(
            "statement",
            "statement__bank_account",
        ).filter(statement_id=self.kwargs["statement_id"])

        return self.scope_queryset(
            queryset,
            permission,
            "statement__bank_account__company_id",
        )

    def perform_create(self, serializer):
        statement = serializer.validated_data["statement"]

        if str(statement.id) != str(self.kwargs["statement_id"]):
            from rest_framework.exceptions import ValidationError
            raise ValidationError(
                "The transaction must belong to the statement in the URL."
            )

        self.check_company(
            statement.bank_account.company_id,
            "bank_statement_manage",
        )
        serializer.save()


class BankStatementLineDetailView(
    BankingPermissionMixin,
    generics.RetrieveUpdateDestroyAPIView,
):
    serializer_class = BankStatementLineSerializer
    permission_map = {
        "GET": "bank_statement_view",
        "PUT": "bank_statement_manage",
        "PATCH": "bank_statement_manage",
        "DELETE": "bank_statement_manage",
    }

    def get_queryset(self):
        permission = self.permission_map[self.request.method]
        queryset = BankStatementLine.objects.select_related(
            "statement",
            "statement__bank_account",
        ).filter(statement_id=self.kwargs["statement_id"])

        return self.scope_queryset(
            queryset,
            permission,
            "statement__bank_account__company_id",
        )

    def perform_destroy(self, instance):
        if instance.is_matched:
            from rest_framework.exceptions import ValidationError
            raise ValidationError(
                "Unmatch this transaction before deleting it."
            )

        if instance.statement.status != BankStatement.Status.DRAFT:
            from rest_framework.exceptions import ValidationError
            raise ValidationError("Only draft statement transactions can be deleted.")

        instance.delete()


class BankReconciliationListView(BankingPermissionMixin, generics.ListAPIView):
    serializer_class = BankReconciliationSerializer
    permission_map = {
        "GET": "bank_reconciliation_view",
    }

    def get_queryset(self):
        queryset = BankReconciliation.objects.select_related(
            "statement",
            "statement__bank_account",
        ).annotate(
            total_statement_lines=models.Count("statement__lines"),
            matched_statement_lines=models.Count(
                "statement__lines__match",
            ),
        )

        return self.scope_queryset(
            queryset,
            "bank_reconciliation_view",
            "statement__bank_account__company_id",
        )


class CreateBankReconciliationView(BankingPermissionMixin, APIView):
    permission_map = {
        "POST": "bank_reconciliation_manage",
    }

    def post(self, request, statement_id):
        statement = get_object_or_404(
            BankStatement.objects.select_related("bank_account"),
            pk=statement_id,
        )

        self.check_company(
            statement.bank_account.company_id,
            "bank_reconciliation_manage",
        )

        reconciliation = run_banking_service(
            create_reconciliation,
            statement_id,
            request.user,
        )

        return Response(
            BankReconciliationSerializer(reconciliation).data,
            status=status.HTTP_201_CREATED,
        )


class RecalculateBankReconciliationView(BankingPermissionMixin, APIView):
    permission_map = {
        "POST": "bank_reconciliation_manage",
    }

    def post(self, request, reconciliation_id):
        reconciliation = get_object_or_404(
            BankReconciliation.objects.select_related(
                "statement__bank_account",
            ),
            pk=reconciliation_id,
        )

        self.check_company(
            reconciliation.statement.bank_account.company_id,
            "bank_reconciliation_manage",
        )

        result = run_banking_service(
            recalculate_reconciliation,
            reconciliation_id,
        )

        return Response(BankReconciliationSerializer(result).data)


class MatchBankTransactionView(BankingPermissionMixin, APIView):
    permission_map = {
        "POST": "bank_reconciliation_manage",
    }

    def post(self, request, statement_line_id):
        statement_line = get_object_or_404(
            BankStatementLine.objects.select_related(
                "statement__bank_account",
            ),
            pk=statement_line_id,
        )

        self.check_company(
            statement_line.statement.bank_account.company_id,
            "bank_reconciliation_manage",
        )

        serializer = BankTransactionMatchSerializer(
            data={
                "statement_line": statement_line.id,
                "journal_line": (
                    request.data.get("journal_line_id")
                    or request.data.get("journal_line")
                ),
                "notes": request.data.get("notes", ""),
            },
            context={"request": request},
        )
        serializer.is_valid(raise_exception=True)

        match = run_banking_service(
            match_statement_line,
            statement_line.id,
            serializer.validated_data["journal_line"].id,
            request.user,
        )

        return Response(
            BankTransactionMatchSerializer(match).data,
            status=status.HTTP_201_CREATED,
        )


class UnmatchBankTransactionView(BankingPermissionMixin, APIView):
    permission_map = {
        "POST": "bank_reconciliation_manage",
    }

    def post(self, request, statement_line_id):
        statement_line = get_object_or_404(
            BankStatementLine.objects.select_related(
                "statement__bank_account",
            ),
            pk=statement_line_id,
        )

        self.check_company(
            statement_line.statement.bank_account.company_id,
            "bank_reconciliation_manage",
        )

        run_banking_service(
            unmatch_statement_line,
            statement_line_id,
            request.user,
        )

        return Response(
            {"detail": "Bank transaction match removed successfully."}
        )


class BankMatchingCandidatesView(BankingPermissionMixin, APIView):
    permission_map = {
        "GET": "bank_reconciliation_view",
    }

    def get(self, request, statement_line_id):
        statement_line = get_object_or_404(
            BankStatementLine.objects.select_related(
                "statement__bank_account",
            ),
            pk=statement_line_id,
        )
        statement = statement_line.statement
        bank_account = statement.bank_account
        company_id = bank_account.company_id

        if not user_can_access_company(
            request.user,
            "bank_reconciliation_view",
            company_id,
        ):
            return Response(
                {"detail": "Access denied."},
                status=status.HTTP_403_FORBIDDEN,
            )

        if BankTransactionMatch.objects.filter(
            statement_line_id=statement_line.pk,
        ).exists():
            return Response(
                {"detail": "This statement line is already matched."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if statement_line.transaction_type == "CREDIT":
            amount_filter = {
                "debit": statement_line.amount,
                "credit": 0,
            }
        else:
            amount_filter = {
                "credit": statement_line.amount,
                "debit": 0,
            }

        already_matched = BankTransactionMatch.objects.filter(
            journal_line_id=OuterRef("pk"),
        )
        used_as_adjustment = ReconciliationAdjustment.objects.filter(
            journal_line_id=OuterRef("pk"),
        )
        candidates = (
            JournalLine.objects
            .filter(
                account_id=bank_account.ledger_account_id,
                entry__company_id=company_id,
                entry__status="POSTED",
                entry__entry_date__lte=statement.end_date,
                **amount_filter,
            )
            .annotate(
                is_already_matched=Exists(already_matched),
                is_used_as_adjustment=Exists(used_as_adjustment),
            )
            .filter(
                is_already_matched=False,
                is_used_as_adjustment=False,
            )
            .select_related("entry")
            .order_by("-entry__entry_date", "-entry__created_at")
        )

        return Response(
            BankMatchingCandidateSerializer(
                candidates,
                many=True,
            ).data
        )


class CompleteBankReconciliationView(BankingPermissionMixin, APIView):
    permission_map = {
        "POST": "bank_reconciliation_complete",
    }

    def post(self, request, reconciliation_id):
        reconciliation = get_object_or_404(
            BankReconciliation.objects.select_related(
                "statement__bank_account",
            ),
            pk=reconciliation_id,
        )

        self.check_company(
            reconciliation.statement.bank_account.company_id,
            "bank_reconciliation_complete",
        )

        result = run_banking_service(
            complete_reconciliation,
            reconciliation_id,
            request.user,
        )

        return Response(BankReconciliationSerializer(result).data)


class ReconciliationAdjustmentListCreateView(
    BankingPermissionMixin,
    generics.ListCreateAPIView,
):
    permission_map = {
        "GET": "bank_reconciliation_view",
        "POST": "bank_reconciliation_manage",
    }

    def get_reconciliation(self):
        queryset = BankReconciliation.objects.select_related(
            "statement__bank_account",
        ).filter(pk=self.kwargs["reconciliation_id"])
        queryset = self.scope_queryset(
            queryset,
            self.get_permission_code(),
            "statement__bank_account__company_id",
        )
        return get_object_or_404(
            queryset,
            pk=self.kwargs["reconciliation_id"],
        )

    def get_queryset(self):
        reconciliation = self.get_reconciliation()
        return ReconciliationAdjustment.objects.select_related(
            "reconciliation",
            "journal_line",
            "journal_entry",
            "counter_account",
            "created_by",
        ).filter(reconciliation=reconciliation)

    def get_serializer_class(self):
        if self.request.method == "POST":
            return ReconciliationAdjustmentCreateSerializer
        return ReconciliationAdjustmentSerializer

    def post(self, request, reconciliation_id):
        reconciliation = self.get_reconciliation()
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        adjustment = run_banking_service(
            create_reconciliation_adjustment,
            reconciliation_id=reconciliation.pk,
            user=request.user,
            **serializer.validated_data,
        )

        return Response(
            ReconciliationAdjustmentSerializer(adjustment).data,
            status=status.HTTP_201_CREATED,
        )


class ReconciliationAdjustmentDeleteView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request, adjustment_id):
        adjustment = (
            ReconciliationAdjustment.objects
            .select_related(
                "reconciliation__statement__bank_account",
            )
            .filter(pk=adjustment_id)
            .first()
        )
        if not adjustment:
            return Response(
                {"detail": "Adjustment not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        company_id = (
            adjustment.reconciliation.statement
            .bank_account.company_id
        )
        if not user_can_access_company(
            request.user,
            "bank_reconciliation_manage",
            company_id,
        ):
            return Response(
                {"detail": "Access denied."},
                status=status.HTTP_403_FORBIDDEN,
            )

        run_banking_service(
            delete_reconciliation_adjustment,
            adjustment_id=adjustment.pk,
            user=request.user,
        )
        return Response(status=status.HTTP_204_NO_CONTENT)


class ImportBankStatementCSVView(BankingPermissionMixin, APIView):
    parser_classes = [MultiPartParser, FormParser]

    permission_map = {
        "POST": "bank_statement_manage",
    }

    def post(self, request, statement_id):
        statement = get_object_or_404(
            BankStatement.objects.select_related("bank_account"),
            pk=statement_id,
        )

        self.check_company(
            statement.bank_account.company_id,
            "bank_statement_manage",
        )

        uploaded_file = request.FILES.get("file")

        if not uploaded_file:
            from rest_framework.exceptions import ValidationError
            raise ValidationError({"file": "Upload a CSV file."})

        if not uploaded_file.name.lower().endswith(".csv"):
            from rest_framework.exceptions import ValidationError
            raise ValidationError({"file": "Only CSV files are supported."})

        if uploaded_file.size > 5 * 1024 * 1024:
            from rest_framework.exceptions import ValidationError
            raise ValidationError(
                {"file": "The CSV file cannot exceed 5 MB."}
            )

        result = run_banking_service(
            import_bank_statement_csv,
            statement_id,
            uploaded_file,
            request.user,
        )

        return Response(result, status=status.HTTP_201_CREATED)
