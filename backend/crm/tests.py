from types import SimpleNamespace
from unittest.mock import patch

from django.test import SimpleTestCase

from crm.services.audit import log_crm_action


class CRMAuditTests(SimpleTestCase):
    @patch("crm.services.audit.AuditLog.objects.create")
    def test_log_crm_action_uses_actor_and_object_company(self, create):
        company = SimpleNamespace(pk="company-id")
        obj = SimpleNamespace(
            pk="object-id",
            company=company,
        )
        user = SimpleNamespace(pk="user-id")

        log_crm_action(
            user=user,
            action="UPDATE",
            description="Updated CRM record.",
            obj=obj,
            metadata={"source": "test"},
        )

        create.assert_called_once_with(
            company=company,
            actor=user,
            action="UPDATE",
            module="CRM",
            description="Updated CRM record.",
            object_type="SimpleNamespace",
            object_id="object-id",
            metadata={"source": "test"},
        )
