
import { useEffect, useMemo, useState } from "react";
import {
  Search,
  RefreshCw,
  Eye,
  X,
  FileText,
  User,
  Mail,
  Phone,
  CalendarDays,
  CheckCircle,
  Download,
  AlertCircle,
} from "lucide-react";

import {
  getApplications,
  getRecruitmentJobs,
  updateApplicationStatus,
  type JobApplication,
  type JobPosting,
} from "../../services/recruitmentApi";

import "./RecruitmentApplicationsPage.css";

interface Props {
  companyId: string;
}

const statuses = [
  "ALL",
  "SUBMITTED",
  "UNDER_REVIEW",
  "SHORTLISTED",
  "INTERVIEW",
  "OFFERED",
  "HIRED",
  "REJECTED",
  "WITHDRAWN",
];

const allowedNextStatuses: Record<string, string[]> = {
  SUBMITTED: ["UNDER_REVIEW", "REJECTED", "WITHDRAWN"],
  UNDER_REVIEW: ["SHORTLISTED", "REJECTED", "WITHDRAWN"],
  SHORTLISTED: ["INTERVIEW", "REJECTED", "WITHDRAWN"],
  INTERVIEW: ["OFFERED", "REJECTED", "WITHDRAWN"],
  OFFERED: ["HIRED", "REJECTED", "WITHDRAWN"],
  HIRED: [],
  REJECTED: [],
  WITHDRAWN: [],
};

