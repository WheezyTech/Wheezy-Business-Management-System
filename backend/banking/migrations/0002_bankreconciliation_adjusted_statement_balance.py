from decimal import Decimal

from django.db import migrations, models


def copy_statement_balance(apps, schema_editor):
    BankReconciliation = apps.get_model("banking", "BankReconciliation")
    BankReconciliation.objects.all().update(
        adjusted_statement_balance=models.F("statement_balance"),
    )


class Migration(migrations.Migration):

    dependencies = [
        ("banking", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="bankreconciliation",
            name="adjusted_statement_balance",
            field=models.DecimalField(
                decimal_places=2,
                default=Decimal("0.00"),
                max_digits=16,
            ),
        ),
        migrations.RunPython(
            copy_statement_balance,
            migrations.RunPython.noop,
        ),
    ]
