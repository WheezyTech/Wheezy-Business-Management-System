
import uuid

from django.conf import settings
from django.db import models
from django.db.models import Q


class SystemSetting(models.Model):
    """
    Stores non-secret system and company configuration.
    Never store passwords, API keys or private credentials here.
    """

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    company = models.ForeignKey(
        "organizations.Company",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="system_settings"
    )

    key = models.CharField(max_length=150)
    value = models.JSONField(default=dict, blank=True)
    description = models.TextField(blank=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["key"],
                condition=Q(company__isnull=True),
                name="unique_global_setting_key"
            ),
            models.UniqueConstraint(
                fields=["company", "key"],
                condition=Q(company__isnull=False),
                name="unique_company_setting_key"
            )
        ]

    def __str__(self):
        return self.key


class AuditLog(models.Model):
    """
    Records important actions performed in WBMS.
    """

    class Action(models.TextChoices):
        CREATE = "CREATE", "Create"
        UPDATE = "UPDATE", "Update"
        DELETE = "DELETE", "Delete"
        LOGIN = "LOGIN", "Login"
        LOGOUT = "LOGOUT", "Logout"
        ACCESS = "ACCESS", "Access"
        APPROVE = "APPROVE", "Approve"
        REJECT = "REJECT", "Reject"
        EXPORT = "EXPORT", "Export"
        OTHER = "OTHER", "Other"

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    company = models.ForeignKey(
        "organizations.Company",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="audit_logs"
    )

    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="audit_logs"
    )

    action = models.CharField(
        max_length=20,
        choices=Action.choices
    )

    module = models.CharField(max_length=100)

    description = models.TextField(blank=True)

    object_type = models.CharField(max_length=150, blank=True)
    object_id = models.CharField(max_length=100, blank=True)

    ip_address = models.GenericIPAddressField(
        null=True,
        blank=True
    )

    user_agent = models.TextField(blank=True)

    metadata = models.JSONField(default=dict, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(
                fields=["company", "-created_at"],
                name="audit_company_date_idx"
            ),
            models.Index(
                fields=["actor", "-created_at"],
                name="audit_actor_date_idx"
            ),
            models.Index(
                fields=["module", "action"],
                name="audit_module_action_idx"
            )
        ]

    def __str__(self):
        return f"{self.action} - {self.module}"
