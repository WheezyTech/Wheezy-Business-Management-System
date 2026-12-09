
from django.core.exceptions import ValidationError
from django.db import transaction

from crm.models import Lead
from crm.services.audit import log_crm_action


LEAD_TRANSITIONS = {
    Lead.Status.NEW: {
        Lead.Status.CONTACTED,
        Lead.Status.QUALIFIED,
        Lead.Status.UNQUALIFIED,
        Lead.Status.LOST,
    },
    Lead.Status.CONTACTED: {
        Lead.Status.QUALIFIED,
        Lead.Status.UNQUALIFIED,
        Lead.Status.LOST,
    },
    Lead.Status.QUALIFIED: {
        Lead.Status.CONTACTED,
        Lead.Status.LOST,
    },
    Lead.Status.UNQUALIFIED: set(),
    Lead.Status.CONVERTED: set(),
    Lead.Status.LOST: set(),
}


@transaction.atomic
def change_lead_status(lead_id, new_status, user):
    lead = Lead.objects.select_for_update().get(pk=lead_id)

    if new_status not in Lead.Status.values:
        raise ValidationError("Invalid lead status.")

    if new_status not in LEAD_TRANSITIONS.get(lead.status, set()):
        raise ValidationError(
            f"Cannot change lead status from {lead.status} to {new_status}."
        )

    previous_status = lead.status
    lead.status = new_status
    lead.full_clean()
    lead.save(update_fields=["status", "updated_at"])

    log_crm_action(
        user=user,
        action="UPDATE",
        description=(
            f"Changed lead {lead.full_name} from "
            f"{previous_status} to {new_status}."
        ),
        obj=lead,
        metadata={
            "previous_status": previous_status,
            "new_status": new_status,
        },
    )

    return lead
