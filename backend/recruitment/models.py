
import uuid

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone
from django.utils.text import slugify

from organizations.models import Company, Department, Position
from hr.models import Employee


def applicant_document_path(instance, filename):
    return (
        f"recruitment/{instance.company_id}/applicants/"
        f"{instance.pk}/{filename}"
    )


def application_document_path(instance, filename):
    return (
        f"recruitment/{instance.company_id}/applications/"
        f"{instance.pk}/{filename}"
    )


class TimeStampedModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class JobPosting(TimeStampedModel):
    class EmploymentType(models.TextChoices):
        FULL_TIME = "FULL_TIME", "Full-time"
        PART_TIME = "PART_TIME", "Part-time"
        CONTRACT = "CONTRACT", "Contract"
        TEMPORARY = "TEMPORARY", "Temporary"
        INTERNSHIP = "INTERNSHIP", "Internship"
        CONSULTANCY = "CONSULTANCY", "Consultancy"

    class WorkMode(models.TextChoices):
        ON_SITE = "ON_SITE", "On-site"
        REMOTE = "REMOTE", "Remote"
        HYBRID = "HYBRID", "Hybrid"

    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        PENDING_APPROVAL = "PENDING_APPROVAL", "Pending approval"
        PUBLISHED = "PUBLISHED", "Published"
        CLOSED = "CLOSED", "Closed"
        ARCHIVED = "ARCHIVED", "Archived"

    company = models.ForeignKey(
        Company, on_delete=models.PROTECT, related_name="job_postings"
    )
    department = models.ForeignKey(
        Department,
        on_delete=models.PROTECT,
        related_name="job_postings",
        null=True,
        blank=True,
    )
    position = models.ForeignKey(
        Position,
        on_delete=models.PROTECT,
        related_name="job_postings",
        null=True,
        blank=True,
    )

    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=240, blank=True)
    reference_number = models.CharField(max_length=50)
    employment_type = models.CharField(
        max_length=20,
        choices=EmploymentType.choices,
        default=EmploymentType.FULL_TIME,
    )
    work_mode = models.CharField(
        max_length=20,
        choices=WorkMode.choices,
        default=WorkMode.ON_SITE,
    )
    location = models.CharField(max_length=200, blank=True)

    summary = models.CharField(max_length=500)
    description = models.TextField()
    responsibilities = models.TextField(blank=True)
    requirements = models.TextField(blank=True)
    qualifications = models.TextField(blank=True)

    salary_min = models.DecimalField(
        max_digits=14, decimal_places=2, null=True, blank=True
    )
    salary_max = models.DecimalField(
        max_digits=14, decimal_places=2, null=True, blank=True
    )
    salary_currency = models.CharField(max_length=3, default="KES")
    salary_visible = models.BooleanField(default=False)

    vacancies = models.PositiveIntegerField(default=1)
    application_deadline = models.DateField(null=True, blank=True)

    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.DRAFT
    )
    is_public = models.BooleanField(default=False)

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="created_job_postings",
    )
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="approved_job_postings",
        null=True,
        blank=True,
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    published_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["company", "reference_number"],
                name="recruitment_unique_job_reference",
            ),
            models.UniqueConstraint(
                fields=["company", "slug"],
                name="recruitment_unique_job_slug",
            ),
        ]
        indexes = [
            models.Index(fields=["company", "status"]),
            models.Index(fields=["status", "application_deadline"]),
        ]

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.title)[:190] or "job"
            self.slug = f"{base_slug}-{str(self.id)[:8]}"
        super().save(*args, **kwargs)

    def clean(self):
        errors = {}

        if self.department_id and self.department.company_id != self.company_id:
            errors["department"] = "Department must belong to this company."

        if self.position_id and self.position.company_id != self.company_id:
            errors["position"] = "Position must belong to this company."

        if (
            self.salary_min is not None
            and self.salary_max is not None
            and self.salary_min > self.salary_max
        ):
            errors["salary_max"] = "Maximum salary cannot be below minimum salary."

        if self.status == self.Status.PUBLISHED and not self.is_public:
            errors["is_public"] = "A published vacancy must be public."

        if errors:
            raise ValidationError(errors)

    @property
    def is_accepting_applications(self):
        return (
            self.status == self.Status.PUBLISHED
            and self.is_public
            and (
                self.application_deadline is None
                or self.application_deadline >= timezone.localdate()
            )
        )

    def __str__(self):
        return f"{self.reference_number} - {self.title}"


