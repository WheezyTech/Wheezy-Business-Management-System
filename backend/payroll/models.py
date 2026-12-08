
import uuid

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Q
from django.utils import timezone


class TimeStampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class SalaryStructure(TimeStampedModel):
    company = models.ForeignKey(
        "organizations.Company",
        on_delete=models.PROTECT,
        related_name="salary_structures",
    )
    name = models.CharField(max_length=150)
    code = models.CharField(max_length=50)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(
                fields=["company", "code"],
                name="unique_salary_structure_company_code",
            )
        ]

    def __str__(self):
        return f"{self.name} ({self.company.name})"


class EmployeeSalary(TimeStampedModel):
    class PayFrequency(models.TextChoices):
        MONTHLY = "MONTHLY", "Monthly"
        WEEKLY = "WEEKLY", "Weekly"
        DAILY = "DAILY", "Daily"

    employee = models.ForeignKey(
        "hr.Employee",
        on_delete=models.PROTECT,
        related_name="salary_records",
    )
    salary_structure = models.ForeignKey(
        SalaryStructure,
        on_delete=models.PROTECT,
        related_name="employee_salaries",
    )
    basic_salary = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        validators=[MinValueValidator(0)],
    )
    currency = models.CharField(max_length=3, default="KES")
    pay_frequency = models.CharField(
        max_length=20,
        choices=PayFrequency.choices,
        default=PayFrequency.MONTHLY,
    )
    effective_from = models.DateField()
    effective_to = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    notes = models.TextField(blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_salary_records",
    )

    class Meta:
        ordering = ["-effective_from"]
        indexes = [
            models.Index(fields=["employee", "effective_from"]),
            models.Index(fields=["is_active", "effective_to"]),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(basic_salary__gte=0),
                name="employee_salary_nonnegative",
            ),
            models.CheckConstraint(
                condition=(
                    Q(effective_to__isnull=True)
                    | Q(effective_to__gte=models.F("effective_from"))
                ),
                name="employee_salary_valid_dates",
            ),
        ]

    def __str__(self):
        return f"{self.employee.employee_number} - {self.basic_salary} {self.currency}"


class PayComponent(TimeStampedModel):
    class ComponentType(models.TextChoices):
        ALLOWANCE = "ALLOWANCE", "Allowance"
        DEDUCTION = "DEDUCTION", "Deduction"
        BENEFIT = "BENEFIT", "Benefit"

    class CalculationType(models.TextChoices):
        FIXED = "FIXED", "Fixed Amount"
        PERCENTAGE = "PERCENTAGE", "Percentage"

    company = models.ForeignKey(
        "organizations.Company",
        on_delete=models.PROTECT,
        related_name="pay_components",
    )
    name = models.CharField(max_length=120)
    code = models.CharField(max_length=50)
    component_type = models.CharField(
        max_length=20,
        choices=ComponentType.choices,
    )
    calculation_type = models.CharField(
        max_length=20,
        choices=CalculationType.choices,
        default=CalculationType.FIXED,
    )
    default_amount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0)],
    )
    percentage = models.DecimalField(
        max_digits=7,
        decimal_places=4,
        default=0,
        validators=[MinValueValidator(0)],
    )
    taxable = models.BooleanField(default=True)
    pensionable = models.BooleanField(default=False)
    recurring = models.BooleanField(default=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["component_type", "name"]
        constraints = [
            models.UniqueConstraint(
                fields=["company", "code"],
                name="unique_pay_component_company_code",
            ),
            models.CheckConstraint(
                condition=Q(default_amount__gte=0),
                name="pay_component_amount_nonnegative",
            ),
            models.CheckConstraint(
                condition=Q(percentage__gte=0),
                name="pay_component_percentage_nonnegative",
            ),
        ]

    def __str__(self):
        return f"{self.name} ({self.code})"


class EmployeePayComponent(TimeStampedModel):
    employee = models.ForeignKey(
        "hr.Employee",
        on_delete=models.PROTECT,
        related_name="pay_components",
    )
    component = models.ForeignKey(
        PayComponent,
        on_delete=models.PROTECT,
        related_name="employee_assignments",
    )
    amount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0)],
    )
    percentage = models.DecimalField(
        max_digits=7,
        decimal_places=4,
        default=0,
        validators=[MinValueValidator(0)],
    )
    effective_from = models.DateField()
    effective_to = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["-effective_from"]
        indexes = [
            models.Index(fields=["employee", "effective_from"]),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(amount__gte=0) & Q(percentage__gte=0),
                name="employee_pay_component_nonnegative",
            ),
            models.CheckConstraint(
                condition=(
                    Q(effective_to__isnull=True)
                    | Q(effective_to__gte=models.F("effective_from"))
                ),
                name="employee_pay_component_valid_dates",
            ),
        ]

    def __str__(self):
        return f"{self.employee.employee_number} - {self.component.name}"


