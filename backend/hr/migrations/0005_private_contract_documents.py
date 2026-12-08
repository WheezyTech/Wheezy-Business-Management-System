from django.core.files.storage import default_storage
from django.db import migrations, models, transaction

import hr.storage


def _move_contract_documents(
    apps,
    schema_editor,
    source_storage,
    destination_storage,
):
    contract_model = apps.get_model("hr", "EmploymentContract")
    database_alias = schema_editor.connection.alias

    contracts = (
        contract_model.objects.using(database_alias)
        .filter(document__isnull=False)
        .exclude(document="")
        .iterator()
    )

    for contract in contracts:
        old_name = contract.document.name
        with source_storage.open(old_name, "rb") as source_file:
            new_name = destination_storage.save(old_name, source_file)

        contract_model.objects.using(database_alias).filter(
            pk=contract.pk
        ).update(document=new_name)

        transaction.on_commit(
            lambda name=old_name: source_storage.delete(name),
            using=database_alias,
        )


def move_documents_to_private_storage(apps, schema_editor):
    _move_contract_documents(
        apps,
        schema_editor,
        default_storage,
        hr.storage.PrivateMediaStorage(),
    )


def move_documents_to_default_storage(apps, schema_editor):
    _move_contract_documents(
        apps,
        schema_editor,
        hr.storage.PrivateMediaStorage(),
        default_storage,
    )


class Migration(migrations.Migration):

    dependencies = [
        ("hr", "0004_leave_contract_integrity_constraints"),
    ]

    operations = [
        migrations.RunPython(
            move_documents_to_private_storage,
            move_documents_to_default_storage,
        ),
        migrations.AlterField(
            model_name="employmentcontract",
            name="document",
            field=models.FileField(
                blank=True,
                null=True,
                storage=hr.storage.PrivateMediaStorage(),
                upload_to="hr/contracts/",
            ),
        ),
    ]
