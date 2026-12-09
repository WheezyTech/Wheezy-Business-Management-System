
import { useEffect, useState } from "react";
import {
  BriefcaseBusiness,
  Users,
  FileText,
  CalendarDays,
  Send,
  UserCheck,
  RefreshCw,
  AlertCircle,
} from "lucide-react";

import {
  getRecruitmentJobs,
  getApplications,
  getInterviews,
  getJobOffers,
  type JobPosting,
  type JobApplication,
  type Interview,
  type JobOffer,
} from "../../services/recruitmentApi";

import "./RecruitmentDashboardPage.css";

interface Props {
  companyId: string;
}

export default function RecruitmentDashboardPage({ companyId }: Props) {
  const [jobs, setJobs] = useState<JobPosting[]>([]);
  const [applications, setApplications] = useState<JobApplication[]>([]);
  const [interviews, setInterviews] = useState<Interview[]>([]);
  const [offers, setOffers] = useState<JobOffer[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  async function loadDashboard() {
    if (!companyId) {
      setError("Select a company to view recruitment information.");
      setLoading(false);
      return;
    }

    setLoading(true);
    setError("");

    try {
      const params = { company_id: companyId };

      const [jobData, applicationData, interviewData, offerData] =
        await Promise.all([
          getRecruitmentJobs(params),
          getApplications(params),
          getInterviews(params),
          getJobOffers(params),
        ]);

      setJobs(jobData);
      setApplications(applicationData);
      setInterviews(interviewData);
      setOffers(offerData);
    } catch (err: any) {
      setError(
        err?.response?.data?.detail ||
          "Unable to load recruitment dashboard. Check your permissions and API connection."
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadDashboard();
  }, [companyId]);

  const publishedJobs = jobs.filter(
    (job) => job.status === "PUBLISHED" && job.is_public
  );

  const pendingJobs = jobs.filter(
    (job) => job.status === "PENDING_APPROVAL"
  );

  const pendingApplications = applications.filter((application) =>
    ["SUBMITTED", "UNDER_REVIEW"].includes(application.status)
  );

  const shortlistedApplications = applications.filter((application) =>
    ["SHORTLISTED", "INTERVIEW"].includes(application.status)
  );

  const upcomingInterviews = interviews.filter(
    (interview) =>
      interview.status === "SCHEDULED" &&
      new Date(interview.scheduled_at).getTime() >= Date.now()
  );

  const pendingOffers = offers.filter((offer) => offer.status === "DRAFT");

  const stats = [
    {
      title: "Published vacancies",
      value: publishedJobs.length,
      icon: BriefcaseBusiness,
      color: "blue",
    },
    {
      title: "Total applications",
      value: applications.length,
      icon: FileText,
      color: "purple",
    },
    {
      title: "Awaiting review",
      value: pendingApplications.length,
      icon: Users,
      color: "orange",
    },
    {
      title: "Shortlisted",
      value: shortlistedApplications.length,
      icon: UserCheck,
      color: "green",
    },
    {
      title: "Upcoming interviews",
      value: upcomingInterviews.length,
      icon: CalendarDays,
      color: "cyan",
    },
    {
      title: "Draft offers",
      value: pendingOffers.length,
      icon: Send,
      color: "pink",
    },
  ];

  function formatDate(value?: string | null) {
    if (!value) return "Not scheduled";

    return new Date(value).toLocaleDateString("en-KE", {
      day: "2-digit",
      month: "short",
      year: "numeric",
    });
  }

  function formatDateTime(value: string) {
    return new Date(value).toLocaleString("en-KE", {
      day: "2-digit",
      month: "short",
      year: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    });
  }

  if (loading) {
    return (
      <div className="recruitment-loading">
        <RefreshCw className="spin" size={22} />
        Loading recruitment dashboard...
      </div>
    );
  }

  return (
    <main className="recruitment-dashboard">
      <header className="recruitment-header">
        <div>
          <span className="recruitment-eyebrow">HUMAN RESOURCES</span>
          <h1>Recruitment Dashboard</h1>
          <p>Manage vacancies, applicants, interviews and employment offers.</p>
        </div>

        <button className="recruitment-refresh" onClick={loadDashboard}>
          <RefreshCw size={16} />
          Refresh
        </button>
      </header>

      {error && (
        <div className="recruitment-error">
          <AlertCircle size={18} />
          {error}
        </div>
      )}

      <section className="recruitment-stats">
        {stats.map((stat) => {
          const Icon = stat.icon;

          return (
            <article className="recruitment-stat-card" key={stat.title}>
              <div className={`recruitment-stat-icon ${stat.color}`}>
                <Icon size={21} />
              </div>
              <div>
                <p>{stat.title}</p>
                <h2>{stat.value}</h2>
              </div>
            </article>
          );
        })}
      </section>

      <section className="recruitment-overview-grid">
        <article className="recruitment-panel">
          <div className="recruitment-panel-heading">
            <div>
              <h2>Vacancy overview</h2>
              <p>Current recruitment opportunities</p>
            </div>
            <BriefcaseBusiness size={20} />
          </div>

          <div className="recruitment-summary-row">
            <span>Published vacancies</span>
            <strong>{publishedJobs.length}</strong>
          </div>

          <div className="recruitment-summary-row">
            <span>Pending approval</span>
            <strong>{pendingJobs.length}</strong>
          </div>

          <div className="recruitment-summary-row">
            <span>Closed vacancies</span>
            <strong>
              {jobs.filter((job) => job.status === "CLOSED").length}
            </strong>
          </div>

          <div className="recruitment-summary-row">
            <span>Draft vacancies</span>
            <strong>
              {jobs.filter((job) => job.status === "DRAFT").length}
            </strong>
          </div>
        </article>

        <article className="recruitment-panel">
          <div className="recruitment-panel-heading">
            <div>
              <h2>Application pipeline</h2>
              <p>Candidate progress through recruitment</p>
            </div>
            <Users size={20} />
          </div>

          {[
            ["Submitted", "SUBMITTED"],
            ["Under review", "UNDER_REVIEW"],
            ["Shortlisted", "SHORTLISTED"],
            ["Interview", "INTERVIEW"],
            ["Offered", "OFFERED"],
            ["Hired", "HIRED"],
            ["Rejected", "REJECTED"],
          ].map(([label, status]) => {
            const count = applications.filter(
              (application) => application.status === status
            ).length;

            return (
              <div className="recruitment-pipeline-row" key={status}>
                <span>{label}</span>
                <div className="recruitment-pipeline-track">
                  <div
                    className="recruitment-pipeline-fill"
                    style={{
                      width: `${
                        applications.length
                          ? (count / applications.length) * 100
                          : 0
                      }%`,
                    }}
                  />
                </div>
                <strong>{count}</strong>
              </div>
            );
          })}
        </article>
      </section>

      <section className="recruitment-bottom-grid">
        <article className="recruitment-panel">
          <div className="recruitment-panel-heading">
            <div>
              <h2>Upcoming interviews</h2>
              <p>Scheduled candidate interviews</p>
            </div>
            <CalendarDays size={20} />
          </div>

          {upcomingInterviews.length === 0 ? (
            <p className="recruitment-empty">No upcoming interviews.</p>
          ) : (
            upcomingInterviews
              .sort(
                (a, b) =>
                  new Date(a.scheduled_at).getTime() -
                  new Date(b.scheduled_at).getTime()
              )
              .slice(0, 5)
              .map((interview) => (
                <div className="recruitment-list-item" key={interview.id}>
                  <div>
                    <strong>
                      {interview.applicant_name || interview.application_number}
                    </strong>
                    <p>{interview.title}</p>
                    <small>{interview.mode.replace("_", " ")}</small>
                  </div>
                  <time>{formatDateTime(interview.scheduled_at)}</time>
                </div>
              ))
          )}
        </article>

        <article className="recruitment-panel">
          <div className="recruitment-panel-heading">
            <div>
              <h2>Recent vacancies</h2>
              <p>Recently created recruitment opportunities</p>
            </div>
            <BriefcaseBusiness size={20} />
          </div>

          {jobs.length === 0 ? (
            <p className="recruitment-empty">No vacancies created yet.</p>
          ) : (
            [...jobs]
              .sort(
                (a, b) =>
                  new Date(b.created_at).getTime() -
                  new Date(a.created_at).getTime()
              )
              .slice(0, 5)
              .map((job) => (
                <div className="recruitment-list-item" key={job.id}>
                  <div>
                    <strong>{job.title}</strong>
                    <p>{job.reference_number}</p>
                    <small>{job.employment_type.replace("_", " ")}</small>
                  </div>
                  <span
                    className={`recruitment-status ${job.status.toLowerCase()}`}
                  >
                    {job.status.replace("_", " ")}
                  </span>
                </div>
              ))
          )}
        </article>
      </section>

      <section className="recruitment-panel recruitment-offers-panel">
        <div className="recruitment-panel-heading">
          <div>
            <h2>Recent employment offers</h2>
            <p>Track offers prepared for successful candidates</p>
          </div>
          <Send size={20} />
        </div>

        {offers.length === 0 ? (
          <p className="recruitment-empty">No employment offers yet.</p>
        ) : (
          <div className="recruitment-table-wrapper">
            <table className="recruitment-table">
              <thead>
                <tr>
                  <th>Application</th>
                  <th>Candidate</th>
                  <th>Position</th>
                  <th>Start date</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {offers.slice(0, 8).map((offer) => (
                  <tr key={offer.id}>
                    <td>{offer.application_number || offer.application}</td>
                    <td>{offer.applicant_name || "Candidate"}</td>
                    <td>{offer.job_title}</td>
                    <td>{formatDate(offer.start_date)}</td>
                    <td>
                      <span
                        className={`recruitment-status ${offer.status.toLowerCase()}`}
                      >
                        {offer.status}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </main>
  );
}
