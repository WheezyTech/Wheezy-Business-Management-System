
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.dateparse import parse_datetime

from rest_framework import generics, serializers, status
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions.rbac import (
    HasModulePermission,
    filter_queryset_by_permission,
    user_can_access_company,
)

from organizations.models import Company
from hr.models import Employee

from .models import (
    JobPosting,
    Applicant,
    JobApplication,
    Interview,
    InterviewPanelMember,
    InterviewFeedback,
    JobOffer,
    RecruitmentOnboarding,
)

from .serializers import (
    PublicJobPostingSerializer,
    PublicApplicationSubmissionSerializer,
    JobPostingInternalSerializer,
    ApplicantInternalSerializer,
    ApplicantSummarySerializer,
    JobApplicationInternalSerializer,
    InterviewInternalSerializer,
    InterviewFeedbackSerializer,
    JobOfferInternalSerializer,
    RecruitmentOnboardingSerializer,
)

from .services import (
    submit_job_for_approval,
    publish_job,
    close_job,
    submit_application,
    change_application_status,
    schedule_interview,
    submit_interview_feedback,
    create_job_offer,
    send_job_offer,
    complete_recruitment_onboarding,
)


# =========================================================
# COMMON HELPERS
# =========================================================

def require_company_permission(user, permission, company_id):
    if not user_can_access_company(user, permission, company_id):
        raise PermissionDenied(
            "You are not authorized to perform this operation "
            "for this company."
        )


def run_recruitment_service(function, *args, **kwargs):
    try:
        return function(*args, **kwargs)
    except DjangoValidationError as error:
        if hasattr(error, "message_dict"):
            raise ValidationError(error.message_dict)
        raise ValidationError(error.messages)


def get_company_id_from_request(request):
    company_id = (
        request.data.get("company")
        or request.query_params.get("company")
    )

    if not company_id:
        raise ValidationError({
            "company": "A company ID is required."
        })

    return company_id


def scoped_queryset(queryset, user, permission, company_field="company_id"):
    return filter_queryset_by_permission(
        queryset,
        user,
        permission,
        company_field=company_field,
    )


# =========================================================
# PUBLIC CAREERS PORTAL
# =========================================================

class PublicJobListView(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = PublicJobPostingSerializer

    def get_queryset(self):
        queryset = JobPosting.objects.filter(
            status=JobPosting.Status.PUBLISHED,
            is_public=True,
        ).select_related(
            "company",
            "department",
            "position",
        )

        company_id = self.request.query_params.get("company")

        if company_id:
            queryset = queryset.filter(company_id=company_id)

        department_id = self.request.query_params.get("department")

        if department_id:
            queryset = queryset.filter(department_id=department_id)

        employment_type = self.request.query_params.get("employment_type")

        if employment_type:
            queryset = queryset.filter(
                employment_type=employment_type.upper()
            )

        work_mode = self.request.query_params.get("work_mode")

        if work_mode:
            queryset = queryset.filter(work_mode=work_mode.upper())

        queryset = queryset.filter(
            application_deadline__isnull=True
        ) | queryset.filter(
            application_deadline__gte=timezone.localdate()
        )

        return queryset.order_by("-published_at")


class PublicJobDetailView(generics.RetrieveAPIView):
    permission_classes = [AllowAny]
    serializer_class = PublicJobPostingSerializer
    lookup_field = "slug"

    def get_queryset(self):
        return JobPosting.objects.filter(
            status=JobPosting.Status.PUBLISHED,
            is_public=True,
        ).select_related(
            "company",
            "department",
            "position",
        )


class PublicApplicationSubmitView(APIView):
    permission_classes = [AllowAny]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request, job_id):
        serializer = PublicApplicationSubmissionSerializer(
            data=request.data
        )
        serializer.is_valid(raise_exception=True)

        data = serializer.validated_data.copy()

        applicant_data = {
            key: data[key]
            for key in [
                "first_name",
                "last_name",
                "other_names",
                "email",
                "phone",
                "alternative_phone",
                "address",
                "country",
                "linkedin_url",
                "portfolio_url",
                "consent_given",
            ]
            if key in data
        }

        application = run_recruitment_service(
            submit_application,
            job_id,
            applicant_data,
            cover_letter=data.get("cover_letter", ""),
            resume=data.get("resume"),
            source="CAREERS_PORTAL",
            privacy_notice_version=data["privacy_notice_version"],
        )

        return Response(
            {
                "detail": "Your application has been received.",
                "application_number": application.application_number,
                "status": application.status,
                "applied_at": application.applied_at,
            },
            status=status.HTTP_201_CREATED,
        )


