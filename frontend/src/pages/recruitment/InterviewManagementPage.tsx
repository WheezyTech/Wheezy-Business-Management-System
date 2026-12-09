
import { useCallback, useEffect, useState } from "react";
import {
  CalendarDays,
  Users,
  Video,
  MapPin,
  Phone,
  Plus,
  RefreshCw,
  MessageSquare,
  X,
  CheckCircle,
  Search,
} from "lucide-react";

import {
  getInterviews,
  getApplications,
  scheduleInterview,
  updateInterviewStatus,
  getInterviewFeedback,
  submitInterviewFeedback,
} from "../../services/recruitmentApi";

import "./InterviewManagementPage.css";

type InterviewMode = "IN_PERSON" | "VIDEO" | "PHONE";

interface Interview {
  id: string;
  application: string;
  application_number?: string;
  applicant_name?: string;
  title: string;
  interview_round: number;
  scheduled_at: string;
  duration_minutes: number;
  mode: string;
  location?: string;
  meeting_link?: string;
  instructions?: string;
  status: string;
  panel_members?: Array<{
    id: string;
    interviewer_name?: string;
    interviewer?: string;
    is_lead?: boolean;
  }>;
}

interface Application {
  id: string;
  application_number: string;
  applicant_details?: {
    full_name?: string;
    first_name?: string;
    last_name?: string;
  };
  applicant_name?: string;
  job_title?: string;
  status: string;
}

interface Feedback {
  id: string;
  interviewer_name?: string;
  score: number;
  recommendation: string;
  strengths?: string;
  concerns?: string;
  comments?: string;
  submitted_at?: string;
}

interface Props {
  companyId: string;
}

const formatDate = (value: string) =>
  new Date(value).toLocaleDateString("en-KE", {
    day: "numeric",
    month: "short",
    year: "numeric",
  });

const formatTime = (value: string) =>
  new Date(value).toLocaleTimeString("en-KE", {
    hour: "2-digit",
    minute: "2-digit",
  });

const getApplicantName = (application: Application) => {
  if (application.applicant_details?.full_name) {
    return application.applicant_details.full_name;
  }

  if (application.applicant_details) {
    return [
      application.applicant_details.first_name,
      application.applicant_details.last_name,
    ]
      .filter(Boolean)
      .join(" ");
  }

  return application.applicant_name || "Applicant";
};

