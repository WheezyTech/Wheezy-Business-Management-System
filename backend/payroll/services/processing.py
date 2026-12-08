
from decimal import Decimal

from django.db import transaction
from django.utils import timezone

from payroll.models import (
    EmployeeSalary,
    EmployeePayComponent,
    EmployeePayrollAdjustment,
    PayrollRun,
    Payslip,
    PayslipLine,
    PayComponent,
)

from payroll.services.statutory import (
    money,
    calculate_kenya_statutory,
)


ZERO = Decimal("0.00")


@transaction.atomic
def process_payroll(payroll_run, user):
    """
    Calculate payroll and generate payslips for all eligible employees.

    A payroll run must be in DRAFT status.
    """

    payroll_run = (
        PayrollRun.objects
        .select_for_update()
        .select_related("period", "period__company")
        .get(pk=payroll_run.pk)
    )

    if payroll_run.status != PayrollRun.Status.DRAFT:
        raise ValueError(
            "Only draft payroll runs can be processed."
        )

    period = payroll_run.period
    company = period.company

    employees = (
        EmployeeSalary.objects
        .filter(
            employee__company=company,
            employee__is_active=True,
            employee__employment_status__in=[
                "ACTIVE",
                "PROBATION",
            ],
            is_active=True,
            effective_from__lte=period.end_date,
        )
        .filter(
            models_q_salary_active(period.end_date)
        )
        .select_related("employee", "salary_structure")
    )

    total_gross = ZERO
    total_deductions = ZERO
    total_net = ZERO
    employee_count = 0

    for salary in employees:
        employee = salary.employee

        # Avoid duplicate employee payslips.
        if Payslip.objects.filter(
            payroll_run=payroll_run,
            employee=employee,
        ).exists():
            raise ValueError(
                f"Payslip already exists for {employee.employee_number}."
            )

        basic_salary = money(salary.basic_salary)

        earnings = []
        deductions = []
        employer_contributions = []

        gross_pay = basic_salary
        taxable_additions = ZERO
        pensionable_additions = ZERO

        earnings.append({
            "code": "BASIC",
            "description": "Basic Salary",
            "amount": basic_salary,
            "taxable": True,
        })

        components = (
            EmployeePayComponent.objects
            .filter(
                employee=employee,
                is_active=True,
                effective_from__lte=period.end_date,
                component__is_active=True,
                component__company=company,
            )
            .filter(
                models_q_component_active(period.end_date)
            )
            .select_related("component")
        )

        for assignment in components:
            component = assignment.component

            amount = (
                money(assignment.amount)
                if assignment.amount > ZERO
                else money(component.default_amount)
            )

            if component.calculation_type == "PERCENTAGE":
                percentage = (
                    assignment.percentage
                    if assignment.percentage > ZERO
                    else component.percentage
                )
                amount = money(
                    basic_salary * percentage / Decimal("100")
                )

            if amount <= ZERO:
                continue

            if component.component_type in [
                PayComponent.ComponentType.ALLOWANCE,
                PayComponent.ComponentType.BENEFIT,
            ]:
                earnings.append({
                    "code": component.code,
                    "description": component.name,
                    "amount": amount,
                    "taxable": component.taxable,
                })

                gross_pay += amount

                if component.taxable:
                    taxable_additions += amount

                if component.pensionable:
                    pensionable_additions += amount

            elif component.component_type == PayComponent.ComponentType.DEDUCTION:
                deductions.append({
                    "code": component.code,
                    "description": component.name,
                    "amount": amount,
                })

        # Approved bonuses, commissions, advances and other adjustments.
        adjustments = EmployeePayrollAdjustment.objects.filter(
            employee=employee,
            payroll_period=period,
            approved=True,
        )

        for adjustment in adjustments:
            if adjustment.direction == "ADDITION":
                earnings.append({
                    "code": adjustment.adjustment_type,
                    "description": adjustment.description,
                    "amount": money(adjustment.amount),
                    "taxable": True,
                })
                gross_pay += money(adjustment.amount)
                taxable_additions += money(adjustment.amount)

            else:
                deductions.append({
                    "code": adjustment.adjustment_type,
                    "description": adjustment.description,
                    "amount": money(adjustment.amount),
                })

        gross_pay = money(gross_pay)

        pensionable_pay = money(
            basic_salary + pensionable_additions
        )

        statutory = calculate_kenya_statutory(
            company=company,
            payroll_date=period.end_date,
            gross_pay=gross_pay,
            pensionable_pay=pensionable_pay,
        )

        statutory_items = [
            ("NSSF", "NSSF Employee Contribution", statutory["nssf_employee"]),
            ("SHIF", "SHIF Contribution", statutory["shif"]),
            ("AHL", "Affordable Housing Levy", statutory["housing_levy_employee"]),
            ("PAYE", "PAYE Tax", statutory["paye"]),
        ]

        for code, description, amount in statutory_items:
            if amount > ZERO:
                deductions.append({
                    "code": code,
                    "description": description,
                    "amount": amount,
                })

        other_deductions = money(
            sum((item["amount"] for item in deductions), ZERO)
            - statutory["employee_statutory_deductions"]
        )

        total_employee_deductions = money(
            sum((item["amount"] for item in deductions), ZERO)
        )

        net_pay = money(gross_pay - total_employee_deductions)

        if net_pay < ZERO:
            raise ValueError(
                f"Negative net salary for {employee.employee_number}."
            )

        taxable_pay = money(
            statutory["taxable_pay"] + taxable_additions
        )

        payslip_number = (
            f"WBMS-{period.start_date:%Y%m}-{employee.employee_number}"
        )

        payslip = Payslip.objects.create(
            payroll_run=payroll_run,
            employee=employee,
            salary_record=salary,
            payslip_number=payslip_number,
            currency=salary.currency,
            basic_salary=basic_salary,
            gross_pay=gross_pay,
            taxable_pay=taxable_pay,
            statutory_deductions=statutory[
                "employee_statutory_deductions"
            ],
            other_deductions=other_deductions,
            total_deductions=total_employee_deductions,
            net_pay=net_pay,
            status=Payslip.Status.DRAFT,
        )

        for item in earnings:
            PayslipLine.objects.create(
                payslip=payslip,
                line_type=PayslipLine.LineType.EARNING,
                code=item["code"],
                description=item["description"],
                amount=item["amount"],
                taxable=item["taxable"],
            )

        for item in deductions:
            PayslipLine.objects.create(
                payslip=payslip,
                line_type=PayslipLine.LineType.DEDUCTION,
                code=item["code"],
                description=item["description"],
                amount=item["amount"],
                taxable=False,
            )

        employer_items = [
            (
                "NSSF_EMPLOYER",
                "Employer NSSF Contribution",
                statutory["nssf_employer"],
            ),
            (
                "AHL_EMPLOYER",
                "Employer Housing Levy",
                statutory["housing_levy_employer"],
            ),
        ]

        for code, description, amount in employer_items:
            if amount > ZERO:
                PayslipLine.objects.create(
                    payslip=payslip,
                    line_type=PayslipLine.LineType.EMPLOYER_CONTRIBUTION,
                    code=code,
                    description=description,
                    amount=amount,
                    taxable=False,
                )

        employee_count += 1
        total_gross += gross_pay
        total_deductions += total_employee_deductions
        total_net += net_pay

    payroll_run.total_gross_pay = money(total_gross)
    payroll_run.total_deductions = money(total_deductions)
    payroll_run.total_net_pay = money(total_net)
    payroll_run.employee_count = employee_count
    payroll_run.status = PayrollRun.Status.CALCULATED
    payroll_run.calculated_at = timezone.now()
    payroll_run.save()

    return payroll_run


def models_q_salary_active(payroll_date):
    from django.db.models import Q

    return (
        Q(effective_to__isnull=True)
        | Q(effective_to__gte=payroll_date)
    )


def models_q_component_active(payroll_date):
    from django.db.models import Q

    return (
        Q(effective_to__isnull=True)
        | Q(effective_to__gte=payroll_date)
    )