# =========================================================
# INTERNAL JOB VACANCIES
# =========================================================

class JobPostingListCreateView(generics.ListCreateAPIView):
    serializer_class = JobPostingInternalSerializer
    permission_classes = [HasModulePermission]

    parser_classes = [JSONParser, MultiPartParser, FormParser]

    permission_map = {
        "GET": "recruitment_job_view",
        "POST": "recruitment_job_manage",
    }

    def get_queryset(self):
        permission = (
            "recruitment_job_view"
            if self.request.method == "GET"
            else "recruitment_job_manage"
        )

        queryset = JobPosting.objects.select_related(
            "company",
            "department",
            "position",
            "created_by",
            "approved_by",
        )

        queryset = scoped_queryset(
            queryset,
            self.request.user,
            permission,
        )

        company_id = self.request.query_params.get("company")
        status_filter = self.request.query_params.get("status")

        if company_id:
            queryset = queryset.filter(company_id=company_id)

        if status_filter:
            queryset = queryset.filter(status=status_filter.upper())

        return queryset.order_by("-created_at")

    def perform_create(self, serializer):
        company = serializer.validated_data.get("company")

        if not company:
            raise ValidationError({
                "company": "A company must be selected."
            })

        require_company_permission(
            self.request.user,
            "recruitment_job_manage",
            company.pk,
        )

        # Vacancies must enter the workflow as drafts.
        job = serializer.save(
            created_by=self.request.user,
            status=JobPosting.Status.DRAFT,
            is_public=False,
        )

        job.full_clean()
        job.save()


class JobPostingDetailView(generics.RetrieveUpdateAPIView):
    serializer_class = JobPostingInternalSerializer
    permission_classes = [HasModulePermission]

    permission_map = {
        "GET": "recruitment_job_view",
        "PUT": "recruitment_job_manage",
        "PATCH": "recruitment_job_manage",
    }

    def get_queryset(self):
        permission = (
            "recruitment_job_view"
            if self.request.method == "GET"
            else "recruitment_job_manage"
        )

        return scoped_queryset(
            JobPosting.objects.select_related(
                "company",
                "department",
                "position",
                "created_by",
                "approved_by",
            ),
            self.request.user,
            permission,
        )

    def perform_update(self, serializer):
        job = self.get_object()

        require_company_permission(
            self.request.user,
            "recruitment_job_manage",
            job.company_id,
        )

        if job.status not in [
            JobPosting.Status.DRAFT,
            JobPosting.Status.PENDING_APPROVAL,
        ]:
            raise ValidationError(
                "Only draft or pending vacancies can be edited."
            )

        updated_job = serializer.save(
            company=job.company,
            created_by=job.created_by,
        )

        updated_job.full_clean()
        updated_job.save()


# =========================================================
# VACANCY WORKFLOW ACTIONS
# =========================================================