class StatutoryRate(TimeStampedModel):
    class StatutoryType(models.TextChoices):
        PAYE = "PAYE", "PAYE"
        NSSF = "NSSF", "NSSF"
        SHIF = "SHIF", "SHIF"
        HOUSING_LEVY = "HOUSING_LEVY", "Affordable Housing Levy"
        PERSONAL_RELIEF = "PERSONAL_RELIEF", "Personal Relief"
        OTHER = "OTHER", "Other"

    class AppliesTo(models.TextChoices):
        EMPLOYEE = "EMPLOYEE", "Employee"
        EMPLOYER = "EMPLOYER", "Employer"
        BOTH = "BOTH", "Both"

    applies_to = models.CharField(
        max_length=20,
        choices=AppliesTo.choices,
        default=AppliesTo.EMPLOYEE,
    )

    company = models.ForeignKey(
        "organizations.Company",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="statutory_rates",
        help_text="Leave blank for a system-wide rate.",
    )
    statutory_type = models.CharField(
        max_length=30,
        choices=StatutoryType.choices,
    )
    name = models.CharField(max_length=120)
    lower_limit = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=0,
    )
    upper_limit = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        null=True,
        blank=True,
    )
    rate = models.DecimalField(
        max_digits=9,
        decimal_places=4,
        default=0,
        help_text="Percentage rate where applicable.",
    )
    fixed_amount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=0,
    )
    effective_from = models.DateField()
    effective_to = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["statutory_type", "lower_limit"]
        indexes = [
            models.Index(fields=["statutory_type", "effective_from"]),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(lower_limit__gte=0),
                name="statutory_lower_limit_nonnegative",
            ),
            models.CheckConstraint(
                condition=Q(rate__gte=0) & Q(fixed_amount__gte=0),
                name="statutory_rate_amount_nonnegative",
            ),
            models.CheckConstraint(
                condition=(
                    Q(upper_limit__isnull=True)
                    | Q(upper_limit__gte=models.F("lower_limit"))
                ),
                name="statutory_valid_limits",
            ),
            models.CheckConstraint(
                condition=(
                    Q(effective_to__isnull=True)
                    | Q(effective_to__gte=models.F("effective_from"))
                ),
                name="statutory_valid_dates",
            ),
        ]

    def __str__(self):
        return f"{self.get_statutory_type_display()} - {self.name}"


class PayrollPeriod(TimeStampedModel):
    class Status(models.TextChoices):
        OPEN = "OPEN", "Open"
        PROCESSING = "PROCESSING", "Processing"
        COMPLETED = "COMPLETED", "Completed"
        CLOSED = "CLOSED", "Closed"

    company = models.ForeignKey(
        "organizations.Company",
        on_delete=models.PROTECT,
        related_name="payroll_periods",
    )
    name = models.CharField(max_length=100)
    start_date = models.DateField()
    end_date = models.DateField()
    payment_date = models.DateField(null=True, blank=True)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.OPEN,
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_payroll_periods",
    )

    class Meta:
        ordering = ["-start_date"]
        constraints = [
            models.UniqueConstraint(
                fields=["company", "start_date", "end_date"],
                name="unique_company_payroll_period",
            ),
            models.CheckConstraint(
                condition=Q(end_date__gte=models.F("start_date")),
                name="payroll_period_valid_dates",
            ),
        ]

    def __str__(self):
        return f"{self.company.name} - {self.name}"


class PayrollRun(TimeStampedModel):
    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        CALCULATED = "CALCULATED", "Calculated"
        SUBMITTED = "SUBMITTED", "Submitted for Approval"
        APPROVED = "APPROVED", "Approved"
        PAID = "PAID", "Paid"
        CANCELLED = "CANCELLED", "Cancelled"

    period = models.ForeignKey(
        PayrollPeriod,
        on_delete=models.PROTECT,
        related_name="payroll_runs",
    )
    run_number = models.CharField(max_length=50)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
    )
    total_gross_pay = models.DecimalField(max_digits=16, decimal_places=2, default=0)
    total_deductions = models.DecimalField(max_digits=16, decimal_places=2, default=0)
    total_net_pay = models.DecimalField(max_digits=16, decimal_places=2, default=0)
    employee_count = models.PositiveIntegerField(default=0)
    calculated_at = models.DateTimeField(null=True, blank=True)
    submitted_at = models.DateTimeField(null=True, blank=True)
    approved_at = models.DateTimeField(null=True, blank=True)
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="approved_payroll_runs",
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_payroll_runs",
    )
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["period", "run_number"],
                name="unique_payroll_run_number",
            ),
            models.CheckConstraint(
                condition=(
                    Q(total_gross_pay__gte=0)
                    & Q(total_deductions__gte=0)
                    & Q(total_net_pay__gte=0)
                ),
                name="payroll_run_totals_nonnegative",
            ),
        ]

    def __str__(self):
        return f"{self.period.name} - {self.run_number}"


