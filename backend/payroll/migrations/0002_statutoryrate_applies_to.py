from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("payroll", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="statutoryrate",
            name="applies_to",
            field=models.CharField(
                choices=[
                    ("EMPLOYEE", "Employee"),
                    ("EMPLOYER", "Employer"),
                    ("BOTH", "Both"),
                ],
                default="EMPLOYEE",
                max_length=20,
            ),
        ),
    ]
