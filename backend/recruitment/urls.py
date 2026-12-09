
from django.urls import path

from .views import (
    PublicJobListView,
    PublicJobDetailView,
    PublicApplicationSubmitView,
    JobPostingListCreateView,
    JobPostingDetailView,
    JobPostingActionView,
    ApplicantListView,
    ApplicantDetailView,
    JobApplicationListView,
    JobApplicationDetailView,
    ApplicationStatusUpdateView,
    InterviewListView,
    InterviewScheduleView,
    InterviewStatusUpdateView,
    InterviewFeedbackListCreateView,
    JobOfferListView,
    JobOfferCreateView,
    JobOfferSendView,
    RecruitmentOnboardingListView,
    RecruitmentOnboardingCreateView,
)


urlpatterns = [
    # Public careers portal
    path(
        "public/jobs/",
        PublicJobListView.as_view(),
        name="public-job-list",
    ),
    path(
        "public/jobs/<slug:slug>/",
        PublicJobDetailView.as_view(),
        name="public-job-detail",
    ),
    path(
        "public/jobs/<uuid:job_id>/apply/",
        PublicApplicationSubmitView.as_view(),
        name="public-job-apply",
    ),

    # Internal vacancies
    path(
        "jobs/",
        JobPostingListCreateView.as_view(),
        name="recruitment-job-list-create",
    ),
    path(
        "jobs/<uuid:pk>/",
        JobPostingDetailView.as_view(),
        name="recruitment-job-detail",
    ),
    path(
        "jobs/<uuid:pk>/<str:action>/",
        JobPostingActionView.as_view(),
        name="recruitment-job-action",
    ),

    # Applicants
    path(
        "applicants/",
        ApplicantListView.as_view(),
        name="recruitment-applicant-list",
    ),
    path(
        "applicants/<uuid:pk>/",
        ApplicantDetailView.as_view(),
        name="recruitment-applicant-detail",
    ),

    # Applications
    path(
        "applications/",
        JobApplicationListView.as_view(),
        name="recruitment-application-list",
    ),
    path(
        "applications/<uuid:pk>/",
        JobApplicationDetailView.as_view(),
        name="recruitment-application-detail",
    ),
    path(
        "applications/<uuid:pk>/status/",
        ApplicationStatusUpdateView.as_view(),
        name="recruitment-application-status",
    ),

    # Interviews
    path(
        "interviews/",
        InterviewListView.as_view(),
        name="recruitment-interview-list",
    ),
    path(
        "interviews/schedule/",
        InterviewScheduleView.as_view(),
        name="recruitment-interview-schedule",
    ),
    path(
        "interviews/<uuid:pk>/status/",
        InterviewStatusUpdateView.as_view(),
        name="recruitment-interview-status",
    ),
    path(
        "interviews/<uuid:interview_id>/feedback/",
        InterviewFeedbackListCreateView.as_view(),
        name="recruitment-interview-feedback",
    ),

    # Offers
    path(
        "offers/",
        JobOfferListView.as_view(),
        name="recruitment-offer-list",
    ),
    path(
        "offers/create/",
        JobOfferCreateView.as_view(),
        name="recruitment-offer-create",
    ),
    path(
        "offers/<uuid:pk>/send/",
        JobOfferSendView.as_view(),
        name="recruitment-offer-send",
    ),

    # HR onboarding handover
    path(
        "onboarding/",
        RecruitmentOnboardingListView.as_view(),
        name="recruitment-onboarding-list",
    ),
    path(
        "onboarding/create/",
        RecruitmentOnboardingCreateView.as_view(),
        name="recruitment-onboarding-create",
    ),
]
