from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("hr", "0003_attendancerecord_schedule_day"),
    ]

    operations = [
        migrations.RemoveConstraint(
            model_name="leavebalance",
            name="leave_balance_used_nonnegative",
        ),
        migrations.AddConstraint(
            model_name="leavebalance",
            constraint=models.CheckConstraint(
                condition=(
                    models.Q(("entitled_days__gte", 0))
                    & models.Q(("carried_forward_days__gte", 0))
                    & models.Q(("used_days__gte", 0))
                ),
                name="leave_balance_values_nonnegative",
            ),
        ),
        migrations.AddConstraint(
            model_name="leavebalance",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    (
                        "used_days__lte",
                        models.F("entitled_days")
                        + models.F("carried_forward_days"),
                    )
                ),
                name="leave_balance_usage_within_entitlement",
            ),
        ),
        migrations.AddConstraint(
            model_name="leaverequest",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    ("end_date__gte", models.F("start_date"))
                ),
                name="leave_request_end_after_start",
            ),
        ),
        migrations.AddConstraint(
            model_name="leaverequest",
            constraint=models.CheckConstraint(
                condition=models.Q(("requested_days__gt", 0)),
                name="leave_request_days_positive",
            ),
        ),
        migrations.AddConstraint(
            model_name="employmentcontract",
            constraint=models.CheckConstraint(
                condition=models.Q(("salary_amount__gte", 0)),
                name="contract_salary_nonnegative",
            ),
        ),
        migrations.AddConstraint(
            model_name="employmentcontract",
            constraint=models.CheckConstraint(
                condition=(
                    models.Q(("end_date__isnull", True))
                    | models.Q(("end_date__gte", models.F("start_date")))
                ),
                name="contract_end_after_start",
            ),
        ),
    ]