class JobPostingActionView(APIView):
    permission_classes = [HasModulePermission]

    permission_map = {
        "POST": "recruitment_job_manage",
    }

    def post(self, request, pk, action):
        jobs = scoped_queryset(
            JobPosting.objects.select_related("company"),
            request.user,
            "recruitment_job_manage",
        )

        job = get_object_or_404(jobs, pk=pk)

        require_company_permission(
            request.user,
            "recruitment_job_manage",
            job.company_id,
        )

        if action == "submit":
            result = run_recruitment_service(
                submit_job_for_approval,
                job.pk,
                request.user,
            )

        elif action == "publish":
            require_company_permission(
                request.user,
                "recruitment_job_approve",
                job.company_id,
            )

            result = run_recruitment_service(
                publish_job,
                job.pk,
                request.user,
            )

        elif action == "close":
            result = run_recruitment_service(
                close_job,
                job.pk,
            )

        else:
            raise ValidationError("Unknown vacancy action.")

        return Response(
            JobPostingInternalSerializer(result).data
        )


# =========================================================
# APPLICANT MANAGEMENT
# =========================================================

class ApplicantListView(generics.ListAPIView):
    serializer_class = ApplicantInternalSerializer
    permission_classes = [HasModulePermission]

    permission_map = {
        "GET": "recruitment_applicant_view",
    }

    def get_queryset(self):
        queryset = Applicant.objects.all().select_related("company")

        queryset = scoped_queryset(
            queryset,
            self.request.user,
            "recruitment_applicant_view",
        )

        company_id = self.request.query_params.get("company")
        search = self.request.query_params.get("search")

        if company_id:
            queryset = queryset.filter(company_id=company_id)

        if search:
            from django.db.models import Q

            queryset = queryset.filter(
                Q(first_name__icontains=search)
                | Q(last_name__icontains=search)
                | Q(email__icontains=search)
                | Q(phone__icontains=search)
            )

        return queryset.order_by("last_name", "first_name")


class ApplicantDetailView(generics.RetrieveAPIView):
    serializer_class = ApplicantInternalSerializer
    permission_classes = [HasModulePermission]

    permission_map = {
        "GET": "recruitment_applicant_view",
    }

    def get_queryset(self):
        return scoped_queryset(
            Applicant.objects.select_related("company"),
            self.request.user,
            "recruitment_applicant_view",
        )


# =========================================================
# APPLICATION MANAGEMENT
# =========================================================

class JobApplicationListView(generics.ListAPIView):
    serializer_class = JobApplicationInternalSerializer
    permission_classes = [HasModulePermission]

    permission_map = {
        "GET": "recruitment_application_view",
    }

    def get_queryset(self):
        queryset = JobApplication.objects.select_related(
            "company",
            "job",
            "applicant",
            "reviewed_by",
        ).prefetch_related("stage_history")

        queryset = scoped_queryset(
            queryset,
            self.request.user,
            "recruitment_application_view",
        )

        company_id = self.request.query_params.get("company")
        job_id = self.request.query_params.get("job")
        application_status = self.request.query_params.get("status")

        if company_id:
            queryset = queryset.filter(company_id=company_id)

        if job_id:
            queryset = queryset.filter(job_id=job_id)

        if application_status:
            queryset = queryset.filter(
                status=application_status.upper()
            )

        return queryset.order_by("-applied_at")


class JobApplicationDetailView(generics.RetrieveAPIView):
    serializer_class = JobApplicationInternalSerializer
    permission_classes = [HasModulePermission]

    permission_map = {
        "GET": "recruitment_application_view",
    }

    def get_queryset(self):
        return scoped_queryset(
            JobApplication.objects.select_related(
                "company",
                "job",
                "applicant",
                "reviewed_by",
            ).prefetch_related("stage_history"),
            self.request.user,
            "recruitment_application_view",
        )


class ApplicationStatusUpdateView(APIView):
    permission_classes = [HasModulePermission]

    permission_map = {
        "POST": "recruitment_application_manage",
    }

    def post(self, request, pk):
        applications = scoped_queryset(
            JobApplication.objects.select_related("company"),
            request.user,
            "recruitment_application_manage",
        )

        application = get_object_or_404(applications, pk=pk)

        require_company_permission(
            request.user,
            "recruitment_application_manage",
            application.company_id,
        )

        new_status = request.data.get("status")

        if not new_status:
            raise ValidationError({
                "status": "A new application status is required."
            })

        result = run_recruitment_service(
            change_application_status,
            application.pk,
            str(new_status).upper(),
            request.user,
            notes=request.data.get("notes", ""),
            rejection_reason=request.data.get(
                "rejection_reason", ""
            ),
        )

        return Response(
            JobApplicationInternalSerializer(result).data
        )


