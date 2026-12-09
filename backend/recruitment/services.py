
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from hr.models import Employee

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


User = get_user_model()


# ---------------------------------------------------------
# VACANCY MANAGEMENT
# ---------------------------------------------------------

@transaction.atomic
def submit_job_for_approval(job_id, user):
    job = JobPosting.objects.select_for_update().get(pk=job_id)

    if job.status != JobPosting.Status.DRAFT:
        raise ValidationError("Only draft vacancies can be submitted for approval.")

    job.status = JobPosting.Status.PENDING_APPROVAL
    job.full_clean()
    job.save(update_fields=["status", "updated_at"])

    return job


@transaction.atomic
def publish_job(job_id, approved_by):
    job = JobPosting.objects.select_for_update().get(pk=job_id)

    if job.status not in [
        JobPosting.Status.DRAFT,
        JobPosting.Status.PENDING_APPROVAL,
    ]:
        raise ValidationError("This vacancy cannot be published in its current status.")

    if job.application_deadline and job.application_deadline < timezone.localdate():
        raise ValidationError("The application deadline has already passed.")

    job.status = JobPosting.Status.PUBLISHED
    job.is_public = True
    job.approved_by = approved_by
    job.approved_at = timezone.now()
    job.published_at = timezone.now()

    job.full_clean()
    job.save()

    return job


@transaction.atomic
def close_job(job_id):
    job = JobPosting.objects.select_for_update().get(pk=job_id)

    if job.status != JobPosting.Status.PUBLISHED:
        raise ValidationError("Only published vacancies can be closed.")

    job.status = JobPosting.Status.CLOSED
    job.is_public = False
    job.save(update_fields=["status", "is_public", "updated_at"])

    return job


# ---------------------------------------------------------
# APPLICATION SUBMISSION
# ---------------------------------------------------------

@transaction.atomic
def submit_application(
    job_id,
    applicant_data,
    *,
    cover_letter="",
    resume=None,
    source="CAREERS_PORTAL",
    privacy_notice_version="",
):
    """
    Create or reuse an applicant and submit an application.

    applicant_data must contain:
    first_name, last_name, email, phone.

    The caller must already have validated the public form.
    """

    job = JobPosting.objects.select_for_update().get(pk=job_id)

    if not job.is_accepting_applications:
        raise ValidationError("This vacancy is not accepting applications.")

    required_fields = ["first_name", "last_name", "email", "phone"]
    missing = [
        field for field in required_fields
        if not applicant_data.get(field)
    ]

    if missing:
        raise ValidationError({
            field: "This field is required."
            for field in missing
        })

    if applicant_data.get("consent_given") is not True:
        raise ValidationError(
            "The applicant must agree to the recruitment privacy notice."
        )

    email = applicant_data["email"].strip().lower()

    applicant_defaults = {
        "first_name": applicant_data["first_name"].strip(),
        "last_name": applicant_data["last_name"].strip(),
        "other_names": applicant_data.get("other_names", "").strip(),
        "phone": applicant_data["phone"].strip(),
        "alternative_phone": applicant_data.get("alternative_phone", "").strip(),
        "address": applicant_data.get("address", "").strip(),
        "country": applicant_data.get("country", "Kenya"),
        "linkedin_url": applicant_data.get("linkedin_url", ""),
        "portfolio_url": applicant_data.get("portfolio_url", ""),
        "consent_given": True,
        "consent_given_at": timezone.now(),
        "privacy_notice_version": privacy_notice_version,
    }

    applicant, created = Applicant.objects.get_or_create(
        company=job.company,
        email=email,
        defaults=applicant_defaults,
    )

    # Refresh consent details for an existing applicant.
    if not created:
        applicant.consent_given = True
        applicant.consent_given_at = timezone.now()
        applicant.privacy_notice_version = privacy_notice_version

        # Only update optional profile information when supplied.
        for field in [
            "phone",
            "alternative_phone",
            "address",
            "linkedin_url",
            "portfolio_url",
        ]:
            value = applicant_data.get(field)
            if value:
                setattr(applicant, field, value)

        applicant.save()

    application = JobApplication(
        company=job.company,
        job=job,
        applicant=applicant,
        cover_letter=cover_letter,
        resume=resume,
        source=source,
        status=JobApplication.Status.SUBMITTED,
    )

    application.full_clean()
    application.save()

    ApplicationStageHistory.objects.create(
        application=application,
        previous_status="",
        new_status=JobApplication.Status.SUBMITTED,
        notes="Application received.",
        changed_by=None,
    )

    return application


# ---------------------------------------------------------
# APPLICATION STATUS AND HISTORY
# ---------------------------------------------------------