export default function RecruitmentApplicationsPage({
  companyId,
}: Props) {
  const [applications, setApplications] = useState<JobApplication[]>([]);
  const [jobs, setJobs] = useState<JobPosting[]>([]);
  const [loading, setLoading] = useState(true);

  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("ALL");
  const [jobFilter, setJobFilter] = useState("ALL");

  const [selected, setSelected] = useState<JobApplication | null>(null);
  const [newStatus, setNewStatus] = useState("");
  const [notes, setNotes] = useState("");
  const [rejectionReason, setRejectionReason] = useState("");

  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  async function loadData() {
    if (!companyId) {
      setError("Select a company to view applications.");
      setLoading(false);
      return;
    }

    setLoading(true);
    setError("");

    try {
      const params = { company_id: companyId };

      const [applicationData, jobData] = await Promise.all([
        getApplications(params),
        getRecruitmentJobs(params),
      ]);

      setApplications(applicationData);
      setJobs(jobData);
    } catch (err: any) {
      setError(
        err?.response?.data?.detail ||
          "Unable to load recruitment applications."
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadData();
  }, [companyId]);

  const filteredApplications = useMemo(() => {
    const term = search.trim().toLowerCase();

    return applications.filter((application) => {
      const applicant = application.applicant_details;

      const matchesSearch =
        !term ||
        application.application_number.toLowerCase().includes(term) ||
        (applicant?.first_name || "").toLowerCase().includes(term) ||
        (applicant?.last_name || "").toLowerCase().includes(term) ||
        (applicant?.email || "").toLowerCase().includes(term) ||
        (application.job_title || "").toLowerCase().includes(term);

      const matchesStatus =
        statusFilter === "ALL" || application.status === statusFilter;

      const matchesJob =
        jobFilter === "ALL" || application.job === jobFilter;

      return matchesSearch && matchesStatus && matchesJob;
    });
  }, [applications, search, statusFilter, jobFilter]);

  function applicantName(application: JobApplication) {
    const applicant = application.applicant_details;

    if (!applicant) return "Candidate";

    return (
      applicant.full_name ||
      [applicant.first_name, applicant.other_names, applicant.last_name]
        .filter(Boolean)
        .join(" ")
    );
  }

  function formatDate(value?: string) {
    if (!value) return "—";

    return new Date(value).toLocaleDateString("en-KE", {
      day: "2-digit",
      month: "short",
      year: "numeric",
    });
  }

  function openApplication(application: JobApplication) {
    setSelected(application);
    setNewStatus("");
    setNotes("");
    setRejectionReason("");
    setError("");
    setSuccess("");
  }

  async function saveStatus() {
    if (!selected || !newStatus) {
      setError("Select the next application status.");
      return;
    }

    if (newStatus === "REJECTED" && !rejectionReason.trim()) {
      setError("A rejection reason is required.");
      return;
    }

    setSaving(true);
    setError("");
    setSuccess("");

    try {
      await updateApplicationStatus(selected.id, {
        new_status: newStatus,
        notes,
        rejection_reason: rejectionReason,
      });

      setSuccess("Application status updated successfully.");

      const updated = await getApplications({
        company_id: companyId,
      });

      setApplications(updated);

      const refreshed = updated.find((item) => item.id === selected.id);

      if (refreshed) {
        setSelected(refreshed);
      }

      setNewStatus("");
      setNotes("");
      setRejectionReason("");
    } catch (err: any) {
      setError(
        err?.response?.data?.detail ||
          "Unable to update application status."
      );
    } finally {
      setSaving(false);
    }
  }

  function downloadResume() {
    setError(
      "Secure CV download will be enabled when the protected backend endpoint is implemented."
    );
  }

  return (
    <main className="recruitment-applications">
      <header className="applications-header">
        <div>
          <span>HUMAN RESOURCES / RECRUITMENT</span>
          <h1>Applications</h1>
          <p>Review candidates and manage their recruitment progress.</p>
        </div>

        <button
          className="applications-secondary-button"
          onClick={loadData}
          disabled={loading}
        >
          <RefreshCw size={16} />
          Refresh
        </button>
      </header>

      {error && (
        <div className="applications-message applications-error">
          <AlertCircle size={17} />
          {error}
        </div>
      )}

      {success && (
        <div className="applications-message applications-success">
          {success}
        </div>
      )}

      <section className="applications-summary">
        <article>
          <span>Total applications</span>
          <strong>{applications.length}</strong>
        </article>
        <article>
          <span>Awaiting review</span>
          <strong>
            {
              applications.filter((item) =>
                ["SUBMITTED", "UNDER_REVIEW"].includes(item.status)
              ).length
            }
          </strong>
        </article>
        <article>
          <span>Shortlisted</span>
          <strong>
            {
              applications.filter((item) =>
                ["SHORTLISTED", "INTERVIEW"].includes(item.status)
              ).length
            }
          </strong>
        </article>
        <article>
          <span>Successful hires</span>
          <strong>
            {applications.filter((item) => item.status === "HIRED").length}
          </strong>
        </article>
      </section>

      <section className="applications-filters">
        <div className="applications-search">
          <Search size={17} />
          <input
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            placeholder="Search candidate, email, vacancy or application number..."
          />
        </div>

        <select
          value={statusFilter}
          onChange={(event) => setStatusFilter(event.target.value)}
        >
          {statuses.map((status) => (
            <option key={status} value={status}>
              {status === "ALL" ? "All statuses" : status.replaceAll("_", " ")}
            </option>
          ))}
        </select>

        <select
          value={jobFilter}
          onChange={(event) => setJobFilter(event.target.value)}
        >
          <option value="ALL">All vacancies</option>
          {jobs.map((job) => (
            <option key={job.id} value={job.id}>
              {job.title}
            </option>
          ))}
        </select>
      </section>

      <section className="applications-table-container">
        {loading ? (
          <div className="applications-empty">
            <RefreshCw className="applications-spin" size={22} />
            Loading applications...
          </div>
        ) : filteredApplications.length === 0 ? (
          <div className="applications-empty">
            <FileText size={34} />
            <h3>No applications found</h3>
            <p>Applications will appear here when candidates apply.</p>
          </div>
        ) : (
          <div className="applications-table-scroll">
            <table className="applications-table">
              <thead>
                <tr>
                  <th>Application</th>
                  <th>Candidate</th>
                  <th>Vacancy</th>
                  <th>Applied</th>
                  <th>Status</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody>
                {filteredApplications.map((application) => (
                  <tr key={application.id}>
                    <td>
                      <strong>{application.application_number}</strong>
                    </td>
                    <td>
                      <strong>{applicantName(application)}</strong>
                      <small>
                        {application.applicant_details?.email || "—"}
                      </small>
                    </td>
                    <td>{application.job_title || "Vacancy"}</td>
                    <td>{formatDate(application.applied_at)}</td>
                    <td>
                      <span
                        className={`application-status ${application.status.toLowerCase()}`}
                      >
                        {application.status.replaceAll("_", " ")}
                      </span>
                    </td>
                    <td>
                      <button
                        className="application-view-button"
                        onClick={() => openApplication(application)}
                      >
                        <Eye size={15} />
                        Review
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {selected && (
        <div
          className="application-modal-backdrop"
          onMouseDown={(event) => {
            if (event.target === event.currentTarget && !saving) {
              setSelected(null);
            }
          }}
        >
          <section
            className="application-modal"
            role="dialog"
            aria-modal="true"
            aria-labelledby="application-modal-title"
          >
            <header className="application-modal-header">
              <div>
                <span>APPLICATION REVIEW</span>
                <h2 id="application-modal-title">
                  {applicantName(selected)}
                </h2>
                <p>{selected.application_number}</p>
              </div>

              <button
                onClick={() => setSelected(null)}
                disabled={saving}
                aria-label="Close application"
              >
                <X size={20} />
              </button>
            </header>

            <div className="application-modal-content">
              <section className="candidate-details-card">
                <h3>
                  <User size={17} />
                  Candidate information
                </h3>

                <div className="candidate-detail-row">
                  <Mail size={16} />
                  <span>
                    {selected.applicant_details?.email || "Email unavailable"}
                  </span>
                </div>

                <div className="candidate-detail-row">
                  <Phone size={16} />
                  <span>
                    {selected.applicant_details?.phone || "Phone unavailable"}
                  </span>
                </div>

                <div className="candidate-detail-row">
                  <CalendarDays size={16} />
                  <span>Applied: {formatDate(selected.applied_at)}</span>
                </div>

                <div className="candidate-detail-row">
                  <FileText size={16} />
                  <span>{selected.job_title || "Vacancy"}</span>
                </div>
              </section>

              <section className="candidate-cover-letter">
                <h3>Cover letter</h3>
                <p>
                  {selected.cover_letter ||
                    "No cover letter was provided by this candidate."}
                </p>
              </section>

              <section className="candidate-history">
                <h3>Application history</h3>

                {(selected.stage_history || []).length === 0 ? (
                  <p>No stage history available.</p>
                ) : (
                  [...(selected.stage_history || [])]
                    .reverse()
                    .map((history) => (
                      <div className="candidate-history-item" key={history.id}>
                        <CheckCircle size={16} />
                        <div>
                          <strong>
                            {history.new_status.replaceAll("_", " ")}
                          </strong>
                          <p>{history.notes || "Status updated"}</p>
                          <small>{formatDate(history.changed_at)}</small>
                        </div>
                      </div>
                    ))
                )}
              </section>

              <section className="candidate-status-section">
                <h3>Update application status</h3>

                <p>
                  Current status:{" "}
                  <strong>{selected.status.replaceAll("_", " ")}</strong>
                </p>

                {allowedNextStatuses[selected.status]?.length ? (
                  <>
                    <label>
                      New status
                      <select
                        value={newStatus}
                        onChange={(event) => setNewStatus(event.target.value)}
                      >
                        <option value="">Select status</option>
                        {allowedNextStatuses[selected.status].map((status) => (
                          <option key={status} value={status}>
                            {status.replaceAll("_", " ")}
                          </option>
                        ))}
                      </select>
                    </label>

                    {newStatus === "REJECTED" && (
                      <label>
                        Rejection reason *
                        <textarea
                          rows={3}
                          value={rejectionReason}
                          onChange={(event) =>
                            setRejectionReason(event.target.value)
                          }
                          placeholder="Record the reason for rejection..."
                        />
                      </label>
                    )}

                    <label>
                      Internal notes
                      <textarea
                        rows={3}
                        value={notes}
                        onChange={(event) => setNotes(event.target.value)}
                        placeholder="Add internal recruitment notes..."
                      />
                    </label>

                    <button
                      className="applications-primary-button"
                      onClick={saveStatus}
                      disabled={saving || !newStatus}
                    >
                      {saving ? "Saving..." : "Update application"}
                    </button>
                  </>
                ) : (
                  <p className="application-terminal-message">
                    This application has reached a terminal status.
                  </p>
                )}
              </section>
            </div>

            <footer className="application-modal-footer">
              <button
                className="applications-secondary-button"
                onClick={downloadResume}
              >
                <Download size={16} />
                Download CV
              </button>

              <button
                className="applications-secondary-button"
                onClick={() => setSelected(null)}
              >
                Close
              </button>
            </footer>
          </section>
        </div>
      )}
    </main>
  );
}