# =========================================================
# INTERVIEW MANAGEMENT
# =========================================================

class InterviewScheduleRequestSerializer(serializers.Serializer):
    application_id = serializers.UUIDField()
    scheduled_at = serializers.DateTimeField()
    mode = serializers.ChoiceField(
        choices=Interview.Mode.choices
    )
    interviewer_ids = serializers.ListField(
        child=serializers.UUIDField(),
        allow_empty=False,
    )
    title = serializers.CharField(
        max_length=150,
        required=False,
        default="Interview",
    )
    interview_round = serializers.IntegerField(
        min_value=1,
        required=False,
        default=1,
    )
    duration_minutes = serializers.IntegerField(
        min_value=1,
        max_value=1440,
        required=False,
        default=60,
    )
    location = serializers.CharField(
        required=False,
        allow_blank=True,
    )
    meeting_link = serializers.URLField(
        required=False,
        allow_blank=True,
    )
    instructions = serializers.CharField(
        required=False,
        allow_blank=True,
    )


class InterviewListView(generics.ListAPIView):
    serializer_class = InterviewInternalSerializer
    permission_classes = [HasModulePermission]

    permission_map = {
        "GET": "recruitment_interview_manage",
    }

    def get_queryset(self):
        queryset = Interview.objects.select_related(
            "application",
            "application__company",
            "application__applicant",
            "created_by",
        ).prefetch_related("panel_members")

        queryset = scoped_queryset(
            queryset,
            self.request.user,
            "recruitment_interview_manage",
            company_field="application__company_id",
        )

        application_id = self.request.query_params.get("application")

        if application_id:
            queryset = queryset.filter(
                application_id=application_id
            )

        return queryset.order_by("scheduled_at")


class InterviewScheduleView(APIView):
    permission_classes = [HasModulePermission]

    permission_map = {
        "POST": "recruitment_interview_manage",
    }

    def post(self, request):
        serializer = InterviewScheduleRequestSerializer(
            data=request.data
        )
        serializer.is_valid(raise_exception=True)

        data = serializer.validated_data

        applications = scoped_queryset(
            JobApplication.objects.select_related("company"),
            request.user,
            "recruitment_interview_manage",
        )

        application = get_object_or_404(
            applications,
            pk=data["application_id"],
        )

        require_company_permission(
            request.user,
            "recruitment_interview_manage",
            application.company_id,
        )

        interview = run_recruitment_service(
            schedule_interview,
            application.pk,
            request.user,
            scheduled_at=data["scheduled_at"],
            mode=data["mode"],
            interviewer_ids=data["interviewer_ids"],
            title=data["title"],
            interview_round=data["interview_round"],
            duration_minutes=data["duration_minutes"],
            location=data.get("location", ""),
            meeting_link=data.get("meeting_link", ""),
            instructions=data.get("instructions", ""),
        )

        return Response(
            InterviewInternalSerializer(interview).data,
            status=status.HTTP_201_CREATED,
        )


class InterviewStatusUpdateView(APIView):
    permission_classes = [HasModulePermission]

    permission_map = {
        "POST": "recruitment_interview_manage",
    }

    def post(self, request, pk):
        interviews = scoped_queryset(
            Interview.objects.select_related(
                "application",
                "application__company",
            ),
            request.user,
            "recruitment_interview_manage",
            company_field="application__company_id",
        )

        interview = get_object_or_404(interviews, pk=pk)

        require_company_permission(
            request.user,
            "recruitment_interview_manage",
            interview.application.company_id,
        )

        new_status = request.data.get("status")

        allowed = [
            Interview.Status.COMPLETED,
            Interview.Status.CANCELLED,
            Interview.Status.RESCHEDULED,
        ]

        if new_status not in allowed:
            raise ValidationError({
                "status": "Invalid interview status."
            })

        if interview.status != Interview.Status.SCHEDULED:
            raise ValidationError(
                "Only scheduled interviews can be updated."
            )

        interview.status = new_status
        interview.save(update_fields=["status", "updated_at"])

        return Response(
            InterviewInternalSerializer(interview).data
        )