ALLOWED_APPLICATION_TRANSITIONS = {
    JobApplication.Status.SUBMITTED: {
        JobApplication.Status.UNDER_REVIEW,
        JobApplication.Status.REJECTED,
        JobApplication.Status.WITHDRAWN,
    },
    JobApplication.Status.UNDER_REVIEW: {
        JobApplication.Status.SHORTLISTED,
        JobApplication.Status.REJECTED,
        JobApplication.Status.WITHDRAWN,
    },
    JobApplication.Status.SHORTLISTED: {
        JobApplication.Status.INTERVIEW,
        JobApplication.Status.REJECTED,
        JobApplication.Status.WITHDRAWN,
    },
    JobApplication.Status.INTERVIEW: {
        JobApplication.Status.OFFERED,
        JobApplication.Status.REJECTED,
        JobApplication.Status.WITHDRAWN,
    },
    JobApplication.Status.OFFERED: {
        JobApplication.Status.HIRED,
        JobApplication.Status.REJECTED,
        JobApplication.Status.WITHDRAWN,
    },
    JobApplication.Status.HIRED: set(),
    JobApplication.Status.REJECTED: set(),
    JobApplication.Status.WITHDRAWN: set(),
}


@transaction.atomic
def change_application_status(
    application_id,
    new_status,
    changed_by,
    *,
    notes="",
    rejection_reason="",
):
    application = (
        JobApplication.objects
        .select_for_update()
        .get(pk=application_id)
    )

    valid_statuses = {
        value for value, label in JobApplication.Status.choices
    }

    if new_status not in valid_statuses:
        raise ValidationError("Invalid application status.")

    if new_status not in ALLOWED_APPLICATION_TRANSITIONS.get(
        application.status, set()
    ):
        raise ValidationError(
            f"Cannot change application from {application.status} to {new_status}."
        )

    previous_status = application.status
    application.status = new_status
    application.reviewed_by = changed_by
    application.reviewed_at = timezone.now()

    if new_status == JobApplication.Status.REJECTED:
        application.rejection_reason = rejection_reason or notes

    application.full_clean()
    application.save()

    ApplicationStageHistory.objects.create(
        application=application,
        previous_status=previous_status,
        new_status=new_status,
        notes=notes,
        changed_by=changed_by,
    )

    return application


# ---------------------------------------------------------
# INTERVIEW SCHEDULING
# ---------------------------------------------------------

@transaction.atomic
def schedule_interview(
    application_id,
    created_by,
    *,
    scheduled_at,
    mode,
    interviewer_ids,
    title="Interview",
    interview_round=1,
    duration_minutes=60,
    location="",
    meeting_link="",
    instructions="",
):
    application = (
        JobApplication.objects
        .select_for_update()
        .get(pk=application_id)
    )

    if application.status not in [
        JobApplication.Status.SHORTLISTED,
        JobApplication.Status.INTERVIEW,
    ]:
        raise ValidationError(
            "Only shortlisted candidates can be scheduled for interviews."
        )

    if scheduled_at <= timezone.now():
        raise ValidationError("Interview time must be in the future.")

    if not interviewer_ids:
        raise ValidationError("Assign at least one interviewer.")

    if len(set(interviewer_ids)) != len(interviewer_ids):
        raise ValidationError("An interviewer cannot be assigned twice.")

    valid_interviewer_ids = set(
        Employee.objects.filter(
            company_id=application.company_id,
            user_id__in=interviewer_ids,
            is_active=True,
        ).values_list("user_id", flat=True)
    )
    if valid_interviewer_ids != set(interviewer_ids):
        raise ValidationError(
            "All interviewers must be active employees of the applicant's company."
        )

    users = list(
        User.objects.filter(
            pk__in=interviewer_ids,
            is_active=True,
        )
    )

    if len(users) != len(set(interviewer_ids)):
        raise ValidationError("One or more interviewers do not exist or are inactive.")

    interview = Interview(
        application=application,
        interview_round=interview_round,
        title=title,
        scheduled_at=scheduled_at,
        duration_minutes=duration_minutes,
        mode=mode,
        location=location,
        meeting_link=meeting_link,
        instructions=instructions,
        created_by=created_by,
    )

    interview.full_clean()
    interview.save()

    for index, interviewer in enumerate(users):
        InterviewPanelMember.objects.create(
            interview=interview,
            interviewer=interviewer,
            is_lead=(index == 0),
        )

    if application.status == JobApplication.Status.SHORTLISTED:
        change_application_status(
            application.pk,
            JobApplication.Status.INTERVIEW,
            created_by,
            notes=f"Interview scheduled for {scheduled_at.isoformat()}.",
        )

    return interview


# ---------------------------------------------------------
# INTERVIEW FEEDBACK
# ---------------------------------------------------------

