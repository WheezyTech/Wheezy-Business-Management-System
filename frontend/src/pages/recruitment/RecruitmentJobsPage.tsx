
import { useEffect, useMemo, useState } from "react";
import {
  Plus,
  Search,
  RefreshCw,
  Edit,
  Send,
  Globe,
  X,
  BriefcaseBusiness,
  AlertCircle,
} from "lucide-react";

import {
  getRecruitmentJobs,
  createRecruitmentJob,
  updateRecruitmentJob,
  performJobAction,
  type JobPosting,
} from "../../services/recruitmentApi";

import "./RecruitmentJobsPage.css";

interface Props {
  companyId: string;
}

type JobForm = {
  department: string;
  position: string;
  title: string;
  reference_number: string;
  employment_type: string;
  work_mode: string;
  location: string;
  summary: string;
  description: string;
  responsibilities: string;
  requirements: string;
  qualifications: string;
  salary_min: string;
  salary_max: string;
  salary_currency: string;
  salary_visible: boolean;
  vacancies: number;
  application_deadline: string;
};

const emptyForm: JobForm = {
  department: "",
  position: "",
  title: "",
  reference_number: "",
  employment_type: "FULL_TIME",
  work_mode: "ON_SITE",
  location: "",
  summary: "",
  description: "",
  responsibilities: "",
  requirements: "",
  qualifications: "",
  salary_min: "",
  salary_max: "",
  salary_currency: "KES",
  salary_visible: false,
  vacancies: 1,
  application_deadline: "",
};

const statusOptions = [
  "ALL",
  "DRAFT",
  "PENDING_APPROVAL",
  "PUBLISHED",
  "CLOSED",
  "ARCHIVED",
];

