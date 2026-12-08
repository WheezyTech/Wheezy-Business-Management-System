
from django.contrib import admin

from .models import (
    SalaryStructure,
    EmployeeSalary,
    PayComponent,
    EmployeePayComponent,
    StatutoryRate,
    PayrollPeriod,
    PayrollRun,
    Payslip,
    PayslipLine,
    PayrollPayment,
    EmployeePayrollAdjustment,
)


@admin.register(SalaryStructure)
class SalaryStructureAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "company", "is_active")
    list_filter = ("company", "is_active")
    search_fields = ("name", "code")


@admin.register(EmployeeSalary)
class EmployeeSalaryAdmin(admin.ModelAdmin):
    list_display = (
        "employee", "basic_salary", "currency",
        "effective_from", "effective_to", "is_active",
    )
    list_filter = ("currency", "pay_frequency", "is_active")
    search_fields = ("employee__employee_number", "employee__first_name")


@admin.register(PayComponent)
class PayComponentAdmin(admin.ModelAdmin):
    list_display = (
        "name", "code", "company", "component_type",
        "calculation_type", "default_amount", "is_active",
    )
    list_filter = ("company", "component_type", "is_active")
    search_fields = ("name", "code")


@admin.register(EmployeePayComponent)
class EmployeePayComponentAdmin(admin.ModelAdmin):
    list_display = (
        "employee", "component", "amount",
        "effective_from", "effective_to", "is_active",
    )
    list_filter = ("component__component_type", "is_active")
    search_fields = ("employee__employee_number", "component__name")


@admin.register(StatutoryRate)
class StatutoryRateAdmin(admin.ModelAdmin):
    list_display = (
        "statutory_type", "name", "rate", "fixed_amount",
        "effective_from", "effective_to", "is_active",
    )
    list_filter = ("statutory_type", "is_active")
    search_fields = ("name",)


@admin.register(PayrollPeriod)
class PayrollPeriodAdmin(admin.ModelAdmin):
    list_display = (
        "name", "company", "start_date",
        "end_date", "payment_date", "status",
    )
    list_filter = ("company", "status")
    search_fields = ("name",)


class PayslipLineInline(admin.TabularInline):
    model = PayslipLine
    extra = 0
    can_delete = False


@admin.register(PayrollRun)
class PayrollRunAdmin(admin.ModelAdmin):
    list_display = (
        "run_number", "period", "status",
        "employee_count", "total_gross_pay",
        "total_deductions", "total_net_pay",
    )
    list_filter = ("status", "period__company")
    search_fields = ("run_number", "period__name")
    readonly_fields = (
        "calculated_at", "submitted_at", "approved_at",
        "total_gross_pay", "total_deductions",
        "total_net_pay", "employee_count",
    )


@admin.register(Payslip)
class PayslipAdmin(admin.ModelAdmin):
    list_display = (
        "payslip_number", "employee", "payroll_run",
        "gross_pay", "total_deductions", "net_pay", "status",
    )
    list_filter = ("status", "payroll_run__period__company")
    search_fields = ("payslip_number", "employee__employee_number")
    readonly_fields = (
        "payslip_number", "gross_pay", "taxable_pay",
        "statutory_deductions", "other_deductions",
        "total_deductions", "net_pay", "issued_at",
    )
    inlines = [PayslipLineInline]


@admin.register(PayrollPayment)
class PayrollPaymentAdmin(admin.ModelAdmin):
    list_display = (
        "payslip", "amount", "payment_method",
        "status", "reference", "transaction_date",
    )
    list_filter = ("payment_method", "status")
    search_fields = ("payslip__payslip_number", "reference")


@admin.register(EmployeePayrollAdjustment)
class EmployeePayrollAdjustmentAdmin(admin.ModelAdmin):
    list_display = (
        "employee", "payroll_period", "adjustment_type",
        "direction", "amount", "approved",
    )
    list_filter = ("adjustment_type", "direction", "approved")
    search_fields = ("employee__employee_number", "description")
