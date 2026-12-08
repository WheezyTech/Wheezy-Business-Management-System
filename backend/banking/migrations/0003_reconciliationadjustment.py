import uuid

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("banking", "0002_bankreconciliation_adjusted_statement_balance"),
        ("finance", "0004_supplierpayment_supplierpaymentallocation_and_more"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="ReconciliationAdjustment",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4,
                        editable=False,
                        primary_key=True,
                        serialize=False,
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    "adjustment_type",
                    models.CharField(
                        choices=[
                            ("DEPOSIT_IN_TRANSIT", "Deposit in Transit"),
                            ("OUTSTANDING_PAYMENT", "Outstanding Payment"),
                            ("BANK_CHARGE", "Bank Charge"),
                            ("BANK_INTEREST", "Bank Interest"),
                        ],
                        max_length=30,
                    ),
                ),
                ("description", models.CharField(max_length=300)),
                ("amount", models.DecimalField(decimal_places=2, max_digits=16)),
                (
                    "counter_account",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="bank_reconciliation_adjustments",
                        to="finance.account",
                    ),
                ),
                (
                    "created_by",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="created_reconciliation_adjustments",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "journal_entry",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="reconciliation_adjustments",
                        to="finance.journalentry",
                    ),
                ),
                (
                    "journal_line",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="reconciliation_adjustments",
                        to="finance.journalline",
                    ),
                ),
                (
                    "reconciliation",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="adjustments",
                        to="banking.bankreconciliation",
                    ),
                ),
            ],
            options={
                "ordering": ["created_at"],
            },
        ),
        migrations.AddConstraint(
            model_name="reconciliationadjustment",
            constraint=models.CheckConstraint(
                condition=models.Q(("amount__gt", 0)),
                name="reconciliation_adjustment_amount_positive",
            ),
        ),
        migrations.AddConstraint(
            model_name="reconciliationadjustment",
            constraint=models.UniqueConstraint(
                fields=("journal_line",),
                condition=models.Q(("journal_line__isnull", False)),
                name="unique_bank_reconciliation_adjustment_line",
            ),
        ),
    ]
