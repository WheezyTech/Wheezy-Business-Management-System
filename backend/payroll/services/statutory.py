
from decimal import Decimal, ROUND_HALF_UP

from django.db.models import Q

from payroll.models import StatutoryRate


ZERO = Decimal("0.00")
HUNDRED = Decimal("100")
CENT = Decimal("0.01")


def money(value):
    return Decimal(str(value or 0)).quantize(
        CENT,
        rounding=ROUND_HALF_UP,
    )


def get_statutory_rates(company, statutory_type, payroll_date):
    """
    Return company-specific rates when configured.
    Otherwise, use the system-wide rates.
    """
    eligible = StatutoryRate.objects.filter(
        statutory_type=statutory_type,
        is_active=True,
        effective_from__lte=payroll_date,
    ).filter(
        Q(effective_to__isnull=True)
        | Q(effective_to__gte=payroll_date)
    )

    company_rates = eligible.filter(company=company)
    if company_rates.exists():
        return company_rates.order_by("lower_limit")

    return eligible.filter(
        company__isnull=True
    ).order_by("lower_limit")


def percentage_amount(base_amount, rate):
    return money(
        Decimal(str(base_amount)) * Decimal(str(rate)) / HUNDRED
    )


def calculate_progressive_tax(taxable_pay, tax_bands):
    """
    Calculate PAYE using progressive tax bands.

    Each band has:
      lower_limit
      upper_limit (None means unlimited)
      rate (percentage)
    """
    taxable_pay = max(money(taxable_pay), ZERO)
    tax = ZERO

    for band in tax_bands:
        lower = Decimal(str(band.lower_limit))
        upper = (
            Decimal(str(band.upper_limit))
            if band.upper_limit is not None
            else None
        )

        if taxable_pay <= lower:
            continue

        if upper is None:
            taxable_amount = taxable_pay - lower
        else:
            taxable_amount = min(taxable_pay, upper) - lower

        if taxable_amount > ZERO:
            tax += percentage_amount(
                taxable_amount,
                band.rate,
            )

    return money(tax)


def calculate_capped_contribution(base_amount, rate_rows):
    """
    Calculate contributions from configured rate bands.
    Each row represents a contribution band.
    """
    base_amount = max(money(base_amount), ZERO)
    total = ZERO

    for band in rate_rows:
        lower = Decimal(str(band.lower_limit))
        upper = (
            Decimal(str(band.upper_limit))
            if band.upper_limit is not None
            else base_amount
        )

        contribution_base = max(
            min(base_amount, upper) - lower,
            ZERO,
        )

        if contribution_base > ZERO:
            total += percentage_amount(
                contribution_base,
                band.rate,
            )

    return money(total)


def calculate_kenya_statutory(
    company,
    payroll_date,
    gross_pay,
    pensionable_pay=None,
    eligible_for_personal_relief=True,
):
    """
    Calculate employee statutory deductions and employer contributions.

    Rate configuration must exist in StatutoryRate before processing.
    """
    gross_pay = max(money(gross_pay), ZERO)
    pensionable_pay = money(
        pensionable_pay if pensionable_pay is not None else gross_pay
    )

    # NSSF employee contribution
    nssf_employee_rates = get_statutory_rates(
        company, "NSSF", payroll_date
    ).filter(
        applies_to__in=["EMPLOYEE", "BOTH"]
    )

    nssf_employee = calculate_capped_contribution(
        pensionable_pay,
        nssf_employee_rates,
    )

    # NSSF employer contribution
    nssf_employer_rates = get_statutory_rates(
        company, "NSSF", payroll_date
    ).filter(
        applies_to__in=["EMPLOYER", "BOTH"]
    )

    nssf_employer = calculate_capped_contribution(
        pensionable_pay,
        nssf_employer_rates,
    )

    # SHIF: select the income band that applies to this employee.
    shif_rates = get_statutory_rates(
        company, "SHIF", payroll_date
    ).filter(
        applies_to__in=["EMPLOYEE", "BOTH"]
    )

    shif = ZERO
    for rate in shif_rates:
        lower = Decimal(str(rate.lower_limit))
        upper = (
            Decimal(str(rate.upper_limit))
            if rate.upper_limit is not None
            else None
        )
        if gross_pay >= lower and (
            upper is None or gross_pay <= upper
        ):
            shif = money(
                percentage_amount(gross_pay, rate.rate)
                + money(rate.fixed_amount)
            )
            break

    # Affordable Housing Levy
    housing_employee_rates = get_statutory_rates(
        company, "HOUSING_LEVY", payroll_date
    ).filter(
        applies_to__in=["EMPLOYEE", "BOTH"]
    )

    housing_employee = ZERO
    if housing_employee_rates.exists():
        rate = housing_employee_rates.first()
        housing_employee = percentage_amount(
            gross_pay, rate.rate
        )

    housing_employer_rates = get_statutory_rates(
        company, "HOUSING_LEVY", payroll_date
    ).filter(
        applies_to__in=["EMPLOYER", "BOTH"]
    )

    housing_employer = ZERO
    if housing_employer_rates.exists():
        rate = housing_employer_rates.first()
        housing_employer = percentage_amount(
            gross_pay, rate.rate
        )

    # Qualifying statutory and pension deductions are considered
    # when determining taxable employment income.
    taxable_pay = max(
        gross_pay
        - nssf_employee
        - shif
        - housing_employee,
        ZERO,
    )

    paye_bands = get_statutory_rates(
        company, "PAYE", payroll_date
    )

    paye_before_relief = calculate_progressive_tax(
        taxable_pay,
        paye_bands,
    )

    personal_relief = ZERO
    if eligible_for_personal_relief:
        relief_rows = get_statutory_rates(
            company, "PERSONAL_RELIEF", payroll_date
        ).filter(
            applies_to__in=["EMPLOYEE", "BOTH"]
        )

        if relief_rows.exists():
            personal_relief = money(
                relief_rows.first().fixed_amount
            )

    paye = max(
        paye_before_relief - personal_relief,
        ZERO,
    )

    employee_total = money(
        nssf_employee
        + shif
        + housing_employee
        + paye
    )

    employer_total = money(
        nssf_employer + housing_employer
    )

    return {
        "gross_pay": gross_pay,
        "taxable_pay": money(taxable_pay),
        "nssf_employee": nssf_employee,
        "nssf_employer": nssf_employer,
        "shif": shif,
        "housing_levy_employee": housing_employee,
        "housing_levy_employer": housing_employer,
        "paye_before_relief": paye_before_relief,
        "personal_relief": personal_relief,
        "paye": money(paye),
        "employee_statutory_deductions": employee_total,
        "employer_statutory_contributions": employer_total,
        "net_pay_before_other_deductions": money(
            gross_pay - employee_total
        ),
    }
