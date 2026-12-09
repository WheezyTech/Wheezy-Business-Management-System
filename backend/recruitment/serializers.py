
from rest_framework import serializers

from .models import (
    JobPosting,
    Applicant,
    JobApplication,
    ApplicationStageHistory,
    Interview,
    InterviewPanelMember,
    InterviewFeedback,
    JobOffer,
    RecruitmentOnboarding,
)


# =========================================================
# PUBLIC CAREERS PORTAL SERIALIZERS
# These serializers must never expose internal HR information.
# =========================================================

class PublicJobPostingSerializer(serializers.ModelSerializer):
    company_name = serializers.CharField(source="company.name", read_only=True)
    department_name = serializers.CharField(
        source="department.name", read_only=True
    )
    position_title = serializers.CharField(
        source="position.title", read_only=True
    )

    class Meta:
        model = JobPosting
        fields = [
            "id",
            "company_name",
            "title",
            "slug",
            "reference_number",
            "department_name",
            "position_title",
            "employment_type",
            "work_mode",
            "location",
            "summary",
            "description",
            "responsibilities",
            "requirements",
            "qualifications",
            "salary_min",
            "salary_max",
            "salary_currency",
            "salary_visible",
            "application_deadline",
            "published_at",
        ]
        read_only_fields = fields

    def to_representation(self, instance):
        data = super().to_representation(instance)

        if not instance.salary_visible:
            data["salary_min"] = None
            data["salary_max"] = None

        return data


class PublicApplicationSubmissionSerializer(serializers.Serializer):
    first_name = serializers.CharField(max_length=100)
    last_name = serializers.CharField(max_length=100)
    other_names = serializers.CharField(
        max_length=150, required=False, allow_blank=True
    )
    email = serializers.EmailField()
    phone = serializers.CharField(max_length=30)
    alternative_phone = serializers.CharField(
        max_length=30, required=False, allow_blank=True
    )
    address = serializers.CharField(required=False, allow_blank=True)
    country = serializers.CharField(max_length=100, default="Kenya")

    linkedin_url = serializers.URLField(required=False, allow_blank=True)
    portfolio_url = serializers.URLField(required=False, allow_blank=True)

    cover_letter = serializers.CharField(
        required=False, allow_blank=True
    )
    resume = serializers.FileField(required=False, allow_null=True)

    consent_given = serializers.BooleanField()
    privacy_notice_version = serializers.CharField(max_length=30)

    def validate_consent_given(self, value):
        if value is not True:
            raise serializers.ValidationError(
                "You must accept the recruitment privacy notice."
            )
        return value

    def validate_resume(self, value):
        if value:
            allowed_extensions = (".pdf", ".doc", ".docx")
            filename = value.name.lower()

            if not filename.endswith(allowed_extensions):
                raise serializers.ValidationError(
                    "Upload a PDF, DOC or DOCX CV."
                )

            if value.size > 5 * 1024 * 1024:
                raise serializers.ValidationError(
                    "CV file cannot exceed 5 MB."
                )

        return value

    def validate(self, attrs):
        attrs["email"] = attrs["email"].strip().lower()
        return attrs


# =========================================================
# INTERNAL VACANCY MANAGEMENT
# =========================================================

class JobPostingInternalSerializer(serializers.ModelSerializer):
    company_name = serializers.CharField(
        source="company.name", read_only=True
    )
    department_name = serializers.CharField(
        source="department.name", read_only=True
    )
    position_title = serializers.CharField(
        source="position.title", read_only=True
    )
    created_by_name = serializers.CharField(
        source="created_by.full_name", read_only=True
    )
    approved_by_name = serializers.CharField(
        source="approved_by.full_name",
        read_only=True,
        allow_null=True,
    )

    class Meta:
        model = JobPosting
        fields = "__all__"
        read_only_fields = [
            "id",
            "slug",
            "created_by",
            "approved_by",
            "approved_at",
            "published_at",
            "status",
            "is_public",
            "created_at",
            "updated_at",
        ]

    def validate(self, attrs):
        company = attrs.get(
            "company",
            getattr(self.instance, "company", None),
        )
        department = attrs.get(
            "department",
            getattr(self.instance, "department", None),
        )
        position = attrs.get(
            "position",
            getattr(self.instance, "position", None),
        )

        if department and company and department.company_id != company.id:
            raise serializers.ValidationError({
                "department": "Department must belong to the selected company."
            })

        if position and company and position.company_id != company.id:
            raise serializers.ValidationError({
                "position": "Position must belong to the selected company."
            })

        return attrs


# =========================================================
# INTERNAL APPLICANT SERIALIZERS
# =========================================================

class ApplicantInternalSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(read_only=True)

    class Meta:
        model = Applicant
        fields = "__all__"
        read_only_fields = [
            "id",
            "company",
            "consent_given_at",
            "created_at",
            "updated_at",
        ]


class ApplicantSummarySerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(read_only=True)

    class Meta:
        model = Applicant
        fields = [
            "id",
            "first_name",
            "last_name",
            "other_names",
            "full_name",
            "email",
            "phone",
            "country",
        ]


# =========================================================
# APPLICATION SERIALIZERS
# =========================================================

class ApplicationStageHistorySerializer(serializers.ModelSerializer):
    changed_by_name = serializers.CharField(
        source="changed_by.full_name",
        read_only=True,
        allow_null=True,
    )

    class Meta:
        model = ApplicationStageHistory
        fields = "__all__"
        read_only_fields = ["id", "changed_at"]


class JobApplicationInternalSerializer(serializers.ModelSerializer):
    applicant_details = ApplicantSummarySerializer(
        source="applicant", read_only=True
    )
    job_title = serializers.CharField(
        source="job.title", read_only=True
    )
    stage_history = ApplicationStageHistorySerializer(
        many=True, read_only=True
    )
    reviewed_by_name = serializers.CharField(
        source="reviewed_by.full_name",
        read_only=True,
        allow_null=True,
    )

    class Meta:
        model = JobApplication
        fields = "__all__"
        read_only_fields = [
            "id",
            "company",
            "application_number",
            "applicant",
            "job",
            "applied_at",
            "reviewed_by",
            "reviewed_at",
            "created_at",
            "updated_at",
        ]


# =========================================================
# INTERVIEW SERIALIZERS
# =========================================================

class InterviewPanelMemberSerializer(serializers.ModelSerializer):
    interviewer_name = serializers.CharField(
        source="interviewer.full_name", read_only=True
    )
    interviewer_email = serializers.EmailField(
        source="interviewer.email", read_only=True
    )

    class Meta:
        model = InterviewPanelMember
        fields = [
            "id",
            "interview",
            "interviewer",
            "interviewer_name",
            "interviewer_email",
            "is_lead",
            "invitation_sent_at",
            "confirmed_at",
        ]
        read_only_fields = [
            "id",
            "invitation_sent_at",
            "confirmed_at",
        ]


class InterviewInternalSerializer(serializers.ModelSerializer):
    application_number = serializers.CharField(
        source="application.application_number", read_only=True
    )
    applicant_name = serializers.CharField(
        source="application.applicant.full_name", read_only=True
    )
    panel_members = InterviewPanelMemberSerializer(
        many=True, read_only=True
    )

    class Meta:
        model = Interview
        fields = "__all__"
        read_only_fields = [
            "id",
            "created_by",
            "created_at",
            "updated_at",
        ]


class InterviewFeedbackSerializer(serializers.ModelSerializer):
    interviewer_name = serializers.CharField(
        source="interviewer.full_name", read_only=True
    )

    class Meta:
        model = InterviewFeedback
        fields = "__all__"
        read_only_fields = [
            "id",
            "interviewer",
            "submitted_at",
            "created_at",
            "updated_at",
        ]


# =========================================================
# JOB OFFER SERIALIZERS
# =========================================================

class JobOfferInternalSerializer(serializers.ModelSerializer):
    application_number = serializers.CharField(
        source="application.application_number", read_only=True
    )
    applicant_name = serializers.CharField(
        source="application.applicant.full_name", read_only=True
    )
    prepared_by_name = serializers.CharField(
        source="prepared_by.full_name", read_only=True
    )
    approved_by_name = serializers.CharField(
        source="approved_by.full_name",
        read_only=True,
        allow_null=True,
    )

    class Meta:
        model = JobOffer
        fields = "__all__"
        read_only_fields = [
            "id",
            "prepared_by",
            "approved_by",
            "sent_at",
            "accepted_at",
            "created_at",
            "updated_at",
        ]


# =========================================================
# ONBOARDING SERIALIZER
# =========================================================

class RecruitmentOnboardingSerializer(serializers.ModelSerializer):
    application_number = serializers.CharField(
        source="application.application_number", read_only=True
    )
    employee_name = serializers.CharField(
        source="employee.first_name", read_only=True, allow_null=True
    )
    employee_number = serializers.CharField(
        source="employee.employee_number", read_only=True, allow_null=True
    )
    initiated_by_name = serializers.CharField(
        source="initiated_by.full_name", read_only=True
    )

    class Meta:
        model = RecruitmentOnboarding
        fields = "__all__"
        read_only_fields = [
            "id",
            "initiated_by",
            "completed_at",
            "created_at",
            "updated_at",
        ]