export default function RecruitmentJobsPage({ companyId }: Props) {
  const [jobs, setJobs] = useState<JobPosting[]>([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("ALL");
  const [showForm, setShowForm] = useState(false);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [form, setForm] = useState<JobForm>(emptyForm);

  async function loadJobs() {
    if (!companyId) {
      setError("Please select a company first.");
      setLoading(false);
      return;
    }

    setLoading(true);
    setError("");

    try {
      const data = await getRecruitmentJobs({
        company_id: companyId,
      });

      setJobs(data);
    } catch (err: any) {
      setError(
        err?.response?.data?.detail ||
        "Unable to load vacancies. Check your access permissions."
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadJobs();
  }, [companyId]);

  function updateField<K extends keyof JobForm>(
    field: K,
    value: JobForm[K]
  ) {
    setForm((previous) => ({
      ...previous,
      [field]: value,
    }));
  }

  function openCreateForm() {
    setEditingId(null);
    setForm(emptyForm);
    setError("");
    setSuccess("");
    setShowForm(true);
  }

  function openEditForm(job: JobPosting) {
    if (!["DRAFT", "PENDING_APPROVAL"].includes(job.status)) {
      setError("Only draft or pending-approval vacancies can be edited.");
      return;
    }

    setEditingId(job.id);

    setForm({
      department: job.department || "",
      position: job.position || "",
      title: job.title || "",
      reference_number: job.reference_number || "",
      employment_type: job.employment_type || "FULL_TIME",
      work_mode: job.work_mode || "ON_SITE",
      location: job.location || "",
      summary: job.summary || "",
      description: job.description || "",
      responsibilities: job.responsibilities || "",
      requirements: job.requirements || "",
      qualifications: job.qualifications || "",
      salary_min: job.salary_min == null ? "" : String(job.salary_min),
      salary_max: job.salary_max == null ? "" : String(job.salary_max),
      salary_currency: job.salary_currency || "KES",
      salary_visible: job.salary_visible || false,
      vacancies: job.vacancies || 1,
      application_deadline: job.application_deadline || "",
    });

    setError("");
    setSuccess("");
    setShowForm(true);
  }

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();

    if (!companyId) {
      setError("Please select a company.");
      return;
    }

    if (
      form.salary_min &&
      form.salary_max &&
      Number(form.salary_min) > Number(form.salary_max)
    ) {
      setError("Minimum salary cannot exceed maximum salary.");
      return;
    }

    if (form.vacancies < 1) {
      setError("Number of vacancies must be at least one.");
      return;
    }

    const payload: Partial<JobPosting> = {
      company: companyId,
      department: form.department || null,
      position: form.position || null,
      title: form.title.trim(),
      reference_number: form.reference_number.trim(),
      employment_type: form.employment_type,
      work_mode: form.work_mode,
      location: form.location.trim(),
      summary: form.summary.trim(),
      description: form.description.trim(),
      responsibilities: form.responsibilities.trim(),
      requirements: form.requirements.trim(),
      qualifications: form.qualifications.trim(),
      salary_min: form.salary_min || null,
      salary_max: form.salary_max || null,
      salary_currency: form.salary_currency,
      salary_visible: form.salary_visible,
      vacancies: form.vacancies,
      application_deadline: form.application_deadline || null,
    };

    setSaving(true);
    setError("");
    setSuccess("");

    try {
      if (editingId) {
        await updateRecruitmentJob(editingId, payload);
        setSuccess("Vacancy updated successfully.");
      } else {
        await createRecruitmentJob(payload);
        setSuccess("Vacancy created successfully as a draft.");
      }

      setShowForm(false);
      setEditingId(null);
      setForm(emptyForm);
      await loadJobs();
    } catch (err: any) {
      const data = err?.response?.data;
      const message =
        typeof data === "string"
          ? data
          : data?.detail ||
            Object.entries(data || {})
              .map(([key, value]) => `${key}: ${JSON.stringify(value)}`)
              .join("\n") ||
            "Unable to save vacancy.";

      setError(message);
    } finally {
      setSaving(false);
    }
  }

  async function handleAction(
    job: JobPosting,
    action: "submit" | "publish" | "close"
  ) {
    const labels = {
      submit: "submit this vacancy for approval",
      publish: "publish this vacancy publicly",
      close: "close this vacancy",
    };

    if (!window.confirm(`Are you sure you want to ${labels[action]}?`)) {
      return;
    }

    setError("");
    setSuccess("");

    try {
      await performJobAction(job.id, action);
      setSuccess(`Vacancy successfully ${action === "submit" ? "submitted" : action === "publish" ? "published" : "closed"}.`);
      await loadJobs();
    } catch (err: any) {
      setError(
        err?.response?.data?.detail ||
        `Unable to ${action} this vacancy. Check your permissions and vacancy status.`
      );
    }
  }

  const filteredJobs = useMemo(() => {
    return jobs.filter((job) => {
      const matchesStatus =
        statusFilter === "ALL" || job.status === statusFilter;

      const term = search.toLowerCase();

      const matchesSearch =
        !term ||
        job.title.toLowerCase().includes(term) ||
        job.reference_number.toLowerCase().includes(term) ||
        job.location.toLowerCase().includes(term);

      return matchesStatus && matchesSearch;
    });
  }, [jobs, search, statusFilter]);

  function statusLabel(status: string) {
    return status.replaceAll("_", " ");
  }

  function formatDate(value?: string | null) {
    if (!value) return "No deadline";

    return new Date(value).toLocaleDateString("en-KE", {
      day: "2-digit",
      month: "short",
      year: "numeric",
    });
  }

  return (
    <main className="recruitment-jobs-page">
      <header className="recruitment-jobs-header">
        <div>
          <span>HUMAN RESOURCES / RECRUITMENT</span>
          <h1>Vacancy Management</h1>
          <p>Create, manage, approve and publish job opportunities.</p>
        </div>

        <div className="recruitment-jobs-header-actions">
          <button
            className="jobs-secondary-button"
            onClick={loadJobs}
            disabled={loading}
          >
            <RefreshCw size={16} />
            Refresh
          </button>

          <button
            className="jobs-primary-button"
            onClick={openCreateForm}
          >
            <Plus size={17} />
            Create vacancy
          </button>
        </div>
      </header>

      {error && (
        <div className="jobs-message jobs-error">
          <AlertCircle size={18} />
          <span>{error}</span>
        </div>
      )}

      {success && (
        <div className="jobs-message jobs-success">
          {success}
        </div>
      )}

      <section className="jobs-filter-panel">
        <div className="jobs-search">
          <Search size={18} />
          <input
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            placeholder="Search title, reference or location..."
          />
        </div>

        <select
          value={statusFilter}
          onChange={(event) => setStatusFilter(event.target.value)}
        >
          {statusOptions.map((status) => (
            <option key={status} value={status}>
              {status === "ALL" ? "All statuses" : statusLabel(status)}
            </option>
          ))}
        </select>
      </section>

      <section className="jobs-count-row">
        <strong>{filteredJobs.length} vacancies</strong>
        <span>{jobs.length} total records</span>
      </section>

      {loading ? (
        <div className="jobs-empty">
          <RefreshCw className="jobs-spin" size={22} />
          Loading vacancies...
        </div>
      ) : filteredJobs.length === 0 ? (
        <div className="jobs-empty">
          <BriefcaseBusiness size={34} />
          <h3>No vacancies found</h3>
          <p>Create a new vacancy or adjust your search filters.</p>
          <button className="jobs-primary-button" onClick={openCreateForm}>
            <Plus size={16} />
            Create vacancy
          </button>
        </div>
      ) : (
        <section className="jobs-table-container">
          <div className="jobs-table-scroll">
            <table className="jobs-table">
              <thead>
                <tr>
                  <th>Vacancy</th>
                  <th>Reference</th>
                  <th>Employment</th>
                  <th>Work mode</th>
                  <th>Deadline</th>
                  <th>Vacancies</th>
                  <th>Status</th>
                  <th>Actions</th>
                </tr>
              </thead>

              <tbody>
                {filteredJobs.map((job) => (
                  <tr key={job.id}>
                    <td>
                      <strong>{job.title}</strong>
                      <small>{job.location}</small>
                    </td>
                    <td>{job.reference_number}</td>
                    <td>{job.employment_type.replaceAll("_", " ")}</td>
                    <td>{job.work_mode.replaceAll("_", " ")}</td>
                    <td>{formatDate(job.application_deadline)}</td>
                    <td>{job.vacancies}</td>
                    <td>
                      <span className={`jobs-status ${job.status.toLowerCase()}`}>
                        {statusLabel(job.status)}
                      </span>
                    </td>
                    <td>
                      <div className="jobs-actions">
                        {["DRAFT", "PENDING_APPROVAL"].includes(job.status) && (
                          <button
                            title="Edit vacancy"
                            onClick={() => openEditForm(job)}
                          >
                            <Edit size={16} />
                          </button>
                        )}

                        {job.status === "DRAFT" && (
                          <button
                            title="Submit for approval"
                            onClick={() => handleAction(job, "submit")}
                          >
                            <Send size={16} />
                          </button>
                        )}

                        {job.status === "PENDING_APPROVAL" && (
                          <button
                            title="Publish vacancy"
                            onClick={() => handleAction(job, "publish")}
                          >
                            <Globe size={16} />
                          </button>
                        )}

                        {job.status === "PUBLISHED" && (
                          <button
                            title="Close vacancy"
                            onClick={() => handleAction(job, "close")}
                          >
                            <X size={16} />
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}

      {showForm && (
        <div
          className="jobs-modal-backdrop"
          onMouseDown={(event) => {
            if (event.target === event.currentTarget && !saving) {
              setShowForm(false);
            }
          }}
        >
          <section
            className="jobs-modal"
            role="dialog"
            aria-modal="true"
            aria-labelledby="jobs-modal-title"
          >
            <header className="jobs-modal-header">
              <div>
                <span>RECRUITMENT</span>
                <h2 id="jobs-modal-title">
                  {editingId ? "Edit vacancy" : "Create new vacancy"}
                </h2>
              </div>

              <button
                type="button"
                onClick={() => setShowForm(false)}
                disabled={saving}
                aria-label="Close form"
              >
                <X size={20} />
              </button>
            </header>

            <form onSubmit={handleSubmit}>
              <div className="jobs-form-grid">
                <label>
                  Job title *
                  <input
                    required
                    value={form.title}
                    onChange={(e) => updateField("title", e.target.value)}
                    placeholder="e.g. Software Engineer"
                  />
                </label>

                <label>
                  Reference number *
                  <input
                    required
                    value={form.reference_number}
                    onChange={(e) => updateField("reference_number", e.target.value)}
                    placeholder="e.g. WSI/HR/2026/001"
                  />
                </label>

                <label>
                  Department ID (optional)
                  <input
                    value={form.department}
                    onChange={(e) => updateField("department", e.target.value)}
                    placeholder="Department UUID"
                  />
                </label>

                <label>
                  Position ID (optional)
                  <input
                    value={form.position}
                    onChange={(e) => updateField("position", e.target.value)}
                    placeholder="Position UUID"
                  />
                </label>

                <label>
                  Employment type *
                  <select
                    value={form.employment_type}
                    onChange={(e) => updateField("employment_type", e.target.value)}
                  >
                    <option value="FULL_TIME">Full time</option>
                    <option value="PART_TIME">Part time</option>
                    <option value="CONTRACT">Contract</option>
                    <option value="TEMPORARY">Temporary</option>
                    <option value="INTERNSHIP">Internship</option>
                    <option value="CONSULTANCY">Consultancy</option>
                  </select>
                </label>

                <label>
                  Work mode *
                  <select
                    value={form.work_mode}
                    onChange={(e) => updateField("work_mode", e.target.value)}
                  >
                    <option value="ON_SITE">On site</option>
                    <option value="REMOTE">Remote</option>
                    <option value="HYBRID">Hybrid</option>
                  </select>
                </label>

                <label>
                  Work location *
                  <input
                    required
                    value={form.location}
                    onChange={(e) => updateField("location", e.target.value)}
                    placeholder="e.g. Eldoret, Kenya"
                  />
                </label>

                <label>
                  Number of vacancies *
                  <input
                    type="number"
                    min="1"
                    required
                    value={form.vacancies}
                    onChange={(e) => updateField("vacancies", Number(e.target.value))}
                  />
                </label>

                <label>
                  Minimum salary
                  <input
                    type="number"
                    min="0"
                    step="0.01"
                    value={form.salary_min}
                    onChange={(e) => updateField("salary_min", e.target.value)}
                  />
                </label>

                <label>
                  Maximum salary
                  <input
                    type="number"
                    min="0"
                    step="0.01"
                    value={form.salary_max}
                    onChange={(e) => updateField("salary_max", e.target.value)}
                  />
                </label>

                <label>
                  Salary currency
                  <select
                    value={form.salary_currency}
                    onChange={(e) => updateField("salary_currency", e.target.value)}
                  >
                    <option value="KES">KES - Kenyan Shilling</option>
                    <option value="USD">USD - US Dollar</option>
                    <option value="CAD">CAD - Canadian Dollar</option>
                    <option value="GBP">GBP - British Pound</option>
                    <option value="EUR">EUR - Euro</option>
                  </select>
                </label>

                <label>
                  Application deadline
                  <input
                    type="date"
                    value={form.application_deadline}
                    onChange={(e) => updateField("application_deadline", e.target.value)}
                  />
                </label>
              </div>

              <label className="jobs-full-field">
                Short summary *
                <textarea
                  required
                  rows={3}
                  value={form.summary}
                  onChange={(e) => updateField("summary", e.target.value)}
                  placeholder="A short overview of this opportunity..."
                />
              </label>

              <label className="jobs-full-field">
                Job description *
                <textarea
                  required
                  rows={5}
                  value={form.description}
                  onChange={(e) => updateField("description", e.target.value)}
                  placeholder="Describe the role and its purpose..."
                />
              </label>

              <label className="jobs-full-field">
                Responsibilities *
                <textarea
                  required
                  rows={4}
                  value={form.responsibilities}
                  onChange={(e) => updateField("responsibilities", e.target.value)}
                  placeholder="List the main responsibilities..."
                />
              </label>

              <label className="jobs-full-field">
                Requirements *
                <textarea
                  required
                  rows={4}
                  value={form.requirements}
                  onChange={(e) => updateField("requirements", e.target.value)}
                  placeholder="List the required experience and skills..."
                />
              </label>

              <label className="jobs-full-field">
                Qualifications
                <textarea
                  rows={3}
                  value={form.qualifications}
                  onChange={(e) => updateField("qualifications", e.target.value)}
                  placeholder="List academic or professional qualifications..."
                />
              </label>

              <label className="jobs-checkbox">
                <input
                  type="checkbox"
                  checked={form.salary_visible}
                  onChange={(e) => updateField("salary_visible", e.target.checked)}
                />
                Display salary range publicly
              </label>

              <footer className="jobs-form-footer">
                <button
                  type="button"
                  className="jobs-secondary-button"
                  onClick={() => setShowForm(false)}
                  disabled={saving}
                >
                  Cancel
                </button>

                <button
                  type="submit"
                  className="jobs-primary-button"
                  disabled={saving}
                >
                  {saving ? "Saving..." : editingId ? "Save changes" : "Create draft"}
                </button>
              </footer>
            </form>
          </section>
        </div>
      )}
    </main>
  );
}