class Payslip(TimeStampedModel):
    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        APPROVED = "APPROVED", "Approved"
        PAID = "PAID", "Paid"

    payroll_run = models.ForeignKey(
        PayrollRun,
        on_delete=models.PROTECT,
        related_name="payslips",
    )
    employee = models.ForeignKey(
        "hr.Employee",
        on_delete=models.PROTECT,
        related_name="payslips",
    )
    salary_record = models.ForeignKey(
        EmployeeSalary,
        on_delete=models.PROTECT,
        related_name="payslips",
    )
    payslip_number = models.CharField(max_length=60, unique=True)
    currency = models.CharField(max_length=3, default="KES")
    basic_salary = models.DecimalField(max_digits=14, decimal_places=2)
    gross_pay = models.DecimalField(max_digits=14, decimal_places=2)
    taxable_pay = models.DecimalField(max_digits=14, decimal_places=2)
    statutory_deductions = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    other_deductions = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    total_deductions = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    net_pay = models.DecimalField(max_digits=14, decimal_places=2)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
    )
    issued_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["employee__employee_number"]
        constraints = [
            models.UniqueConstraint(
                fields=["payroll_run", "employee"],
                name="unique_employee_payslip_per_run",
            ),
            models.CheckConstraint(
                condition=(
                    Q(basic_salary__gte=0)
                    & Q(gross_pay__gte=0)
                    & Q(taxable_pay__gte=0)
                    & Q(statutory_deductions__gte=0)
                    & Q(other_deductions__gte=0)
                    & Q(total_deductions__gte=0)
                    & Q(net_pay__gte=0)
                ),
                name="payslip_amounts_nonnegative",
            ),
        ]

    def __str__(self):
        return self.payslip_number


class PayslipLine(TimeStampedModel):
    class LineType(models.TextChoices):
        EARNING = "EARNING", "Earning"
        DEDUCTION = "DEDUCTION", "Deduction"
        EMPLOYER_CONTRIBUTION = "EMPLOYER_CONTRIBUTION", "Employer Contribution"

    payslip = models.ForeignKey(
        Payslip,
        on_delete=models.PROTECT,
        related_name="lines",
    )
    line_type = models.CharField(max_length=30, choices=LineType.choices)
    code = models.CharField(max_length=50)
    description = models.CharField(max_length=180)
    amount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        validators=[MinValueValidator(0)],
    )
    taxable = models.BooleanField(default=False)

    class Meta:
        ordering = ["line_type", "description"]
        constraints = [
            models.CheckConstraint(
                condition=Q(amount__gte=0),
                name="payslip_line_amount_nonnegative",
            ),
        ]

    def __str__(self):
        return f"{self.description}: {self.amount}"


class PayrollPayment(TimeStampedModel):
    class PaymentMethod(models.TextChoices):
        BANK = "BANK", "Bank Transfer"
        MPESA = "MPESA", "M-Pesa"
        CASH = "CASH", "Cash"
        OTHER = "OTHER", "Other"

    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        PROCESSING = "PROCESSING", "Processing"
        COMPLETED = "COMPLETED", "Completed"
        FAILED = "FAILED", "Failed"

    payslip = models.OneToOneField(
        Payslip,
        on_delete=models.PROTECT,
        related_name="payment",
    )
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    payment_method = models.CharField(
        max_length=20,
        choices=PaymentMethod.choices,
    )
    reference = models.CharField(max_length=150, blank=True)
    transaction_date = models.DateTimeField(null=True, blank=True)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
    )
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="recorded_payroll_payments",
    )
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=Q(amount__gte=0),
                name="payroll_payment_amount_nonnegative",
            ),
        ]

    def __str__(self):
        return f"{self.payslip.payslip_number} - {self.amount}"


class EmployeePayrollAdjustment(TimeStampedModel):
    class AdjustmentType(models.TextChoices):
        BONUS = "BONUS", "Bonus"
        COMMISSION = "COMMISSION", "Commission"
        OVERTIME = "OVERTIME", "Overtime"
        ADVANCE = "ADVANCE", "Salary Advance"
        LOAN_REPAYMENT = "LOAN_REPAYMENT", "Loan Repayment"
        OTHER = "OTHER", "Other"

    class Direction(models.TextChoices):
        ADDITION = "ADDITION", "Addition"
        DEDUCTION = "DEDUCTION", "Deduction"

    employee = models.ForeignKey(
        "hr.Employee",
        on_delete=models.PROTECT,
        related_name="payroll_adjustments",
    )
    payroll_period = models.ForeignKey(
        PayrollPeriod,
        on_delete=models.PROTECT,
        related_name="adjustments",
    )
    adjustment_type = models.CharField(
        max_length=30,
        choices=AdjustmentType.choices,
    )
    direction = models.CharField(max_length=20, choices=Direction.choices)
    description = models.CharField(max_length=200)
    amount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        validators=[MinValueValidator(0)],
    )
    approved = models.BooleanField(default=False)
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="approved_payroll_adjustments",
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_payroll_adjustments",
    )

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=Q(amount__gte=0),
                name="payroll_adjustment_amount_nonnegative",
            ),
        ]

    def __str__(self):
        return f"{self.employee.employee_number} - {self.description}"
