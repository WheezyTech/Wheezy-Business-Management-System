
from rest_framework import serializers

from .models import (
    CRMAccount,
    Lead,
    CRMContact,
    Opportunity,
    CRMActivity,
    CRMFollowUp,
)


def validate_same_company(company_id, **related_objects):
    for field_name, obj in related_objects.items():
        if obj and str(obj.company_id) != str(company_id):
            raise serializers.ValidationError(
                {
                    field_name: (
                        "This record belongs to a different company."
                    )
                }
            )


class CRMAccountSerializer(serializers.ModelSerializer):
    owner_name = serializers.CharField(
        source="owner.full_name", read_only=True, default=""
    )

    class Meta:
        model = CRMAccount
        fields = "__all__"
        read_only_fields = (
            "id", "company", "created_at", "updated_at",
        )


class LeadSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(read_only=True)
    assigned_to_name = serializers.CharField(
        source="assigned_to.full_name", read_only=True, default=""
    )
    converted_account_name = serializers.CharField(
        source="converted_account.name", read_only=True, default=""
    )

    class Meta:
        model = Lead
        fields = "__all__"
        read_only_fields = (
            "id",
            "company",
            "status",
            "converted_account",
            "converted_at",
            "created_at",
            "updated_at",
        )

    def validate(self, attrs):
        if attrs.get("estimated_value", 0) < 0:
            raise serializers.ValidationError(
                {"estimated_value": "Estimated value cannot be negative."}
            )
        return attrs


class CRMContactSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(read_only=True)
    account_name = serializers.CharField(
        source="account.name", read_only=True, default=""
    )
    lead_name = serializers.CharField(
        source="lead.full_name", read_only=True, default=""
    )

    class Meta:
        model = CRMContact
        fields = "__all__"
        read_only_fields = (
            "id", "company", "created_at", "updated_at",
        )

    def validate(self, attrs):
        account = attrs.get("account", getattr(self.instance, "account", None))
        lead = attrs.get("lead", getattr(self.instance, "lead", None))

        if not account and not lead:
            raise serializers.ValidationError(
                "A contact must be linked to a lead or an account."
            )

        if account and lead:
            if account.company_id != lead.company_id:
                raise serializers.ValidationError(
                    "The account and lead must belong to the same company."
                )

        return attrs


class OpportunitySerializer(serializers.ModelSerializer):
    account_name = serializers.CharField(
        source="account.name", read_only=True
    )
    contact_name = serializers.CharField(
        source="primary_contact.full_name", read_only=True, default=""
    )
    assigned_to_name = serializers.CharField(
        source="assigned_to.full_name", read_only=True, default=""
    )

    class Meta:
        model = Opportunity
        fields = "__all__"
        read_only_fields = (
            "id",
            "company",
            "stage",
            "actual_close_date",
            "lost_reason",
            "created_at",
            "updated_at",
        )

    def validate(self, attrs):
        account = attrs.get("account", getattr(self.instance, "account", None))
        contact = attrs.get(
            "primary_contact",
            getattr(self.instance, "primary_contact", None),
        )

        if account and contact:
            if account.company_id != contact.company_id:
                raise serializers.ValidationError(
                    "The account and contact must belong to the same company."
                )
            if contact.account_id != account.id:
                raise serializers.ValidationError(
                    "The contact must be associated with the selected account."
                )

        return attrs


class CRMActivitySerializer(serializers.ModelSerializer):
    created_by_name = serializers.CharField(
        source="created_by.full_name", read_only=True, default=""
    )
    lead_name = serializers.CharField(
        source="lead.full_name", read_only=True, default=""
    )
    account_name = serializers.CharField(
        source="account.name", read_only=True, default=""
    )
    contact_name = serializers.CharField(
        source="contact.full_name", read_only=True, default=""
    )
    opportunity_title = serializers.CharField(
        source="opportunity.title", read_only=True, default=""
    )

    class Meta:
        model = CRMActivity
        fields = "__all__"
        read_only_fields = (
            "id", "company", "created_by", "created_at", "updated_at",
        )

    def validate(self, attrs):
        request = self.context.get("request")
        company_id = (
            getattr(self.instance, "company_id", None)
            or (
                request.data.get("company_id")
                or request.query_params.get("company_id")
                if request
                else None
            )
        )
        if not company_id:
            raise serializers.ValidationError(
                {"company_id": "A company is required."}
            )

        validate_same_company(
            company_id,
            lead=attrs.get("lead"),
            account=attrs.get("account"),
            contact=attrs.get("contact"),
            opportunity=attrs.get("opportunity"),
        )

        if not any(
            [
                attrs.get("lead", getattr(self.instance, "lead", None)),
                attrs.get("account", getattr(self.instance, "account", None)),
                attrs.get("contact", getattr(self.instance, "contact", None)),
                attrs.get(
                    "opportunity",
                    getattr(self.instance, "opportunity", None),
                ),
            ]
        ):
            raise serializers.ValidationError(
                "An activity must be linked to a CRM record."
            )

        return attrs


class CRMFollowUpSerializer(serializers.ModelSerializer):
    assigned_to_name = serializers.CharField(
        source="assigned_to.full_name", read_only=True, default=""
    )
    completed_by_name = serializers.CharField(
        source="completed_by.full_name", read_only=True, default=""
    )
    lead_name = serializers.CharField(
        source="lead.full_name", read_only=True, default=""
    )
    account_name = serializers.CharField(
        source="account.name", read_only=True, default=""
    )
    opportunity_title = serializers.CharField(
        source="opportunity.title", read_only=True, default=""
    )

    class Meta:
        model = CRMFollowUp
        fields = "__all__"
        read_only_fields = (
            "id",
            "company",
            "status",
            "completed_at",
            "completed_by",
            "created_at",
            "updated_at",
        )

    def validate(self, attrs):
        request = self.context.get("request")
        company_id = (
            getattr(self.instance, "company_id", None)
            or (
                request.data.get("company_id")
                or request.query_params.get("company_id")
                if request
                else None
            )
        )
        if not company_id:
            raise serializers.ValidationError(
                {"company_id": "A company is required."}
            )

        validate_same_company(
            company_id,
            lead=attrs.get("lead"),
            account=attrs.get("account"),
            opportunity=attrs.get("opportunity"),
        )

        if not any(
            [
                attrs.get("lead", getattr(self.instance, "lead", None)),
                attrs.get("account", getattr(self.instance, "account", None)),
                attrs.get(
                    "opportunity",
                    getattr(self.instance, "opportunity", None),
                ),
            ]
        ):
            raise serializers.ValidationError(
                "A follow-up must be linked to a lead, account or opportunity."
            )

        return attrs
