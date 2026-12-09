
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from crm.models import Opportunity
from crm.services.audit import log_crm_action


ALLOWED_STAGE_TRANSITIONS = {
    Opportunity.Stage.QUALIFICATION: {
        Opportunity.Stage.NEEDS_ANALYSIS,
        Opportunity.Stage.LOST,
    },
    Opportunity.Stage.NEEDS_ANALYSIS: {
        Opportunity.Stage.PROPOSAL,
        Opportunity.Stage.LOST,
    },
    Opportunity.Stage.PROPOSAL: {
        Opportunity.Stage.NEGOTIATION,
        Opportunity.Stage.LOST,
    },
    Opportunity.Stage.NEGOTIATION: {
        Opportunity.Stage.WON,
        Opportunity.Stage.LOST,
    },
    Opportunity.Stage.WON: set(),
    Opportunity.Stage.LOST: set(),
}


@transaction.atomic
def change_opportunity_stage(
    opportunity_id,
    new_stage,
    user,
    *,
    lost_reason="",
):
    opportunity = (
        Opportunity.objects
        .select_for_update()
        .select_related("company", "account")
        .get(pk=opportunity_id)
    )

    if new_stage not in Opportunity.Stage.values:
        raise ValidationError("Invalid opportunity stage.")

    old_stage = opportunity.stage
    allowed = ALLOWED_STAGE_TRANSITIONS.get(old_stage, set())

    if new_stage not in allowed:
        raise ValidationError(
            f"Cannot move an opportunity from "
            f"{old_stage} to {new_stage}."
        )

    if new_stage == Opportunity.Stage.LOST and not lost_reason.strip():
        raise ValidationError(
            {"lost_reason": "Provide a reason when marking an opportunity as lost."}
        )

    opportunity.stage = new_stage

    if new_stage == Opportunity.Stage.WON:
        opportunity.actual_close_date = timezone.now().date()
        opportunity.lost_reason = ""

    elif new_stage == Opportunity.Stage.LOST:
        opportunity.actual_close_date = timezone.now().date()
        opportunity.lost_reason = lost_reason.strip()

    opportunity.full_clean()
    opportunity.save(
        update_fields=[
            "stage",
            "actual_close_date",
            "lost_reason",
            "updated_at",
        ]
    )

    log_crm_action(
        user=user,
        action="UPDATE",
        company=opportunity.company,
        description=f"Changed opportunity {opportunity.title} from {old_stage} to {new_stage}.",
        obj=opportunity,
        metadata={
            "old_stage": old_stage,
            "new_stage": new_stage,
        },
    )

    return opportunity
