
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from crm.models import CRMFollowUp
from crm.services.audit import log_crm_action


@transaction.atomic
def complete_follow_up(follow_up_id, user):
    follow_up = (
        CRMFollowUp.objects
        .select_for_update()
        .get(pk=follow_up_id)
    )

    if follow_up.status != CRMFollowUp.Status.PENDING:
        raise ValidationError("Only pending follow-ups can be completed.")

    follow_up.status = CRMFollowUp.Status.COMPLETED
    follow_up.completed_at = timezone.now()
    follow_up.completed_by = user

    follow_up.save(
        update_fields=[
            "status",
            "completed_at",
            "completed_by",
            "updated_at",
        ]
    )

    log_crm_action(
        user=user,
        action="UPDATE",
        company=follow_up.company,
        description=f"Completed follow-up {follow_up.title}.",
        obj=follow_up,
    )

    return follow_up


@transaction.atomic
def cancel_follow_up(follow_up_id, user=None):
    follow_up = (
        CRMFollowUp.objects
        .select_for_update()
        .get(pk=follow_up_id)
    )

    if follow_up.status != CRMFollowUp.Status.PENDING:
        raise ValidationError("Only pending follow-ups can be cancelled.")

    follow_up.status = CRMFollowUp.Status.CANCELLED
    follow_up.save(update_fields=["status", "updated_at"])

    if user is not None:
        log_crm_action(
            user=user,
            action="UPDATE",
            company=follow_up.company,
            description=f"Cancelled follow-up {follow_up.title}.",
            obj=follow_up,
        )

    return follow_up
