
from core.models import AuditLog


def log_crm_action(
    *,
    user,
    action,
    description,
    obj=None,
    company=None,
    metadata=None,
):
    if company is None and obj is not None:
        company = getattr(obj, "company", None)

    return AuditLog.objects.create(
        company=company,
        actor=user,
        action=action,
        module="CRM",
        description=description,
        object_type=obj.__class__.__name__ if obj else "CRM",
        object_id=str(obj.pk) if obj else "",
        metadata=metadata or {},
    )
