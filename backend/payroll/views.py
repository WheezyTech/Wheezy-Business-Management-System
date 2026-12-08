
from django.db import transaction
from django.db.models import Max
from django.shortcuts import get_object_or_404
from django.utils import timezone
from core.models import AuditLog
from decimal import Decimal
from django.db.models import Sum

from rest_framework import generics, status
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions.rbac import (
    HasModulePermission,
    get_permission_company_scope,
    user_can_access_company,
)

from hr.models import Employee

from .models import (
    PayrollPeriod,
    PayrollRun,
    Payslip,
    PayrollPayment,
)
from .serializers import (
    PayrollPeriodSerializer,
    PayrollRunSerializer,
    PayslipSerializer,
    PayrollPaymentSerializer,
)
from .services.processing import process_payroll


class PayrollScopedMixin:
    permission_classes = [IsAuthenticated, HasModulePermission]

    def scoped_queryset(self, queryset, permission, company_field):
        global_scope, company_ids = get_permission_company_scope(
            self.request.user, permission
        )

        if self.request.user.is_superuser or global_scope:
            return queryset

        if not company_ids:
            return queryset.none()

        return queryset.filter(
            **{f"{company_field}__in": company_ids}
        ).distinct()


class PayrollPeriodListCreateView(
    PayrollScopedMixin, generics.ListCreateAPIView
):
    serializer_class = PayrollPeriodSerializer
    permission_map = {
        "GET": "payroll_view",
        "POST": "payroll_manage",
    }

    def get_queryset(self):
        return self.scoped_queryset(
            PayrollPeriod.objects.select_related("company"),
            "payroll_view",
            "company_id",
        ).order_by("-start_date")

    def perform_create(self, serializer):
        company = serializer.validated_data["company"]

        if not user_can_access_company(
            self.request.user, "payroll_manage", company.id
        ):
            raise PermissionDenied(
                "You cannot manage payroll for this company."
            )

        serializer.save(created_by=self.request.user)


class PayrollRunListCreateView(
    PayrollScopedMixin, generics.ListCreateAPIView
):
    serializer_class = PayrollRunSerializer
    permission_map = {
        "GET": "payroll_view",
        "POST": "payroll_manage",
    }

    def get_queryset(self):
        return self.scoped_queryset(
            PayrollRun.objects.select_related(
                "period", "period__company"
            ),
            "payroll_view",
            "period__company_id",
        ).order_by("-created_at")

    def perform_create(self, serializer):
        period = serializer.validated_data["period"]

        if not user_can_access_company(
            self.request.user, "payroll_manage", period.company_id
        ):
            raise PermissionDenied(
                "You cannot manage payroll for this company."
            )

        if period.status != PayrollPeriod.Status.OPEN:
            raise ValidationError(
                "A payroll run can only be created for an open period."
            )

        last_number = (
            PayrollRun.objects.filter(period=period)
            .aggregate(value=Max("run_number"))["value"]
        )

        serializer.save(
            run_number=(last_number or 0) + 1,
            created_by=self.request.user,
        )


class PayrollRunActionView(PayrollScopedMixin, APIView):
    action_permission = None

    def get_run(self, pk):
        queryset = self.scoped_queryset(
            PayrollRun.objects.select_related(
                "period", "period__company"
            ),
            self.action_permission,
            "period__company_id",
        )
        return get_object_or_404(queryset, pk=pk)


class ProcessPayrollView(PayrollRunActionView):
    action_permission = "payroll_process"
    required_permission = "payroll_process"

    def post(self, request, pk):
        run = self.get_run(pk)

        if run.created_by_id != request.user.id and not request.user.is_superuser:
            if not user_can_access_company(
                request.user,
                "payroll_process",
                run.period.company_id,
            ):
                raise PermissionDenied()

        process_payroll(run, request.user)

        run.refresh_from_db()
        return Response(
            PayrollRunSerializer(run).data,
            status=status.HTTP_200_OK,
        )


class SubmitPayrollView(PayrollRunActionView):
    action_permission = "payroll_process"
    required_permission = "payroll_process"

    @transaction.atomic
    def post(self, request, pk):
        run = self.get_run(pk)
        run = PayrollRun.objects.select_for_update().get(pk=run.pk)

        if run.status != PayrollRun.Status.CALCULATED:
            raise ValidationError(
                "Only calculated payroll can be submitted."
            )

        if not Payslip.objects.filter(payroll_run=run).exists():
            raise ValidationError(
                "Cannot submit payroll without payslips."
            )

        run.status = PayrollRun.Status.SUBMITTED
        run.submitted_at = timezone.now()
        run.save(update_fields=["status", "submitted_at"])

        return Response(PayrollRunSerializer(run).data)