# =========================================================
# INTERVIEW FEEDBACK
# =========================================================

class InterviewFeedbackListCreateView(APIView):
    permission_classes = [HasModulePermission]

    permission_map = {
        "GET": "recruitment_interview_manage",
        "POST": "recruitment_interview_feedback",
    }

    def get(self, request, interview_id):
        interviews = scoped_queryset(
            Interview.objects.select_related(
                "application",
                "application__company",
            ),
            request.user,
            "recruitment_interview_manage",
            company_field="application__company_id",
        )

        interview = get_object_or_404(
            interviews,
            pk=interview_id,
        )

        require_company_permission(
            request.user,
            "recruitment_interview_manage",
            interview.application.company_id,
        )

        feedback = InterviewFeedback.objects.filter(
            interview=interview
        ).select_related("interviewer")

        return Response(
            InterviewFeedbackSerializer(
                feedback,
                many=True,
            ).data
        )

    def post(self, request, interview_id):
        interviews = scoped_queryset(
            Interview.objects.select_related(
                "application",
                "application__company",
            ),
            request.user,
            "recruitment_interview_feedback",
            company_field="application__company_id",
        )

        interview = get_object_or_404(
            interviews,
            pk=interview_id,
        )

        require_company_permission(
            request.user,
            "recruitment_interview_feedback",
            interview.application.company_id,
        )

        serializer = InterviewFeedbackSerializer(
            data=request.data
        )
        serializer.is_valid(raise_exception=True)

        feedback = run_recruitment_service(
            submit_interview_feedback,
            interview.pk,
            request.user,
            score=serializer.validated_data["score"],
            recommendation=serializer.validated_data["recommendation"],
            strengths=serializer.validated_data.get("strengths", ""),
            concerns=serializer.validated_data.get("concerns", ""),
            comments=serializer.validated_data.get("comments", ""),
        )

        return Response(
            InterviewFeedbackSerializer(feedback).data,
            status=status.HTTP_201_CREATED,
        )


# =========================================================
# EMPLOYMENT OFFERS
# =========================================================

class JobOfferCreateRequestSerializer(serializers.Serializer):
    application_id = serializers.UUIDField()
    job_title = serializers.CharField(max_length=200)
    employment_type = serializers.CharField(max_length=20)
    salary_amount = serializers.DecimalField(
        max_digits=14,
        decimal_places=2,
        min_value=0,
    )
    currency = serializers.CharField(
        max_length=3,
        required=False,
        default="KES",
    )
    start_date = serializers.DateField()
    expiry_date = serializers.DateField(
        required=False,
        allow_null=True,
    )
    terms = serializers.CharField(
        required=False,
        allow_blank=True,
    )


class JobOfferListView(generics.ListAPIView):
    serializer_class = JobOfferInternalSerializer
    permission_classes = [HasModulePermission]

    permission_map = {
        "GET": "recruitment_offer_view",
    }

    def get_queryset(self):
        queryset = JobOffer.objects.select_related(
            "application",
            "application__company",
            "application__applicant",
            "prepared_by",
            "approved_by",
        )

        queryset = scoped_queryset(
            queryset,
            self.request.user,
            "recruitment_offer_view",
            company_field="application__company_id",
        )

        application_id = self.request.query_params.get("application")

        if application_id:
            queryset = queryset.filter(
                application_id=application_id
            )

        return queryset.order_by("-created_at")