@transaction.atomic
def submit_interview_feedback(
    interview_id,
    interviewer,
    *,
    score,
    recommendation,
    strengths="",
    concerns="",
    comments="",
):
    interview = (
        Interview.objects
        .select_for_update()
        .get(pk=interview_id)
    )

    if interview.status != Interview.Status.COMPLETED:
        raise ValidationError(
            "Interview feedback can only be submitted after the interview is completed."
        )

    assigned = InterviewPanelMember.objects.filter(
        interview=interview,
        interviewer=interviewer,
    ).exists()

    if not assigned:
        raise ValidationError("You are not assigned to this interview.")

    if InterviewFeedback.objects.filter(
        interview=interview,
        interviewer=interviewer,
    ).exists():
        raise ValidationError("You have already submitted feedback for this interview.")

    feedback = InterviewFeedback(
        interview=interview,
        interviewer=interviewer,
        score=score,
        recommendation=recommendation,
        strengths=strengths,
        concerns=concerns,
        comments=comments,
    )

    feedback.full_clean()
    feedback.save()

    return feedback


# ---------------------------------------------------------
# EMPLOYMENT OFFERS
# ---------------------------------------------------------

@transaction.atomic
def create_job_offer(
    application_id,
    prepared_by,
    *,
    job_title,
    employment_type,
    salary_amount,
    currency="KES",
    start_date,
    expiry_date=None,
    terms="",
):
    application = (
        JobApplication.objects
        .select_for_update()
        .get(pk=application_id)
    )

    if application.status != JobApplication.Status.INTERVIEW:
        raise ValidationError(
            "An offer can only be created for an application at the interview stage."
        )

    if hasattr(application, "offer"):
        raise ValidationError("An offer already exists for this application.")

    offer = JobOffer(
        application=application,
        job_title=job_title,
        employment_type=employment_type,
        salary_amount=salary_amount,
        currency=currency,
        start_date=start_date,
        expiry_date=expiry_date,
        terms=terms,
        prepared_by=prepared_by,
    )

    offer.full_clean()
    offer.save()

    return offer


@transaction.atomic
def send_job_offer(offer_id, approved_by):
    offer = (
        JobOffer.objects
        .select_for_update()
        .select_related("application")
        .get(pk=offer_id)
    )

    if offer.status != JobOffer.Status.DRAFT:
        raise ValidationError("Only draft offers can be sent.")

    if offer.expiry_date and offer.expiry_date < timezone.localdate():
        raise ValidationError("The offer expiry date has passed.")

    offer.status = JobOffer.Status.SENT
    offer.approved_by = approved_by
    offer.sent_at = timezone.now()
    offer.save()

    change_application_status(
        offer.application_id,
        JobApplication.Status.OFFERED,
        approved_by,
        notes="Employment offer sent.",
    )

    return offer


@transaction.atomic
def respond_to_job_offer(offer_id, *, accepted):
    offer = (
        JobOffer.objects
        .select_for_update()
        .select_related("application")
        .get(pk=offer_id)
    )

    if offer.status != JobOffer.Status.SENT:
        raise ValidationError("This offer is not awaiting a response.")

    if offer.expiry_date and offer.expiry_date < timezone.localdate():
        offer.status = JobOffer.Status.EXPIRED
        offer.save(update_fields=["status", "updated_at"])
        raise ValidationError("This offer has expired.")

    if accepted:
        offer.status = JobOffer.Status.ACCEPTED
        offer.accepted_at = timezone.now()
        offer.save()

        change_application_status(
            offer.application_id,
            JobApplication.Status.HIRED,
            None,
            notes="Applicant accepted the employment offer.",
        )
    else:
        offer.status = JobOffer.Status.DECLINED
        offer.save(update_fields=["status", "updated_at"])

        change_application_status(
            offer.application_id,
            JobApplication.Status.REJECTED,
            None,
            notes="Applicant declined the employment offer.",
        )

    return offer


# ---------------------------------------------------------
# HR ONBOARDING HANDOVER
# ---------------------------------------------------------

@transaction.atomic
def complete_recruitment_onboarding(
    application_id,
    employee_id,
    initiated_by,
    *,
    notes="",
):
    application = (
        JobApplication.objects
        .select_for_update()
        .get(pk=application_id)
    )

    if application.status != JobApplication.Status.HIRED:
        raise ValidationError(
            "Only hired applicants can be handed over to HR onboarding."
        )

    if not hasattr(application, "offer") or (
        application.offer.status != JobOffer.Status.ACCEPTED
    ):
        raise ValidationError("The employment offer must be accepted first.")

    employee = Employee.objects.get(
        pk=employee_id,
        company_id=application.company_id,
    )

    onboarding, created = RecruitmentOnboarding.objects.get_or_create(
        application=application,
        defaults={
            "employee": employee,
            "status": RecruitmentOnboarding.Status.COMPLETED,
            "initiated_by": initiated_by,
            "completed_at": timezone.now(),
            "notes": notes,
        },
    )

    if not created:
        raise ValidationError(
            "An onboarding record already exists for this application."
        )

    onboarding.full_clean()
    onboarding.save()

    return onboarding