class ApprovePayrollView(PayrollRunActionView):
    action_permission = "payroll_approve"
    required_permission = "payroll_approve"

    @transaction.atomic
    def post(self, request, pk):
        run = self.get_run(pk)
        run = PayrollRun.objects.select_for_update().get(pk=run.pk)

        if run.created_by_id == request.user.id and not request.user.is_superuser:
            raise PermissionDenied(
                "You cannot approve a payroll run you created."
            )

        if run.status != PayrollRun.Status.SUBMITTED:
            raise ValidationError(
                "Only submitted payroll can be approved."
            )

        run.status = PayrollRun.Status.APPROVED
        run.approved_by = request.user
        run.approved_at = timezone.now()
        run.save(
            update_fields=["status", "approved_by", "approved_at"]
        )

        return Response(PayrollRunSerializer(run).data)



class PayslipListView(PayrollScopedMixin, generics.ListAPIView):
    serializer_class = PayslipSerializer
    permission_map = {
        "GET": "payslip_view",
    }

    def get_queryset(self):
        user = self.request.user

        queryset = Payslip.objects.select_related(
            "employee",
            "payroll_run",
            "payroll_run__period",
            "payroll_run__period__company",
        ).prefetch_related("lines")

        if user.is_superuser:
            return queryset.order_by("-issued_at")

        # Payroll administrators need both permissions:
        # payslip_view and payroll_view.
        payroll_global, payroll_company_ids = (
            get_permission_company_scope(user, "payroll_view")
        )

        if payroll_global:
            return queryset.order_by("-issued_at")

        if payroll_company_ids:
            return queryset.filter(
                payroll_run__period__company_id__in=payroll_company_ids
            ).order_by("-issued_at")

        # Ordinary employees can only access their own payslips.
        return queryset.filter(
            employee__user=user,
            payroll_run__status__in=[
                PayrollRun.Status.APPROVED,
                PayrollRun.Status.PAID,
            ],
        ).order_by("-issued_at")


class PayrollPaymentListCreateView(
    PayrollScopedMixin, generics.ListCreateAPIView
):
    serializer_class = PayrollPaymentSerializer
    permission_map = {
        "GET": "payroll_view",
        "POST": "payroll_payment_manage",
    }

    def get_queryset(self):
        return self.scoped_queryset(
            PayrollPayment.objects.select_related(
                "payslip",
                "payslip__payroll_run",
                "payslip__payroll_run__period",
            ),
            "payroll_view",
            "payslip__payroll_run__period__company_id",
        ).order_by("-transaction_date")

    def perform_create(self, serializer):
        payslip = serializer.validated_data["payslip"]

        if not user_can_access_company(
            self.request.user,
            "payroll_payment_manage",
            payslip.payroll_run.period.company_id,
        ):
            raise PermissionDenied(
                "You cannot record payments for this company."
            )

        serializer.save(recorded_by=self.request.user)


class PayrollPaymentStatusView(APIView):
    permission_classes = [IsAuthenticated, HasModulePermission]
    required_permission = "payroll_payment_manage"

    @transaction.atomic
    def post(self, request, pk):
        payment = get_object_or_404(
            PayrollPayment.objects.select_for_update().select_related(
                "payslip",
                "payslip__employee",
                "payslip__payroll_run",
                "payslip__payroll_run__period",
            ),
            pk=pk,
        )

        company_id = (
            payment.payslip.payroll_run.period.company_id
        )

        if not user_can_access_company(
            request.user,
            "payroll_payment_manage",
            company_id,
        ):
            raise PermissionDenied(
                "You cannot manage payments for this company."
            )

        new_status = request.data.get("status")
        reference = str(request.data.get("reference", "")).strip()

        allowed_transitions = {
            "PENDING": ["PROCESSING", "FAILED"],
            "PROCESSING": ["COMPLETED", "FAILED"],
            "FAILED": ["PROCESSING"],
            "COMPLETED": [],
        }

        if new_status not in allowed_transitions.get(
            payment.status, []
        ):
            raise ValidationError(
                f"Cannot change payment from {payment.status} "
                f"to {new_status}."
            )

        if new_status == "COMPLETED" and not reference:
            raise ValidationError({
                "reference": "A transaction reference is required."
            })

        old_status = payment.status
        payment.status = new_status

        if reference:
            payment.reference = reference

        if new_status == "COMPLETED":
            payment.transaction_date = timezone.now()

        payment.save(
            update_fields=[
                "status",
                "reference",
                "transaction_date",
                "updated_at",
            ]
        )

        AuditLog.objects.create(
            company_id=company_id,
            actor=request.user,
            action="UPDATE",
            module="PAYROLL",
            description=(
                f"Payroll payment {payment.pk} changed "
                f"from {old_status} to {new_status}."
            ),
            object_type="PayrollPayment",
            object_id=str(payment.pk),
            metadata={
                "old_status": old_status,
                "new_status": new_status,
                "reference": reference,
            },
        )

        return Response(
            PayrollPaymentSerializer(payment).data,
            status=status.HTTP_200_OK,
        )


