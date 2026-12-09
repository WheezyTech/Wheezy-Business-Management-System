
from django.contrib import admin

from .models import (
    CRMAccount,
    Lead,
    CRMContact,
    Opportunity,
    CRMActivity,
    CRMFollowUp,
)


@admin.register(CRMAccount)
class CRMAccountAdmin(admin.ModelAdmin):
    list_display = ("name", "account_type", "industry", "phone", "status", "company")
    list_filter = ("account_type", "status", "company")
    search_fields = ("name", "email", "phone", "tax_number")


@admin.register(Lead)
class LeadAdmin(admin.ModelAdmin):
    list_display = (
        "first_name", "last_name", "organization_name",
        "phone", "status", "rating", "assigned_to", "company",
    )
    list_filter = ("status", "rating", "source", "company")
    search_fields = ("first_name", "last_name", "email", "phone", "organization_name")


@admin.register(CRMContact)
class CRMContactAdmin(admin.ModelAdmin):
    list_display = ("first_name", "last_name", "email", "phone", "account", "company")
    list_filter = ("company", "is_primary")
    search_fields = ("first_name", "last_name", "email", "phone")


@admin.register(Opportunity)
class OpportunityAdmin(admin.ModelAdmin):
    list_display = (
        "title", "account", "stage", "amount",
        "currency_code", "probability", "expected_close_date", "assigned_to",
    )
    list_filter = ("stage", "company", "currency_code")
    search_fields = ("title", "account__name")


@admin.register(CRMActivity)
class CRMActivityAdmin(admin.ModelAdmin):
    list_display = ("subject", "activity_type", "activity_date", "created_by", "company")
    list_filter = ("activity_type", "company")
    search_fields = ("subject", "description")


@admin.register(CRMFollowUp)
class CRMFollowUpAdmin(admin.ModelAdmin):
    list_display = ("title", "due_at", "status", "assigned_to", "company")
    list_filter = ("status", "company")
    search_fields = ("title", "description")