class JobOfferCreateView(APIView):
    permission_classes = [HasModulePermission]

    permission_map = {
        "POST": "recruitment_offer_manage",
    }

    def post(self, request):
        serializer = JobOfferCreateRequestSerializer(
            data=request.data
        )
        serializer.is_valid(raise_exception=True)

        data = serializer.validated_data

        applications = scoped_queryset(
            JobApplication.objects.select_related("company"),
            request.user,
            "recruitment_offer_manage",
        )

        application = get_object_or_404(
            applications,
            pk=data["application_id"],
        )

        require_company_permission(
            request.user,
            "recruitment_offer_manage",
            application.company_id,
        )

        offer = run_recruitment_service(
            create_job_offer,
            application.pk,
            request.user,
            job_title=data["job_title"],
            employment_type=data["employment_type"],
            salary_amount=data["salary_amount"],
            currency=data["currency"],
            start_date=data["start_date"],
            expiry_date=data.get("expiry_date"),
            terms=data.get("terms", ""),
        )

        return Response(
            JobOfferInternalSerializer(offer).data,
            status=status.HTTP_201_CREATED,
        )


class JobOfferSendView(APIView):
    permission_classes = [HasModulePermission]

    permission_map = {
        "POST": "recruitment_offer_approve",
    }

    def post(self, request, pk):
        offers = scoped_queryset(
            JobOffer.objects.select_related(
                "application",
                "application__company",
            ),
            request.user,
            "recruitment_offer_approve",
            company_field="application__company_id",
        )

        offer = get_object_or_404(offers, pk=pk)

        require_company_permission(
            request.user,
            "recruitment_offer_approve",
            offer.application.company_id,
        )

        result = run_recruitment_service(
            send_job_offer,
            offer.pk,
            request.user,
        )

        return Response(
            JobOfferInternalSerializer(result).data
        )


# =========================================================
# RECRUITMENT-TO-HR ONBOARDING
# =========================================================

class RecruitmentOnboardingListView(generics.ListAPIView):
    serializer_class = RecruitmentOnboardingSerializer
    permission_classes = [HasModulePermission]

    permission_map = {
        "GET": "recruitment_onboarding_manage",
    }

    def get_queryset(self):
        queryset = RecruitmentOnboarding.objects.select_related(
            "application",
            "application__company",
            "application__applicant",
            "employee",
            "initiated_by",
        )

        queryset = scoped_queryset(
            queryset,
            self.request.user,
            "recruitment_onboarding_manage",
            company_field="application__company_id",
        )

        company_id = self.request.query_params.get("company")

        if company_id:
            queryset = queryset.filter(
                application__company_id=company_id
            )

        return queryset.order_by("-created_at")


class RecruitmentOnboardingCreateSerializer(serializers.Serializer):
    application_id = serializers.UUIDField()
    employee_id = serializers.UUIDField()
    notes = serializers.CharField(
        required=False,
        allow_blank=True,
    )


class RecruitmentOnboardingCreateView(APIView):
    permission_classes = [HasModulePermission]

    permission_map = {
        "POST": "recruitment_onboarding_manage",
    }

    def post(self, request):
        serializer = RecruitmentOnboardingCreateSerializer(
            data=request.data
        )
        serializer.is_valid(raise_exception=True)

        data = serializer.validated_data

        applications = scoped_queryset(
            JobApplication.objects.select_related("company"),
            request.user,
            "recruitment_onboarding_manage",
        )

        application = get_object_or_404(
            applications,
            pk=data["application_id"],
        )

        require_company_permission(
            request.user,
            "recruitment_onboarding_manage",
            application.company_id,
        )

        employee = get_object_or_404(
            Employee.objects.filter(
                company_id=application.company_id,
                is_active=True,
            ),
            pk=data["employee_id"],
        )

        onboarding = run_recruitment_service(
            complete_recruitment_onboarding,
            application.pk,
            employee.pk,
            request.user,
            notes=data.get("notes", ""),
        )

        return Response(
            RecruitmentOnboardingSerializer(onboarding).data,
            status=status.HTTP_201_CREATED,
        )
