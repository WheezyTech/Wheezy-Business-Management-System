
from datetime import date

from django.shortcuts import get_object_or_404
from django.core.exceptions import ValidationError as DjangoValidationError

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.exceptions import (
    ValidationError as DRFValidationError,
    PermissionDenied,
)

from organizations.models import Company
from accounts.permissions.rbac import user_can_access_company

from finance.services.reports import (
    trial_balance,
    general_ledger,
    profit_and_loss,
    balance_sheet,
    cash_bank_movement,
)


def report_context(request):
    company_id = request.query_params.get("company_id")

    if not company_id:
        raise DRFValidationError({
            "company_id": "This query parameter is required."
        })

    company = get_object_or_404(Company, pk=company_id)

    if not user_can_access_company(
        request.user,
        "finance_report_view",
        company.pk,
    ):
        raise PermissionDenied("You cannot view reports for this company.")

    return company


def parse_report_date(value, field_name):
    if not value:
        raise DRFValidationError({
            field_name: "This date parameter is required."
        })

    try:
        return date.fromisoformat(value)
    except (TypeError, ValueError):
        raise DRFValidationError({
            field_name: "Use YYYY-MM-DD date format."
        })


def report_response(callback, *args):
    try:
        return Response(callback(*args))
    except DjangoValidationError as exc:
        detail = getattr(exc, "message_dict", None) or exc.messages
        raise DRFValidationError(detail)


class TrialBalanceReportView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        company = report_context(request)
        as_of = parse_report_date(
            request.query_params.get("as_of"),
            "as_of",
        )
        return report_response(trial_balance, company, as_of)


class GeneralLedgerReportView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        company = report_context(request)

        account_id = request.query_params.get("account_id")
        if not account_id:
            raise DRFValidationError({
                "account_id": "This parameter is required."
            })

        start = parse_report_date(
            request.query_params.get("start_date"),
            "start_date",
        )
        end = parse_report_date(
            request.query_params.get("end_date"),
            "end_date",
        )

        if start > end:
            raise DRFValidationError(
                "start_date cannot be after end_date."
            )

        return report_response(
            general_ledger,
            company,
            account_id,
            start,
            end,
        )


class ProfitAndLossReportView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        company = report_context(request)

        start = parse_report_date(
            request.query_params.get("start_date"),
            "start_date",
        )
        end = parse_report_date(
            request.query_params.get("end_date"),
            "end_date",
        )

        if start > end:
            raise DRFValidationError(
                "start_date cannot be after end_date."
            )

        return report_response(
            profit_and_loss,
            company,
            start,
            end,
        )


class BalanceSheetReportView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        company = report_context(request)
        as_of = parse_report_date(
            request.query_params.get("as_of"),
            "as_of",
        )
        return report_response(balance_sheet, company, as_of)


class CashBankMovementReportView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        company = report_context(request)

        raw_ids = request.query_params.get("account_ids", "")
        account_ids = [
            value.strip()
            for value in raw_ids.split(",")
            if value.strip()
        ]

        if not account_ids:
            raise DRFValidationError({
                "account_ids": "Provide comma-separated cash/bank account UUIDs."
            })

        start = parse_report_date(
            request.query_params.get("start_date"),
            "start_date",
        )
        end = parse_report_date(
            request.query_params.get("end_date"),
            "end_date",
        )

        if start > end:
            raise DRFValidationError(
                "start_date cannot be after end_date."
            )

        return report_response(
            cash_bank_movement,
            company,
            account_ids,
            start,
            end,
        )
