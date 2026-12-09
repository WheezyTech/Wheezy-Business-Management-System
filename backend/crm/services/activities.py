
from django.core.exceptions import ValidationError
from django.utils import timezone

from crm.models import (
    CRMActivity,
    Lead,
    CRMAccount,
    CRMContact,
    Opportunity,
)
from crm.services.audit import log_crm_action


def create_crm_activity(
    *,
    company,
    user,
    activity_type,
    subject,
    description="",
    activity_date=None,
    lead_id=None,
    account_id=None,
    contact_id=None,
    opportunity_id=None,
):
    activity = CRMActivity(
        company=company,
        created_by=user,
        activity_type=activity_type,
        subject=subject,
        description=description,
        activity_date=activity_date or timezone.now(),
        lead_id=lead_id,
        account_id=account_id,
        contact_id=contact_id,
        opportunity_id=opportunity_id,
    )

    activity.full_clean()
    activity.save()

    log_crm_action(
        user=user,
        action="CREATE",
        company=company,
        description=f"Created CRM activity {activity.subject}.",
        obj=activity,
    )

    return activity
