from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import SimpleTestCase, TestCase
from django.utils import timezone

from hr.models import Employee
from organizations.models import Company
from recruitment.models import (
    Applicant,
    Interview,
    JobApplication,
    JobPosting,
)
from recruitment.serializers import JobPostingInternalSerializer
from recruitment.services import schedule_interview


class JobPostingInternalSerializerTests(SimpleTestCase):
    def test_publishing_fields_are_read_only(self):
        serializer = JobPostingInternalSerializer()

        self.assertTrue(serializer.fields["status"].read_only)
        self.assertTrue(serializer.fields["is_public"].read_only)


class InterviewPanelAssignmentTests(TestCase):
    def setUp(self):
        user_model = get_user_model()
        self.recruiter = user_model.objects.create_user(
            email="recruiter@example.test",
            password="test-password",
            first_name="Recruitment",
            last_name="User",
        )
        self.interviewer = user_model.objects.create_user(
            email="interviewer@example.test",
            password="test-password",
            first_name="Interview",
            last_name="Panelist",
        )
        self.company = Company.objects.create(name="Applicant Company")
        self.other_company = Company.objects.create(name="Other Company")
        job = JobPosting.objects.create(
            company=self.company,
            title="Software Engineer",
            reference_number="JOB-001",
            summary="Build business software.",
            description="Develop and maintain business software.",
            created_by=self.recruiter,
        )
        applicant = Applicant.objects.create(
            company=self.company,
            first_name="Job",
            last_name="Applicant",
            email="applicant@example.test",
            phone="+254700000000",
            consent_given=True,
        )
        self.application = JobApplication.objects.create(
            company=self.company,
            job=job,
            applicant=applicant,
            status=JobApplication.Status.SHORTLISTED,
        )

    def schedule_for_interviewer(self):
        return schedule_interview(
            application_id=self.application.id,
            created_by=self.recruiter,
            scheduled_at=timezone.now() + timedelta(days=1),
            mode=Interview.Mode.VIDEO,
            interviewer_ids=[self.interviewer.id],
        )

    def test_rejects_interviewer_from_another_company(self):
        Employee.objects.create(
            company=self.other_company,
            user=self.interviewer,
            employee_number="EMP-OTHER-001",
            first_name="Interview",
            last_name="Panelist",
            date_hired=timezone.localdate(),
        )

        with self.assertRaisesMessage(
            ValidationError,
            "All interviewers must be active employees of the applicant's company.",
        ):
            self.schedule_for_interviewer()

    def test_rejects_inactive_employee(self):
        Employee.objects.create(
            company=self.company,
            user=self.interviewer,
            employee_number="EMP-001",
            first_name="Interview",
            last_name="Panelist",
            date_hired=timezone.localdate(),
            is_active=False,
        )

        with self.assertRaisesMessage(
            ValidationError,
            "All interviewers must be active employees of the applicant's company.",
        ):
            self.schedule_for_interviewer()