export default function InterviewManagementPage({
  companyId,
}: Props) {
  const [interviews, setInterviews] = useState<Interview[]>([]);
  const [applications, setApplications] = useState<Application[]>([]);
  const [feedback, setFeedback] = useState<Feedback[]>([]);

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("ALL");

  const [showSchedule, setShowSchedule] = useState(false);
  const [selectedInterview, setSelectedInterview] =
    useState<Interview | null>(null);
  const [showFeedback, setShowFeedback] = useState(false);

  const [scheduleForm, setScheduleForm] = useState({
    application_id: "",
    title: "Candidate Interview",
    interview_round: "1",
    scheduled_at: "",
    duration_minutes: "60",
    mode: "IN_PERSON" as InterviewMode,
    interviewer_ids: "",
    location: "",
    meeting_link: "",
    instructions: "",
  });

  const [feedbackForm, setFeedbackForm] = useState({
    score: "3",
    recommendation: "HOLD",
    strengths: "",
    concerns: "",
    comments: "",
  });

  const loadData = useCallback(async () => {
    if (!companyId) return;

    setLoading(true);
    setError("");

    try {
      const [interviewData, applicationData] = await Promise.all([
        getInterviews({ company_id: companyId }),
        getApplications({ company_id: companyId }),
      ]);

      setInterviews(interviewData);
      setApplications(
        applicationData.filter(
          (application: Application) =>
            ["SHORTLISTED", "INTERVIEW"].includes(application.status)
        )
      );
    } catch (err: any) {
      setError(
        err?.response?.data?.detail ||
          "Unable to load interview information."
      );
    } finally {
      setLoading(false);
    }
  }, [companyId]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const handleSchedule = async (event: React.FormEvent) => {
    event.preventDefault();
    setError("");
    setSuccess("");

    if (!scheduleForm.application_id) {
      setError("Select an applicant before scheduling.");
      return;
    }

    if (!scheduleForm.scheduled_at) {
      setError("Select the interview date and time.");
      return;
    }

    const selectedDate = new Date(scheduleForm.scheduled_at);

    if (selectedDate <= new Date()) {
      setError("The interview must be scheduled for a future date.");
      return;
    }

    const interviewerIds = scheduleForm.interviewer_ids
      .split(",")
      .map((id) => id.trim())
      .filter(Boolean);

    if (!interviewerIds.length) {
      setError("Enter at least one interviewer user ID.");
      return;
    }

    if (
      scheduleForm.mode === "IN_PERSON" &&
      !scheduleForm.location.trim()
    ) {
      setError("Enter the interview location.");
      return;
    }

    if (
      scheduleForm.mode === "VIDEO" &&
      !scheduleForm.meeting_link.trim()
    ) {
      setError("Enter the video meeting link.");
      return;
    }

    setSaving(true);

    try {
      await scheduleInterview({
        application_id: scheduleForm.application_id,
        title: scheduleForm.title,
        interview_round: Number(scheduleForm.interview_round),
        scheduled_at: selectedDate.toISOString(),
        duration_minutes: Number(scheduleForm.duration_minutes),
        mode: scheduleForm.mode,
        interviewer_ids: interviewerIds,
        location: scheduleForm.location,
        meeting_link: scheduleForm.meeting_link,
        instructions: scheduleForm.instructions,
      });

      setSuccess("Interview scheduled successfully.");
      setShowSchedule(false);

      setScheduleForm({
        application_id: "",
        title: "Candidate Interview",
        interview_round: "1",
        scheduled_at: "",
        duration_minutes: "60",
        mode: "IN_PERSON",
        interviewer_ids: "",
        location: "",
        meeting_link: "",
        instructions: "",
      });

      await loadData();
    } catch (err: any) {
      setError(
        err?.response?.data?.detail ||
          JSON.stringify(err?.response?.data) ||
          "Unable to schedule interview."
      );
    } finally {
      setSaving(false);
    }
  };

  const changeInterviewStatus = async (
    interview: Interview,
    status: "COMPLETED" | "CANCELLED"
  ) => {
    const confirmed = window.confirm(
      `Are you sure you want to mark this interview as ${status.toLowerCase()}?`
    );

    if (!confirmed) return;

    setError("");
    setSuccess("");

    try {
      await updateInterviewStatus(interview.id, status);
      setSuccess(`Interview marked as ${status.toLowerCase()}.`);
      await loadData();
    } catch (err: any) {
      setError(
        err?.response?.data?.detail ||
          "Unable to update interview status."
      );
    }
  };

  const openFeedback = async (interview: Interview) => {
    setSelectedInterview(interview);
    setFeedback([]);
    setError("");

    try {
      const result = await getInterviewFeedback(interview.id);
      setFeedback(result);
      setShowFeedback(true);
    } catch (err: any) {
      setError(
        err?.response?.data?.detail ||
          "Unable to load interview feedback."
      );
    }
  };

  const handleSubmitFeedback = async (
    event: React.FormEvent
  ) => {
    event.preventDefault();

    if (!selectedInterview) return;

    setSaving(true);
    setError("");
    setSuccess("");

    try {
      await submitInterviewFeedback(selectedInterview.id, {
        score: Number(feedbackForm.score),
        recommendation: feedbackForm.recommendation,
        strengths: feedbackForm.strengths,
        concerns: feedbackForm.concerns,
        comments: feedbackForm.comments,
      });

      setSuccess("Interview feedback submitted.");
      setFeedbackForm({
        score: "3",
        recommendation: "HOLD",
        strengths: "",
        concerns: "",
        comments: "",
      });

      const result = await getInterviewFeedback(selectedInterview.id);
      setFeedback(result);
    } catch (err: any) {
      setError(
        err?.response?.data?.detail ||
          JSON.stringify(err?.response?.data) ||
          "Unable to submit interview feedback."
      );
    } finally {
      setSaving(false);
    }
  };

  const filteredInterviews = interviews.filter((interview) => {
    const query = search.toLowerCase();

    const matchesSearch =
      (interview.applicant_name || "").toLowerCase().includes(query) ||
      (interview.application_number || "").toLowerCase().includes(query) ||
      interview.title.toLowerCase().includes(query);

    const matchesStatus =
      statusFilter === "ALL" || interview.status === statusFilter;

    return matchesSearch && matchesStatus;
  });

  const scheduledCount = interviews.filter(
    (item) => item.status === "SCHEDULED"
  ).length;

  const completedCount = interviews.filter(
    (item) => item.status === "COMPLETED"
  ).length;

  const cancelledCount = interviews.filter(
    (item) => item.status === "CANCELLED"
  ).length;

  return (
    <div className="interview-page">
      <div className="interview-header">
        <div>
          <h1>Interview Management</h1>
          <p>Schedule interviews, manage interview panels and record feedback.</p>
        </div>

        <button
          className="interview-primary-btn"
          onClick={() => setShowSchedule(true)}
        >
          <Plus size={18} />
          Schedule Interview
        </button>
      </div>

      {error && (
        <div className="interview-alert error">
          {error}
          <button onClick={() => setError("")}>
            <X size={16} />
          </button>
        </div>
      )}

      {success && (
        <div className="interview-alert success">
          {success}
          <button onClick={() => setSuccess("")}>
            <X size={16} />
          </button>
        </div>
      )}

      <div className="interview-stats">
        <div className="interview-stat-card">
          <CalendarDays />
          <div>
            <span>Scheduled</span>
            <strong>{scheduledCount}</strong>
          </div>
        </div>

        <div className="interview-stat-card">
          <CheckCircle />
          <div>
            <span>Completed</span>
            <strong>{completedCount}</strong>
          </div>
        </div>

        <div className="interview-stat-card">
          <X />
          <div>
            <span>Cancelled</span>
            <strong>{cancelledCount}</strong>
          </div>
        </div>

        <div className="interview-stat-card">
          <Users />
          <div>
            <span>Eligible applicants</span>
            <strong>{applications.length}</strong>
          </div>
        </div>
      </div>

      <div className="interview-toolbar">
        <div className="interview-search">
          <Search size={18} />
          <input
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            placeholder="Search applicant, application number or interview..."
          />
        </div>

        <select
          value={statusFilter}
          onChange={(event) => setStatusFilter(event.target.value)}
        >
          <option value="ALL">All statuses</option>
          <option value="SCHEDULED">Scheduled</option>
          <option value="COMPLETED">Completed</option>
          <option value="CANCELLED">Cancelled</option>
        </select>

        <button
          className="interview-refresh-btn"
          onClick={loadData}
          disabled={loading}
        >
          <RefreshCw size={17} />
          Refresh
        </button>
      </div>

      <div className="interview-table-container">
        <table className="interview-table">
          <thead>
            <tr>
              <th>Applicant</th>
              <th>Interview</th>
              <th>Date and time</th>
              <th>Panel</th>
              <th>Mode</th>
              <th>Status</th>
              <th>Actions</th>
            </tr>
          </thead>

          <tbody>
            {loading ? (
              <tr>
                <td colSpan={7} className="interview-empty">
                  Loading interviews...
                </td>
              </tr>
            ) : filteredInterviews.length === 0 ? (
              <tr>
                <td colSpan={7} className="interview-empty">
                  No interviews found.
                </td>
              </tr>
            ) : (
              filteredInterviews.map((interview) => (
                <tr key={interview.id}>
                  <td>
                    <strong>
                      {interview.applicant_name || "Applicant"}
                    </strong>
                    <small>{interview.application_number || "—"}</small>
                  </td>

                  <td>
                    <strong>{interview.title}</strong>
                    <small>Round {interview.interview_round}</small>
                  </td>

                  <td>
                    <strong>
                      {formatDate(interview.scheduled_at)}
                    </strong>
                    <small>
                      {formatTime(interview.scheduled_at)} ·{" "}
                      {interview.duration_minutes} min
                    </small>
                  </td>

                  <td>
                    {interview.panel_members?.length || 0} member(s)
                  </td>

                  <td>
                    {interview.mode === "VIDEO" ? (
                      <span className="interview-mode">
                        <Video size={15} /> Video
                      </span>
                    ) : interview.mode === "PHONE" ? (
                      <span className="interview-mode">
                        <Phone size={15} /> Phone
                      </span>
                    ) : (
                      <span className="interview-mode">
                        <MapPin size={15} /> In person
                      </span>
                    )}
                  </td>

                  <td>
                    <span
                      className={`interview-status ${interview.status.toLowerCase()}`}
                    >
                      {interview.status.replace("_", " ")}
                    </span>
                  </td>

                  <td>
                    <div className="interview-actions">
                      {interview.status === "SCHEDULED" && (
                        <>
                          <button
                            className="small-action complete"
                            onClick={() =>
                              changeInterviewStatus(interview, "COMPLETED")
                            }
                          >
                            Complete
                          </button>

                          <button
                            className="small-action cancel"
                            onClick={() =>
                              changeInterviewStatus(interview, "CANCELLED")
                            }
                          >
                            Cancel
                          </button>
                        </>
                      )}

                      {interview.status === "COMPLETED" && (
                        <button
                          className="small-action feedback"
                          onClick={() => openFeedback(interview)}
                        >
                          <MessageSquare size={14} />
                          Feedback
                        </button>
                      )}
                    </div>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      {showSchedule && (
        <div className="interview-modal-backdrop">
          <div className="interview-modal">
            <div className="interview-modal-header">
              <div>
                <h2>Schedule Interview</h2>
                <p>Create an interview and assign its panel.</p>
              </div>

              <button onClick={() => setShowSchedule(false)}>
                <X />
              </button>
            </div>

            <form onSubmit={handleSchedule}>
              <label>
                Applicant / Application
                <select
                  required
                  value={scheduleForm.application_id}
                  onChange={(event) =>
                    setScheduleForm({
                      ...scheduleForm,
                      application_id: event.target.value,
                    })
                  }
                >
                  <option value="">Select applicant</option>
                  {applications.map((application) => (
                    <option key={application.id} value={application.id}>
                      {getApplicantName(application)} —{" "}
                      {application.application_number}
                      {application.job_title
                        ? ` (${application.job_title})`
                        : ""}
                    </option>
                  ))}
                </select>
              </label>

              <div className="interview-form-grid">
                <label>
                  Interview title
                  <input
                    required
                    value={scheduleForm.title}
                    onChange={(event) =>
                      setScheduleForm({
                        ...scheduleForm,
                        title: event.target.value,
                      })
                    }
                  />
                </label>

                <label>
                  Interview round
                  <input
                    type="number"
                    min="1"
                    value={scheduleForm.interview_round}
                    onChange={(event) =>
                      setScheduleForm({
                        ...scheduleForm,
                        interview_round: event.target.value,
                      })
                    }
                  />
                </label>

                <label>
                  Date and time
                  <input
                    type="datetime-local"
                    required
                    value={scheduleForm.scheduled_at}
                    onChange={(event) =>
                      setScheduleForm({
                        ...scheduleForm,
                        scheduled_at: event.target.value,
                      })
                    }
                  />
                </label>

                <label>
                  Duration (minutes)
                  <input
                    type="number"
                    min="15"
                    max="480"
                    value={scheduleForm.duration_minutes}
                    onChange={(event) =>
                      setScheduleForm({
                        ...scheduleForm,
                        duration_minutes: event.target.value,
                      })
                    }
                  />
                </label>

                <label>
                  Interview mode
                  <select
                    value={scheduleForm.mode}
                    onChange={(event) =>
                      setScheduleForm({
                        ...scheduleForm,
                        mode: event.target.value as InterviewMode,
                      })
                    }
                  >
                    <option value="IN_PERSON">In person</option>
                    <option value="VIDEO">Video</option>
                    <option value="PHONE">Phone</option>
                  </select>
                </label>

                <label>
                  Interview panel user IDs
                  <input
                    required
                    value={scheduleForm.interviewer_ids}
                    onChange={(event) =>
                      setScheduleForm({
                        ...scheduleForm,
                        interviewer_ids: event.target.value,
                      })
                    }
                    placeholder="UUID 1, UUID 2"
                  />
                  <small>
                    Enter employee user IDs separated by commas.
                  </small>
                </label>
              </div>

              {scheduleForm.mode === "IN_PERSON" && (
                <label>
                  Interview location
                  <input
                    required
                    value={scheduleForm.location}
                    onChange={(event) =>
                      setScheduleForm({
                        ...scheduleForm,
                        location: event.target.value,
                      })
                    }
                    placeholder="Office, meeting room or address"
                  />
                </label>
              )}

              {scheduleForm.mode === "VIDEO" && (
                <label>
                  Video meeting link
                  <input
                    required
                    type="url"
                    value={scheduleForm.meeting_link}
                    onChange={(event) =>
                      setScheduleForm({
                        ...scheduleForm,
                        meeting_link: event.target.value,
                      })
                    }
                    placeholder="https://..."
                  />
                </label>
              )}

              <label>
                Instructions for interviewers
                <textarea
                  rows={3}
                  value={scheduleForm.instructions}
                  onChange={(event) =>
                    setScheduleForm({
                      ...scheduleForm,
                      instructions: event.target.value,
                    })
                  }
                  placeholder="Interview preparation, topics and instructions..."
                />
              </label>

              <div className="interview-modal-actions">
                <button
                  type="button"
                  className="interview-secondary-btn"
                  onClick={() => setShowSchedule(false)}
                >
                  Cancel
                </button>

                <button
                  type="submit"
                  className="interview-primary-btn"
                  disabled={saving}
                >
                  {saving ? "Scheduling..." : "Schedule Interview"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {showFeedback && selectedInterview && (
        <div className="interview-modal-backdrop">
          <div className="interview-modal feedback-modal">
            <div className="interview-modal-header">
              <div>
                <h2>Interview Feedback</h2>
                <p>
                  {selectedInterview.applicant_name || "Applicant"} ·{" "}
                  {selectedInterview.title}
                </p>
              </div>

              <button onClick={() => setShowFeedback(false)}>
                <X />
              </button>
            </div>

            <div className="existing-feedback">
              <h3>Submitted feedback</h3>

              {feedback.length === 0 ? (
                <p>No feedback has been submitted yet.</p>
              ) : (
                feedback.map((item) => (
                  <div className="feedback-record" key={item.id}>
                    <strong>{item.interviewer_name || "Interviewer"}</strong>
                    <span>
                      Score: {item.score}/5 ·{" "}
                      {item.recommendation.replace("_", " ")}
                    </span>
                    {item.strengths && <p>Strengths: {item.strengths}</p>}
                    {item.concerns && <p>Concerns: {item.concerns}</p>}
                    {item.comments && <p>{item.comments}</p>}
                  </div>
                ))
              )}
            </div>

            <form onSubmit={handleSubmitFeedback}>
              <h3>Submit your feedback</h3>

              <div className="interview-form-grid">
                <label>
                  Score
                  <select
                    value={feedbackForm.score}
                    onChange={(event) =>
                      setFeedbackForm({
                        ...feedbackForm,
                        score: event.target.value,
                      })
                    }
                  >
                    <option value="1">1 - Poor</option>
                    <option value="2">2 - Below expectations</option>
                    <option value="3">3 - Average</option>
                    <option value="4">4 - Good</option>
                    <option value="5">5 - Excellent</option>
                  </select>
                </label>

                <label>
                  Recommendation
                  <select
                    value={feedbackForm.recommendation}
                    onChange={(event) =>
                      setFeedbackForm({
                        ...feedbackForm,
                        recommendation: event.target.value,
                      })
                    }
                  >
                    <option value="STRONG_HIRE">Strong hire</option>
                    <option value="HIRE">Hire</option>
                    <option value="HOLD">Hold</option>
                    <option value="REJECT">Reject</option>
                  </select>
                </label>
              </div>

              <label>
                Candidate strengths
                <textarea
                  rows={2}
                  value={feedbackForm.strengths}
                  onChange={(event) =>
                    setFeedbackForm({
                      ...feedbackForm,
                      strengths: event.target.value,
                    })
                  }
                />
              </label>

              <label>
                Concerns / weaknesses
                <textarea
                  rows={2}
                  value={feedbackForm.concerns}
                  onChange={(event) =>
                    setFeedbackForm({
                      ...feedbackForm,
                      concerns: event.target.value,
                    })
                  }
                />
              </label>

              <label>
                Additional comments
                <textarea
                  rows={3}
                  value={feedbackForm.comments}
                  onChange={(event) =>
                    setFeedbackForm({
                      ...feedbackForm,
                      comments: event.target.value,
                    })
                  }
                />
              </label>

              <div className="interview-modal-actions">
                <button
                  type="button"
                  className="interview-secondary-btn"
                  onClick={() => setShowFeedback(false)}
                >
                  Close
                </button>

                <button
                  type="submit"
                  className="interview-primary-btn"
                  disabled={saving}
                >
                  {saving ? "Submitting..." : "Submit Feedback"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
