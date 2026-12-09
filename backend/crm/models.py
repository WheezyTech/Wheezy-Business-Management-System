
import uuid

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q
from django.utils import timezone

from organizations.models import Company


class TimeStampedModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class CRMAccount(TimeStampedModel):
    """A prospect or client organization managed by the CRM."""

    class AccountType(models.TextChoices):
        PROSPECT = "PROSPECT", "Prospect"
        CUSTOMER = "CUSTOMER", "Customer"
        PARTNER = "PARTNER", "Partner"
        SUPPLIER = "SUPPLIER", "Supplier"

    class Status(models.TextChoices):
        ACTIVE = "ACTIVE", "Active"
        INACTIVE = "INACTIVE", "Inactive"
        ON_HOLD = "ON_HOLD", "On hold"

    company = models.ForeignKey(
        Company, on_delete=models.PROTECT, related_name="crm_accounts"
    )
    name = models.CharField(max_length=200)
    account_type = models.CharField(
        max_length=20, choices=AccountType.choices, default=AccountType.PROSPECT
    )
    industry = models.CharField(max_length=120, blank=True)
    website = models.URLField(blank=True)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=30, blank=True)
    alternative_phone = models.CharField(max_length=30, blank=True)
    address = models.TextField(blank=True)
    country = models.CharField(max_length=100, default="Kenya")
    tax_number = models.CharField(max_length=100, blank=True)
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.ACTIVE
    )
    source = models.CharField(max_length=100, blank=True)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="owned_crm_accounts",
    )
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["name"]
        indexes = [
            models.Index(fields=["company", "account_type"]),
            models.Index(fields=["company", "status"]),
        ]

    def __str__(self):
        return self.name


class Lead(TimeStampedModel):
    """A potential customer who has not yet been converted into an account."""

    class Status(models.TextChoices):
        NEW = "NEW", "New"
        CONTACTED = "CONTACTED", "Contacted"
        QUALIFIED = "QUALIFIED", "Qualified"
        UNQUALIFIED = "UNQUALIFIED", "Unqualified"
        CONVERTED = "CONVERTED", "Converted"
        LOST = "LOST", "Lost"

    class Source(models.TextChoices):
        WEBSITE = "WEBSITE", "Website"
        REFERRAL = "REFERRAL", "Referral"
        SOCIAL_MEDIA = "SOCIAL_MEDIA", "Social media"
        EMAIL = "EMAIL", "Email"
        PHONE = "PHONE", "Phone"
        ADVERTISING = "ADVERTISING", "Advertising"
        WALK_IN = "WALK_IN", "Walk-in"
        OTHER = "OTHER", "Other"

    class Rating(models.TextChoices):
        HOT = "HOT", "Hot"
        WARM = "WARM", "Warm"
        COLD = "COLD", "Cold"

    company = models.ForeignKey(
        Company, on_delete=models.PROTECT, related_name="crm_leads"
    )
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    job_title = models.CharField(max_length=120, blank=True)
    organization_name = models.CharField(max_length=200, blank=True)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=30)
    alternative_phone = models.CharField(max_length=30, blank=True)
    source = models.CharField(
        max_length=20, choices=Source.choices, default=Source.OTHER
    )
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.NEW
    )
    rating = models.CharField(
        max_length=10, choices=Rating.choices, default=Rating.WARM
    )
    estimated_value = models.DecimalField(
        max_digits=14, decimal_places=2, default=0
    )
    currency_code = models.CharField(max_length=3, default="KES")
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_crm_leads",
    )
    description = models.TextField(blank=True)
    next_follow_up = models.DateTimeField(null=True, blank=True)
    converted_account = models.ForeignKey(
        CRMAccount,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="converted_leads",
    )
    converted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["company", "status"]),
            models.Index(fields=["company", "assigned_to"]),
            models.Index(fields=["company", "created_at"]),
        ]

    def clean(self):
        if self.converted_account_id:
            if self.converted_account.company_id != self.company_id:
                raise ValidationError(
                    {"converted_account": "Account must belong to the same company."}
                )
            if self.status != self.Status.CONVERTED:
                raise ValidationError(
                    {"status": "A lead linked to a converted account must be converted."}
                )

        if self.estimated_value < 0:
            raise ValidationError(
                {"estimated_value": "Estimated value cannot be negative."}
            )

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}".strip()

    def __str__(self):
        return self.full_name


class CRMContact(TimeStampedModel):
    """A person associated with a lead or client account."""

    company = models.ForeignKey(
        Company, on_delete=models.PROTECT, related_name="crm_contacts"
    )
    account = models.ForeignKey(
        CRMAccount,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="contacts",
    )
    lead = models.ForeignKey(
        Lead,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="contacts",
    )
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    job_title = models.CharField(max_length=120, blank=True)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=30, blank=True)
    alternative_phone = models.CharField(max_length=30, blank=True)
    is_primary = models.BooleanField(default=False)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["first_name", "last_name"]
        constraints = [
            models.CheckConstraint(
                condition=Q(account__isnull=False) | Q(lead__isnull=False),
                name="crm_contact_has_account_or_lead",
            ),
        ]
        indexes = [
            models.Index(fields=["company", "email"]),
        ]

    def clean(self):
        if self.account_id and self.account.company_id != self.company_id:
            raise ValidationError({"account": "Account belongs to another company."})

        if self.lead_id and self.lead.company_id != self.company_id:
            raise ValidationError({"lead": "Lead belongs to another company."})

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}".strip()

    def __str__(self):
        return self.full_name