class PayrollReconciliationView(APIView):
    permission_classes = [IsAuthenticated, HasModulePermission]
    required_permission = "payroll_view"

    def get(self, request):
        user = request.user
        period_id = request.query_params.get("period")
        company_id = request.query_params.get("company")

        runs = PayrollRun.objects.select_related(
            "period", "period__company"
        ).filter(
            status__in=["APPROVED", "PAID"]
        )

        # Restrict results to the user's authorized companies.
        if not user.is_superuser:
            has_global_scope, company_ids = get_permission_company_scope(
                user, "payroll_view"
            )

            if not has_global_scope:
                if not company_ids:
                    raise PermissionDenied(
                        "You do not have access to payroll reports."
                    )
                runs = runs.filter(
                    period__company_id__in=company_ids
                )

        if company_id:
            runs = runs.filter(period__company_id=company_id)

        if period_id:
            runs = runs.filter(period_id=period_id)

        runs = runs.order_by("-period__start_date")

        run_ids = list(runs.values_list("id", flat=True))

        payslips = Payslip.objects.select_related(
            "employee", "payroll_run", "payroll_run__period"
        ).filter(payroll_run_id__in=run_ids)

        payments = PayrollPayment.objects.filter(
            payslip__payroll_run_id__in=run_ids
        ).values("payslip_id", "amount", "status", "reference")

        payment_map = {
            item["payslip_id"]: item for item in payments
        }

        rows = []
        total_net_pay = Decimal("0.00")
        total_paid = Decimal("0.00")
        total_outstanding = Decimal("0.00")
        paid_count = 0
        unpaid_count = 0
        failed_count = 0

        for slip in payslips:
            payment = payment_map.get(slip.id)

            payment_status = payment["status"] if payment else "NOT_RECORDED"
            payment_amount = (
                payment["amount"] if payment else Decimal("0.00")
            )

            net_pay = slip.net_pay
            paid_amount = (
                payment_amount if payment_status == "COMPLETED"
                else Decimal("0.00")
            )
            outstanding = max(net_pay - paid_amount, Decimal("0.00"))

            total_net_pay += net_pay
            total_paid += paid_amount
            total_outstanding += outstanding

            if outstanding == 0:
                paid_count += 1
            else:
                unpaid_count += 1

            if payment_status == "FAILED":
                failed_count += 1

            employee = slip.employee

            rows.append({
                "payslip_id": str(slip.id),
                "payslip_number": slip.payslip_number,
                "employee_number": employee.employee_number,
                "employee_name": (
                    f"{employee.first_name} {employee.last_name}".strip()
                ),
                "period": slip.payroll_run.period.name,
                "net_pay": str(net_pay),
                "payment_amount": str(payment_amount),
                "paid_amount": str(paid_amount),
                "outstanding": str(outstanding),
                "payment_status": payment_status,
                "payment_reference": (
                    payment["reference"] if payment else ""
                ),
            })

        return Response({
            "summary": {
                "total_net_pay": str(total_net_pay),
                "total_paid": str(total_paid),
                "total_outstanding": str(total_outstanding),
                "employee_count": len(rows),
                "fully_paid": paid_count,
                "outstanding_count": unpaid_count,
                "failed_payments": failed_count,
            },
            "results": rows,
        })
