
import { useCallback, useEffect, useState } from "react";
import {
  Users,
  CheckCircle,
  Clock,
  Plus,
  RefreshCw,
  Search,
  X,
  UserCheck,
} from "lucide-react";

import {
  getRecruitmentOnboarding,
  getApplications,
  createRecruitmentOnboarding,
} from "../../services/recruitmentApi";

import "./RecruitmentOnboardingPage.css";

interface Application {
  id: string;
  application_number: string;
  applicant_name?: string;
  applicant_details?: {
    full_name?: string;
    first_name?: string;
    last_name?: string;
  };
  job_title?: string;
  status: string;
}

interface Onboarding {
  id: string;
  application: string;
  application_number?: string;
  employee?: string | null;
  employee_name?: string;
  status: string;
  completed_at?: string | null;
  notes?: string;
  initiated_by_name?: string;
  created_at?: string;
}

interface Props {
  companyId: string;
}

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

const formatDate = (value?: string | null) => {
  if (!value) return "—";

  return new Date(value).toLocaleDateString("en-KE", {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
};

export default function RecruitmentOnboardingPage({
  companyId,
}: Props) {
  const [records, setRecords] = useState<Onboarding[]>([]);
  const [applications, setApplications] = useState<Application[]>([]);

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);

  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("ALL");
  const [showCreate, setShowCreate] = useState(false);

  const [form, setForm] = useState({
    application_id: "",
    employee_id: "",
    notes: "",
  });

  const loadData = useCallback(async () => {
    if (!companyId) return;

    setLoading(true);
    setError("");

    try {
      const [onboardingData, applicationData] = await Promise.all([
        getRecruitmentOnboarding({ company_id: companyId }),
        getApplications({ company_id: companyId }),
      ]);

      setRecords(onboardingData);

      setApplications(
        applicationData.filter(
          (application: Application) =>
            application.status === "HIRED"
        )
      );
    } catch (err: any) {
      setError(
        err?.response?.data?.detail ||
          "Unable to load recruitment onboarding records."
      );
    } finally {
      setLoading(false);
    }
  }, [companyId]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const handleCreate = async (event: React.FormEvent) => {
    event.preventDefault();
    setError("");
    setSuccess("");

    if (!form.application_id) {
      setError("Select a hired application.");
      return;
    }

    if (!form.employee_id.trim()) {
      setError("Enter the existing employee record UUID.");
      return;
    }

    setSaving(true);

    try {
      await createRecruitmentOnboarding({
        application_id: form.application_id,
        employee_id: form.employee_id.trim(),
        notes: form.notes,
      });

      setSuccess("Recruitment onboarding record created.");
      setShowCreate(false);

      setForm({
        application_id: "",
        employee_id: "",
        notes: "",
      });

      await loadData();
    } catch (err: any) {
      setError(
        err?.response?.data?.detail ||
          JSON.stringify(err?.response?.data) ||
          "Unable to create onboarding record."
      );
    } finally {
      setSaving(false);
    }
  };

  const filteredRecords = records.filter((record) => {
    const query = search.toLowerCase();

    const matchesSearch =
      (record.employee_name || "").toLowerCase().includes(query) ||
      (record.application_number || "").toLowerCase().includes(query) ||
      (record.notes || "").toLowerCase().includes(query);

    const matchesStatus =
      statusFilter === "ALL" || record.status === statusFilter;

    return matchesSearch && matchesStatus;
  });

  const count = (status: string) =>
    records.filter((record) => record.status === status).length;

  const applicationsWithoutOnboarding = applications.filter(
    (application) =>
      !records.some(
        (record) => record.application === application.id
      )
  );

  return (
    <div className="recruitment-onboarding-page">
      <div className="onboarding-header">
        <div>
          <h1>Recruitment Onboarding</h1>
          <p>
            Connect successful candidates to employee records and track
            onboarding.
          </p>
        </div>

        <button
          className="onboarding-primary-btn"
          onClick={() => setShowCreate(true)}
        >
          <Plus size={18} />
          Start Onboarding
        </button>
      </div>

      {error && (
        <div className="onboarding-alert error">
          <span>{error}</span>
          <button onClick={() => setError("")}>
            <X size={16} />
          </button>
        </div>
      )}

      {success && (
        <div className="onboarding-alert success">
          <span>{success}</span>
          <button onClick={() => setSuccess("")}>
            <X size={16} />
          </button>
        </div>
      )}

      <div className="onboarding-stats">
        <div className="onboarding-stat-card">
          <Users />
          <div>
            <span>Total onboarding</span>
            <strong>{records.length}</strong>
          </div>
        </div>

        <div className="onboarding-stat-card">
          <Clock />
          <div>
            <span>Pending</span>
            <strong>{count("PENDING")}</strong>
          </div>
        </div>

        <div className="onboarding-stat-card">
          <CheckCircle />
          <div>
            <span>Completed</span>
            <strong>{count("COMPLETED")}</strong>
          </div>
        </div>

        <div className="onboarding-stat-card">
          <UserCheck />
          <div>
            <span>Hired without onboarding</span>
            <strong>{applicationsWithoutOnboarding.length}</strong>
          </div>
        </div>
      </div>

      <div className="onboarding-eligible-panel">
        <div>
          <h2>Eligible candidates</h2>
          <p>
            Applications marked HIRED that do not yet have an onboarding
            record.
          </p>
        </div>

        <strong>{applicationsWithoutOnboarding.length}</strong>
      </div>

      <div className="onboarding-toolbar">
        <div className="onboarding-search">
          <Search size={18} />
          <input
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            placeholder="Search employee or application..."
          />
        </div>

        <select
          value={statusFilter}
          onChange={(event) => setStatusFilter(event.target.value)}
        >
          <option value="ALL">All statuses</option>
          <option value="PENDING">Pending</option>
          <option value="COMPLETED">Completed</option>
          <option value="CANCELLED">Cancelled</option>
        </select>

        <button
          className="onboarding-refresh-btn"
          onClick={loadData}
          disabled={loading}
        >
          <RefreshCw size={16} />
          Refresh
        </button>
      </div>

      <div className="onboarding-table-container">
        <table className="onboarding-table">
          <thead>
            <tr>
              <th>Employee</th>
              <th>Application number</th>
              <th>Initiated by</th>
              <th>Created</th>
              <th>Completed</th>
              <th>Status</th>
              <th>Notes</th>
            </tr>
          </thead>

          <tbody>
            {loading ? (
              <tr>
                <td colSpan={7} className="onboarding-empty">
                  Loading onboarding records...
                </td>
              </tr>
            ) : filteredRecords.length === 0 ? (
              <tr>
                <td colSpan={7} className="onboarding-empty">
                  No onboarding records found.
                </td>
              </tr>
            ) : (
              filteredRecords.map((record) => (
                <tr key={record.id}>
                  <td>
                    <strong>{record.employee_name || "Employee"}</strong>
                  </td>

                  <td>{record.application_number || "—"}</td>
                  <td>{record.initiated_by_name || "—"}</td>
                  <td>{formatDate(record.created_at)}</td>
                  <td>{formatDate(record.completed_at)}</td>

                  <td>
                    <span
                      className={`onboarding-status ${record.status.toLowerCase()}`}
                    >
                      {record.status}
                    </span>
                  </td>

                  <td className="onboarding-notes">
                    {record.notes || "—"}
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      {showCreate && (
        <div className="onboarding-modal-backdrop">
          <div className="onboarding-modal">
            <div className="onboarding-modal-header">
              <div>
                <h2>Start Employee Onboarding</h2>
                <p>
                  Link a hired applicant to an existing employee record.
                </p>
              </div>

              <button onClick={() => setShowCreate(false)}>
                <X />
              </button>
            </div>

            <form onSubmit={handleCreate}>
              <label>
                Hired candidate
                <select
                  required
                  value={form.application_id}
                  onChange={(event) =>
                    setForm({
                      ...form,
                      application_id: event.target.value,
                    })
                  }
                >
                  <option value="">Select hired application</option>

                  {applicationsWithoutOnboarding.map((application) => (
                    <option key={application.id} value={application.id}>
                      {getApplicantName(application)} —{" "}
                      {application.application_number}
                    </option>
                  ))}
                </select>

                {applicationsWithoutOnboarding.length === 0 && (
                  <small>
                    No hired applications are currently awaiting onboarding.
                  </small>
                )}
              </label>

              <label>
                Existing employee record UUID
                <input
                  required
                  value={form.employee_id}
                  onChange={(event) =>
                    setForm({
                      ...form,
                      employee_id: event.target.value,
                    })
                  }
                  placeholder="Paste employee record UUID"
                />
                <small>
                  Use the employee record ID from the WBMS HR module, not
                  the user's login ID.
                </small>
              </label>

              <label>
                Onboarding notes
                <textarea
                  rows={4}
                  value={form.notes}
                  onChange={(event) =>
                    setForm({
                      ...form,
                      notes: event.target.value,
                    })
                  }
                  placeholder="Record onboarding instructions, documents required, assigned department and other details..."
                />
              </label>

              <div className="onboarding-modal-actions">
                <button
                  type="button"
                  className="onboarding-secondary-btn"
                  onClick={() => setShowCreate(false)}
                >
                  Cancel
                </button>

                <button
                  type="submit"
                  className="onboarding-primary-btn"
                  disabled={
                    saving || applicationsWithoutOnboarding.length === 0
                  }
                >
                  {saving ? "Creating..." : "Create Onboarding"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}