class Applicant(TimeStampedModel):
    company = models.ForeignKey(
        Company, on_delete=models.PROTECT, related_name="recruitment_applicants"
    )

    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    other_names = models.CharField(max_length=150, blank=True)
    email = models.EmailField()
    phone = models.CharField(max_length=30)
    alternative_phone = models.CharField(max_length=30, blank=True)
    address = models.TextField(blank=True)
    country = models.CharField(max_length=100, default="Kenya")

    linkedin_url = models.URLField(blank=True)
    portfolio_url = models.URLField(blank=True)
    resume = models.FileField(
        upload_to=applicant_document_path, blank=True, null=True
    )

    consent_given = models.BooleanField(default=False)
    consent_given_at = models.DateTimeField(null=True, blank=True)
    privacy_notice_version = models.CharField(max_length=30, blank=True)

    is_archived = models.BooleanField(default=False)

    class Meta:
        ordering = ["last_name", "first_name"]
        constraints = [
            models.UniqueConstraint(
                fields=["company", "email"],
                name="recruitment_unique_applicant_email",
            )
        ]
        indexes = [
            models.Index(fields=["company", "email"]),
            models.Index(fields=["company", "last_name", "first_name"]),
        ]

    def save(self, *args, **kwargs):
        self.email = self.email.strip().lower()
        if self.consent_given and not self.consent_given_at:
            self.consent_given_at = timezone.now()
        super().save(*args, **kwargs)

    @property
    def full_name(self):
        return " ".join(
            part for part in [self.first_name, self.other_names, self.last_name]
            if part
        )

    def __str__(self):
        return f"{self.full_name} ({self.email})"


class JobApplication(TimeStampedModel):
    class Status(models.TextChoices):
        SUBMITTED = "SUBMITTED", "Submitted"
        UNDER_REVIEW = "UNDER_REVIEW", "Under review"
        SHORTLISTED = "SHORTLISTED", "Shortlisted"
        INTERVIEW = "INTERVIEW", "Interview"
        OFFERED = "OFFERED", "Offer made"
        HIRED = "HIRED", "Hired"
        REJECTED = "REJECTED", "Rejected"
        WITHDRAWN = "WITHDRAWN", "Withdrawn"

    company = models.ForeignKey(
        Company, on_delete=models.PROTECT, related_name="job_applications"
    )
    job = models.ForeignKey(
        JobPosting, on_delete=models.PROTECT, related_name="applications"
    )
    applicant = models.ForeignKey(
        Applicant, on_delete=models.PROTECT, related_name="applications"
    )

    application_number = models.CharField(max_length=50, unique=True, blank=True)
    cover_letter = models.TextField(blank=True)
    resume = models.FileField(
        upload_to=application_document_path, blank=True, null=True
    )
    source = models.CharField(max_length=100, blank=True)

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.SUBMITTED,
    )
    applied_at = models.DateTimeField(default=timezone.now)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="reviewed_job_applications",
        null=True,
        blank=True,
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)

    internal_notes = models.TextField(blank=True)
    rejection_reason = models.TextField(blank=True)

    class Meta:
        ordering = ["-applied_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["job", "applicant"],
                name="recruitment_unique_job_applicant",
            ),
            models.UniqueConstraint(
                fields=["company", "application_number"],
                name="recruitment_unique_application_number",
            ),
        ]
        indexes = [
            models.Index(fields=["company", "status"]),
            models.Index(fields=["job", "status"]),
            models.Index(fields=["applicant", "applied_at"]),
        ]

    def save(self, *args, **kwargs):
        if not self.application_number:
            self.application_number = (
                f"APP-{timezone.now():%Y%m%d}-{str(self.id)[:8].upper()}"
            )
        super().save(*args, **kwargs)

    def clean(self):
        errors = {}

        if self.job_id and self.job.company_id != self.company_id:
            errors["job"] = "Job vacancy must belong to this company."

        if self.applicant_id and self.applicant.company_id != self.company_id:
            errors["applicant"] = "Applicant must belong to this company."

        if errors:
            raise ValidationError(errors)

    def __str__(self):
        return self.application_number


class ApplicationStageHistory(TimeStampedModel):
    application = models.ForeignKey(
        JobApplication,
        on_delete=models.PROTECT,
        related_name="stage_history",
    )
    previous_status = models.CharField(max_length=20, blank=True)
    new_status = models.CharField(
        max_length=20, choices=JobApplication.Status.choices
    )
    notes = models.TextField(blank=True)
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="recruitment_stage_changes",
        null=True,
        blank=True,
    )
    changed_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-changed_at"]

    def __str__(self):
        return f"{self.application.application_number}: {self.new_status}"


class Interview(TimeStampedModel):
    class Mode(models.TextChoices):
        IN_PERSON = "IN_PERSON", "In person"
        VIDEO = "VIDEO", "Video conference"
        PHONE = "PHONE", "Phone"

    class Status(models.TextChoices):
        SCHEDULED = "SCHEDULED", "Scheduled"
        COMPLETED = "COMPLETED", "Completed"
        CANCELLED = "CANCELLED", "Cancelled"
        RESCHEDULED = "RESCHEDULED", "Rescheduled"

    application = models.ForeignKey(
        JobApplication, on_delete=models.PROTECT, related_name="interviews"
    )
    interview_round = models.PositiveSmallIntegerField(default=1)
    title = models.CharField(max_length=150, default="Interview")
    scheduled_at = models.DateTimeField()
    duration_minutes = models.PositiveSmallIntegerField(default=60)

    mode = models.CharField(max_length=20, choices=Mode.choices)
    location = models.CharField(max_length=250, blank=True)
    meeting_link = models.URLField(blank=True)

    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.SCHEDULED
    )
    instructions = models.TextField(blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="created_recruitment_interviews",
    )

    class Meta:
        ordering = ["scheduled_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["application", "interview_round"],
                name="recruitment_unique_interview_round",
            )
        ]
        indexes = [
            models.Index(fields=["scheduled_at", "status"]),
        ]

    def __str__(self):
        return f"{self.application.application_number} - Round {self.interview_round}"