class Opportunity(TimeStampedModel):
    """A potential sale being pursued by the sales team."""

    class Stage(models.TextChoices):
        QUALIFICATION = "QUALIFICATION", "Qualification"
        NEEDS_ANALYSIS = "NEEDS_ANALYSIS", "Needs analysis"
        PROPOSAL = "PROPOSAL", "Proposal"
        NEGOTIATION = "NEGOTIATION", "Negotiation"
        WON = "WON", "Won"
        LOST = "LOST", "Lost"

    company = models.ForeignKey(
        Company, on_delete=models.PROTECT, related_name="crm_opportunities"
    )
    account = models.ForeignKey(
        CRMAccount, on_delete=models.PROTECT, related_name="opportunities"
    )
    primary_contact = models.ForeignKey(
        CRMContact,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="opportunities",
    )
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    stage = models.CharField(
        max_length=30, choices=Stage.choices, default=Stage.QUALIFICATION
    )
    amount = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    currency_code = models.CharField(max_length=3, default="KES")
    probability = models.PositiveSmallIntegerField(default=10)
    expected_close_date = models.DateField(null=True, blank=True)
    actual_close_date = models.DateField(null=True, blank=True)
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_crm_opportunities",
    )
    lost_reason = models.TextField(blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["company", "stage"]),
            models.Index(fields=["company", "assigned_to"]),
            models.Index(fields=["company", "expected_close_date"]),
        ]

    def clean(self):
        if self.account_id and self.account.company_id != self.company_id:
            raise ValidationError({"account": "Account belongs to another company."})

        if (
            self.primary_contact_id
            and self.primary_contact.company_id != self.company_id
        ):
            raise ValidationError(
                {"primary_contact": "Contact belongs to another company."}
            )

        if self.amount < 0:
            raise ValidationError({"amount": "Amount cannot be negative."})

        if self.probability > 100:
            raise ValidationError({"probability": "Maximum probability is 100."})

    def __str__(self):
        return self.title


class CRMActivity(TimeStampedModel):
    """A record of a call, meeting, email, note or other CRM interaction."""

    class ActivityType(models.TextChoices):
        CALL = "CALL", "Call"
        EMAIL = "EMAIL", "Email"
        MEETING = "MEETING", "Meeting"
        NOTE = "NOTE", "Note"
        DEMONSTRATION = "DEMONSTRATION", "Demonstration"
        OTHER = "OTHER", "Other"

    company = models.ForeignKey(
        Company, on_delete=models.PROTECT, related_name="crm_activities"
    )
    lead = models.ForeignKey(
        Lead, on_delete=models.PROTECT, null=True, blank=True,
        related_name="activities"
    )
    account = models.ForeignKey(
        CRMAccount, on_delete=models.PROTECT, null=True, blank=True,
        related_name="activities"
    )
    contact = models.ForeignKey(
        CRMContact, on_delete=models.PROTECT, null=True, blank=True,
        related_name="activities"
    )
    opportunity = models.ForeignKey(
        Opportunity, on_delete=models.PROTECT, null=True, blank=True,
        related_name="activities"
    )
    activity_type = models.CharField(
        max_length=20, choices=ActivityType.choices
    )
    subject = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    activity_date = models.DateTimeField(default=timezone.now)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="created_crm_activities",
    )

    class Meta:
        ordering = ["-activity_date"]
        indexes = [
            models.Index(fields=["company", "activity_date"]),
            models.Index(fields=["company", "activity_type"]),
        ]

    def clean(self):
        related_objects = [
            self.lead,
            self.account,
            self.contact,
            self.opportunity,
        ]
        for obj in related_objects:
            if obj and obj.company_id != self.company_id:
                raise ValidationError(
                    "All CRM activity records must belong to the same company."
                )

        if not any(related_objects):
            raise ValidationError(
                "An activity must be linked to a lead, account, contact or opportunity."
            )

    def __str__(self):
        return self.subject


class CRMFollowUp(TimeStampedModel):
    """A task/reminder for the next action with a prospect or customer."""

    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        COMPLETED = "COMPLETED", "Completed"
        CANCELLED = "CANCELLED", "Cancelled"

    company = models.ForeignKey(
        Company, on_delete=models.PROTECT, related_name="crm_follow_ups"
    )
    lead = models.ForeignKey(
        Lead, on_delete=models.PROTECT, null=True, blank=True,
        related_name="follow_ups"
    )
    account = models.ForeignKey(
        CRMAccount, on_delete=models.PROTECT, null=True, blank=True,
        related_name="follow_ups"
    )
    opportunity = models.ForeignKey(
        Opportunity, on_delete=models.PROTECT, null=True, blank=True,
        related_name="follow_ups"
    )
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    due_at = models.DateTimeField()
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.PENDING
    )
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_crm_follow_ups",
    )
    completed_at = models.DateTimeField(null=True, blank=True)
    completed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="completed_crm_follow_ups",
    )

    class Meta:
        ordering = ["due_at"]
        indexes = [
            models.Index(fields=["company", "status", "due_at"]),
            models.Index(fields=["company", "assigned_to"]),
        ]

    def clean(self):
        related_objects = [self.lead, self.account, self.opportunity]
        for obj in related_objects:
            if obj and obj.company_id != self.company_id:
                raise ValidationError(
                    "Follow-up records must belong to the same company."
                )

        if not any(related_objects):
            raise ValidationError(
                "A follow-up must be linked to a lead, account or opportunity."
            )

        if self.status == self.Status.COMPLETED and not self.completed_at:
            raise ValidationError(
                {"completed_at": "Completed follow-ups require a completion time."}
            )

    def __str__(self):
        return self.title
