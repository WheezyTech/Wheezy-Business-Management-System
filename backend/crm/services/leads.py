
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from crm.models import Lead, CRMAccount, CRMContact
from crm.services.audit import log_crm_action


@transaction.atomic
def convert_lead_to_account(lead_id, user, *, account_type=None):
    lead = (
        Lead.objects
        .select_for_update()
        .select_related("company", "converted_account")
        .get(pk=lead_id)
    )

    if lead.status == Lead.Status.CONVERTED:
        raise ValidationError("This lead has already been converted.")

    if lead.status != Lead.Status.QUALIFIED:
        raise ValidationError(
            "Only qualified leads can be converted into accounts."
        )

    if lead.converted_account_id:
        raise ValidationError(
            "This lead is already linked to an account."
        )

    account_type = account_type or CRMAccount.AccountType.CUSTOMER

    valid_account_types = {
        CRMAccount.AccountType.PROSPECT,
        CRMAccount.AccountType.CUSTOMER,
        CRMAccount.AccountType.PARTNER,
        CRMAccount.AccountType.SUPPLIER,
    }

    if account_type not in valid_account_types:
        raise ValidationError("Invalid CRM account type.")

    account_name = (
        lead.organization_name.strip()
        if lead.organization_name.strip()
        else lead.full_name
    )

    account = CRMAccount(
        company=lead.company,
        name=account_name,
        account_type=account_type,
        email=lead.email,
        phone=lead.phone,
        alternative_phone=lead.alternative_phone,
        source=lead.get_source_display(),
        owner=lead.assigned_to or user,
        notes=lead.description,
    )
    account.full_clean()
    account.save()

    # Preserve existing contact records and associate them with the account.
    CRMContact.objects.filter(
        lead=lead,
        company=lead.company,
        account__isnull=True,
    ).update(account=account)

    # Create a primary contact if no contact was already recorded.
    if not CRMContact.objects.filter(
        lead=lead,
        account=account,
    ).exists():
        contact = CRMContact(
            company=lead.company,
            account=account,
            lead=lead,
            first_name=lead.first_name,
            last_name=lead.last_name,
            job_title=lead.job_title,
            email=lead.email,
            phone=lead.phone,
            alternative_phone=lead.alternative_phone,
            is_primary=True,
        )
        contact.full_clean()
        contact.save()

    lead.status = Lead.Status.CONVERTED
    lead.converted_account = account
    lead.converted_at = timezone.now()
    lead.save(
        update_fields=[
            "status",
            "converted_account",
            "converted_at",
            "updated_at",
        ]
    )

    log_crm_action(
        user=user,
        action="UPDATE",
        company=lead.company,
        description=f"Converted lead {lead.full_name} to account {account.name}.",
        obj=lead,
        metadata={
            "account_id": str(account.pk),
            "account_name": account.name,
        },
    )

    return account