class InterviewPanelMember(TimeStampedModel):
    interview = models.ForeignKey(
        Interview, on_delete=models.PROTECT, related_name="panel_members"
    )
    interviewer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="recruitment_interviews",
    )
    is_lead = models.BooleanField(default=False)
    invitation_sent_at = models.DateTimeField(null=True, blank=True)
    confirmed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["interview", "interviewer"],
                name="recruitment_unique_interviewer_per_interview",
            )
        ]

    def __str__(self):
        return f"{self.interviewer_id} - {self.interview_id}"


class InterviewFeedback(TimeStampedModel):
    class Recommendation(models.TextChoices):
        STRONG_HIRE = "STRONG_HIRE", "Strong hire"
        HIRE = "HIRE", "Hire"
        HOLD = "HOLD", "Hold"
        REJECT = "REJECT", "Reject"

    interview = models.ForeignKey(
        Interview, on_delete=models.PROTECT, related_name="feedback"
    )
    interviewer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="submitted_interview_feedback",
    )
    score = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    recommendation = models.CharField(
        max_length=20, choices=Recommendation.choices
    )
    strengths = models.TextField(blank=True)
    concerns = models.TextField(blank=True)
    comments = models.TextField(blank=True)
    submitted_at = models.DateTimeField(default=timezone.now)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["interview", "interviewer"],
                name="recruitment_unique_interview_feedback",
            )
        ]

    def clean(self):
        if self.interview_id and self.interviewer_id:
            assigned = InterviewPanelMember.objects.filter(
                interview_id=self.interview_id,
                interviewer_id=self.interviewer_id,
            ).exists()
            if not assigned:
                raise ValidationError(
                    {"interviewer": "Only an assigned panel member can submit feedback."}
                )

    def __str__(self):
        return f"Feedback: {self.interview_id} - {self.interviewer_id}"


class JobOffer(TimeStampedModel):
    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        SENT = "SENT", "Sent"
        ACCEPTED = "ACCEPTED", "Accepted"
        DECLINED = "DECLINED", "Declined"
        WITHDRAWN = "WITHDRAWN", "Withdrawn"
        EXPIRED = "EXPIRED", "Expired"

    application = models.OneToOneField(
        JobApplication, on_delete=models.PROTECT, related_name="offer"
    )
    job_title = models.CharField(max_length=200)
    employment_type = models.CharField(max_length=20)
    salary_amount = models.DecimalField(max_digits=14, decimal_places=2)
    currency = models.CharField(max_length=3, default="KES")
    start_date = models.DateField()
    expiry_date = models.DateField(null=True, blank=True)

    terms = models.TextField(blank=True)
    document = models.FileField(
        upload_to="recruitment/offers/", blank=True, null=True
    )

    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.DRAFT
    )
    prepared_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="prepared_job_offers",
    )
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="approved_job_offers",
        null=True,
        blank=True,
    )
    sent_at = models.DateTimeField(null=True, blank=True)
    accepted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def clean(self):
        if self.expiry_date and self.expiry_date < timezone.localdate():
            if self.status == self.Status.SENT:
                raise ValidationError(
                    {"expiry_date": "A sent offer cannot have an expired date."}
                )

    def __str__(self):
        return f"Offer - {self.application.application_number}"


class RecruitmentOnboarding(TimeStampedModel):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        COMPLETED = "COMPLETED", "Completed"
        CANCELLED = "CANCELLED", "Cancelled"

    application = models.OneToOneField(
        JobApplication,
        on_delete=models.PROTECT,
        related_name="onboarding",
    )
    employee = models.OneToOneField(
        Employee,
        on_delete=models.PROTECT,
        related_name="recruitment_onboarding",
        null=True,
        blank=True,
    )
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.PENDING
    )
    initiated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="initiated_recruitment_onboarding",
    )
    completed_at = models.DateTimeField(null=True, blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-created_at"]

    def clean(self):
        if self.employee_id and self.application_id:
            if self.employee.company_id != self.application.company_id:
                raise ValidationError(
                    {"employee": "Employee and application must belong to the same company."}
                )

        if self.status == self.Status.COMPLETED:
            if not self.employee_id or not self.completed_at:
                raise ValidationError(
                    "Completed onboarding requires an employee and completion date."
                )

    def __str__(self):
        return f"Onboarding - {self.application.application_number}"
