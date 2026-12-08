
from rest_framework import serializers

from .models import (
    PayrollPeriod,
    PayrollRun,
    Payslip,
    PayslipLine,
    PayrollPayment,
)


class PayrollPeriodSerializer(serializers.ModelSerializer):
    company_name = serializers.CharField(
        source="company.name", read_only=True
    )

    class Meta:
        model = PayrollPeriod
        fields = "__all__"
        read_only_fields = ("created_by", "created_at", "updated_at")

    def validate(self, attrs):
        start = attrs.get(
            "start_date",
            getattr(self.instance, "start_date", None),
        )
        end = attrs.get(
            "end_date",
            getattr(self.instance, "end_date", None),
        )
        payment_date = attrs.get(
            "payment_date",
            getattr(self.instance, "payment_date", None),
        )

        if start and end and end < start:
            raise serializers.ValidationError(
                {"end_date": "End date cannot precede start date."}
            )

        if payment_date and end and payment_date < end:
            raise serializers.ValidationError(
                {"payment_date": "Payment date cannot precede the period end date."}
            )

        if self.instance and self.instance.status != PayrollPeriod.Status.OPEN:
            raise serializers.ValidationError(
                "Only open payroll periods can be edited."
            )

        return attrs


class PayrollRunSerializer(serializers.ModelSerializer):
    period_name = serializers.CharField(
        source="period.name", read_only=True
    )
    company_name = serializers.CharField(
        source="period.company.name", read_only=True
    )

    class Meta:
        model = PayrollRun
        fields = "__all__"
        read_only_fields = (
            "total_gross_pay",
            "total_deductions",
            "total_net_pay",
            "employee_count",
            "calculated_at",
            "submitted_at",
            "approved_at",
            "approved_by",
            "created_by",
            "created_at",
            "updated_at",
        )


class PayslipLineSerializer(serializers.ModelSerializer):
    class Meta:
        model = PayslipLine
        fields = (
            "id",
            "line_type",
            "code",
            "description",
            "amount",
            "taxable",
        )


class PayslipSerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(
        source="employee.full_name", read_only=True
    )
    employee_number = serializers.CharField(
        source="employee.employee_number", read_only=True
    )
    lines = PayslipLineSerializer(many=True, read_only=True)
    period_name = serializers.CharField(
        source="payroll_run.period.name", read_only=True
    )

    class Meta:
        model = Payslip
        fields = (
            "id",
            "payslip_number",
            "employee",
            "employee_name",
            "employee_number",
            "payroll_run",
            "period_name",
            "currency",
            "basic_salary",
            "gross_pay",
            "taxable_pay",
            "statutory_deductions",
            "other_deductions",
            "total_deductions",
            "net_pay",
            "status",
            "issued_at",
            "lines",
        )
        read_only_fields = fields



class PayrollPaymentSerializer(serializers.ModelSerializer):
    payslip_number = serializers.CharField(
        source="payslip.payslip_number",
        read_only=True,
    )
    employee_name = serializers.CharField(
        source="payslip.employee.full_name",
        read_only=True,
    )

    class Meta:
        model = PayrollPayment
        fields = "__all__"
        read_only_fields = (
            "id",
            "status",
            "recorded_by",
            "created_at",
            "updated_at",
        )

    def validate(self, attrs):
        payslip = attrs.get(
            "payslip",
            getattr(self.instance, "payslip", None),
        )
        amount = attrs.get(
            "amount",
            getattr(self.instance, "amount", None),
        )

        if payslip:
            if payslip.payroll_run.status != "APPROVED":
                raise serializers.ValidationError(
                    "Only approved payroll can be paid."
                )

            if amount is not None and amount != payslip.net_pay:
                raise serializers.ValidationError({
                    "amount": "Payment must equal the employee's net pay."
                })

            if self.instance is None and hasattr(payslip, "payment"):
                raise serializers.ValidationError(
                    "A payment record already exists for this payslip."
                )

        return attrs

    def create(self, validated_data):
        validated_data["status"] = "PENDING"
        return super().create(validated_data)
