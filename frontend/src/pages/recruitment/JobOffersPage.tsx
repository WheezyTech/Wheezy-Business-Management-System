
import { useCallback, useEffect, useState } from "react";
import {
  FileText,
  Plus,
  RefreshCw,
  Search,
  Send,
  X,
  Wallet,
  CheckCircle,
  Clock,
} from "lucide-react";

import {
  getJobOffers,
  getApplications,
  createJobOffer,
  sendJobOffer,
} from "../../services/recruitmentApi";

import "./JobOffersPage.css";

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

interface JobOffer {
  id: string;
  application: string;
  application_number?: string;
  applicant_name?: string;
  job_title: string;
  employment_type: string;
  salary_amount: string | number;
  currency: string;
  start_date: string;
  expiry_date?: string | null;
  terms?: string;
  status: string;
  prepared_by_name?: string;
  approved_by_name?: string;
  sent_at?: string | null;
  accepted_at?: string | null;
}

interface Props {
  companyId: string;
}

const employmentTypes = [
  { value: "FULL_TIME", label: "Full time" },
  { value: "PART_TIME", label: "Part time" },
  { value: "CONTRACT", label: "Contract" },
  { value: "TEMPORARY", label: "Temporary" },
  { value: "INTERNSHIP", label: "Internship" },
  { value: "CONSULTANCY", label: "Consultancy" },
];

const formatDate = (value?: string | null) => {
  if (!value) return "—";

  return new Date(value).toLocaleDateString("en-KE", {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
};

const formatMoney = (amount: string | number, currency: string) => {
  const value = Number(amount);

  return `${currency} ${value.toLocaleString("en-KE", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  })}`;
};

const applicantName = (application: Application) => {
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

export default function JobOffersPage({ companyId }: Props) {
  const [offers, setOffers] = useState<JobOffer[]>([]);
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
    job_title: "",
    employment_type: "FULL_TIME",
    salary_amount: "",
    currency: "KES",
    start_date: "",
    expiry_date: "",
    terms: "",
  });

  const loadData = useCallback(async () => {
    if (!companyId) return;

    setLoading(true);
    setError("");

    try {
      const [offerData, applicationData] = await Promise.all([
        getJobOffers({ company_id: companyId }),
        getApplications({ company_id: companyId }),
      ]);

      setOffers(offerData);
      setApplications(
        applicationData.filter(
          (application: Application) =>
            application.status === "INTERVIEW"
        )
      );
    } catch (err: any) {
      setError(
        err?.response?.data?.detail ||
          "Unable to load job offers."
      );
    } finally {
      setLoading(false);
    }
  }, [companyId]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const resetForm = () => {
    setForm({
      application_id: "",
      job_title: "",
      employment_type: "FULL_TIME",
      salary_amount: "",
      currency: "KES",
      start_date: "",
      expiry_date: "",
      terms: "",
    });
  };

  const handleApplicationChange = (applicationId: string) => {
    const selected = applications.find(
      (application) => application.id === applicationId
    );

    setForm((previous) => ({
      ...previous,
      application_id: applicationId,
      job_title: selected?.job_title || "",
    }));
  };

  const handleCreate = async (event: React.FormEvent) => {
    event.preventDefault();
    setError("");
    setSuccess("");

    if (!form.application_id) {
      setError("Select an eligible application.");
      return;
    }

    if (!form.job_title.trim()) {
      setError("Enter the job title for this offer.");
      return;
    }

    const salary = Number(form.salary_amount);

    if (!Number.isFinite(salary) || salary <= 0) {
      setError("Enter a valid salary greater than zero.");
      return;
    }

    if (!form.start_date) {
      setError("Select the proposed employment start date.");
      return;
    }

    if (
      form.expiry_date &&
      form.expiry_date < new Date().toISOString().slice(0, 10)
    ) {
      setError("The offer expiry date cannot be in the past.");
      return;
    }

    if (
      form.expiry_date &&
      form.expiry_date < new Date().toISOString().slice(0, 10)
    ) {
      setError("The offer expiry date cannot be in the past.");
      return;
    }

    setSaving(true);

    try {
      await createJobOffer({
        application_id: form.application_id,
        job_title: form.job_title.trim(),
        employment_type: form.employment_type,
        salary_amount: salary,
        currency: form.currency,
        start_date: form.start_date,
        expiry_date: form.expiry_date || undefined,
        terms: form.terms,
      });

      setSuccess("Employment offer prepared successfully.");
      setShowCreate(false);
      resetForm();
      await loadData();
    } catch (err: any) {
      setError(
        err?.response?.data?.detail ||
          JSON.stringify(err?.response?.data) ||
          "Unable to prepare employment offer."
      );
    } finally {
      setSaving(false);
    }
  };

  const handleSend = async (offer: JobOffer) => {
    if (offer.status !== "DRAFT") return;

    const confirmed = window.confirm(
      `Send the employment offer for ${offer.applicant_name || "this applicant"} for approval and dispatch?`
    );

    if (!confirmed) return;

    setError("");
    setSuccess("");
    setSaving(true);

    try {
      await sendJobOffer(offer.id);
      setSuccess(
        "Offer sent successfully. Check the offer status for confirmation."
      );
      await loadData();
    } catch (err: any) {
      setError(
        err?.response?.data?.detail ||
          JSON.stringify(err?.response?.data) ||
          "Unable to send employment offer."
      );
    } finally {
      setSaving(false);
    }
  };

  const filteredOffers = offers.filter((offer) => {
    const query = search.toLowerCase();

    const matchesSearch =
      (offer.applicant_name || "").toLowerCase().includes(query) ||
      (offer.application_number || "").toLowerCase().includes(query) ||
      offer.job_title.toLowerCase().includes(query);

    const matchesStatus =
      statusFilter === "ALL" || offer.status === statusFilter;

    return matchesSearch && matchesStatus;
  });

  const count = (status: string) =>
    offers.filter((offer) => offer.status === status).length;

  return (
    <div className="job-offers-page">
      <div className="job-offers-header">
        <div>
          <h1>Employment Offers</h1>
          <p>Prepare, review and issue employment offers to successful candidates.</p>
        </div>

        <button
          className="offers-primary-btn"
          onClick={() => setShowCreate(true)}
        >
          <Plus size={18} />
          Prepare Offer
        </button>
      </div>

      {error && (
        <div className="offers-alert error">
          <span>{error}</span>
          <button onClick={() => setError("")}>
            <X size={16} />
          </button>
        </div>
      )}

      {success && (
        <div className="offers-alert success">
          <span>{success}</span>
          <button onClick={() => setSuccess("")}>
            <X size={16} />
          </button>
        </div>
      )}

      <div className="offers-stat-grid">
        <div className="offers-stat">
          <FileText />
          <div>
            <span>Total offers</span>
            <strong>{offers.length}</strong>
          </div>
        </div>

        <div className="offers-stat">
          <Clock />
          <div>
            <span>Draft</span>
            <strong>{count("DRAFT")}</strong>
          </div>
        </div>

        <div className="offers-stat">
          <Send />
          <div>
            <span>Sent</span>
            <strong>{count("SENT")}</strong>
          </div>
        </div>

        <div className="offers-stat">
          <CheckCircle />
          <div>
            <span>Accepted</span>
            <strong>{count("ACCEPTED")}</strong>
          </div>
        </div>
      </div>

      <div className="offers-toolbar">
        <div className="offers-search">
          <Search size={18} />
          <input
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            placeholder="Search candidate, application or job title..."
          />
        </div>

        <select
          value={statusFilter}
          onChange={(event) => setStatusFilter(event.target.value)}
        >
          <option value="ALL">All statuses</option>
          <option value="DRAFT">Draft</option>
          <option value="SENT">Sent</option>
          <option value="ACCEPTED">Accepted</option>
          <option value="DECLINED">Declined</option>
          <option value="WITHDRAWN">Withdrawn</option>
          <option value="EXPIRED">Expired</option>
        </select>

        <button
          className="offers-refresh-btn"
          onClick={loadData}
          disabled={loading}
        >
          <RefreshCw size={16} />
          Refresh
        </button>
      </div>

      <div className="offers-table-container">
        <table className="offers-table">
          <thead>
            <tr>
              <th>Candidate</th>
              <th>Position</th>
              <th>Employment type</th>
              <th>Salary</th>
              <th>Start date</th>
              <th>Offer expiry</th>
              <th>Status</th>
              <th>Actions</th>
            </tr>
          </thead>

          <tbody>
            {loading ? (
              <tr>
                <td colSpan={8} className="offers-empty">
                  Loading employment offers...
                </td>
              </tr>
            ) : filteredOffers.length === 0 ? (
              <tr>
                <td colSpan={8} className="offers-empty">
                  No employment offers found.
                </td>
              </tr>
            ) : (
              filteredOffers.map((offer) => (
                <tr key={offer.id}>
                  <td>
                    <strong>{offer.applicant_name || "Applicant"}</strong>
                    <small>{offer.application_number || "—"}</small>
                  </td>

                  <td>{offer.job_title}</td>

                  <td>
                    {employmentTypes.find(
                      (item) => item.value === offer.employment_type
                    )?.label || offer.employment_type}
                  </td>

                  <td className="offers-salary">
                    {formatMoney(offer.salary_amount, offer.currency)}
                  </td>

                  <td>{formatDate(offer.start_date)}</td>
                  <td>{formatDate(offer.expiry_date)}</td>

                  <td>
                    <span
                      className={`offers-status ${offer.status.toLowerCase()}`}
                    >
                      {offer.status}
                    </span>
                  </td>

                  <td>
                    {offer.status === "DRAFT" ? (
                      <button
                        className="offers-send-btn"
                        onClick={() => handleSend(offer)}
                        disabled={saving}
                      >
                        <Send size={14} />
                        Send
                      </button>
                    ) : (
                      <span className="offers-no-action">—</span>
                    )}
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      {showCreate && (
        <div className="offers-modal-backdrop">
          <div className="offers-modal">
            <div className="offers-modal-header">
              <div>
                <h2>Prepare Employment Offer</h2>
                <p>Create an offer for a candidate who has completed interviews.</p>
              </div>

              <button onClick={() => setShowCreate(false)}>
                <X />
              </button>
            </div>

            <form onSubmit={handleCreate}>
              <label>
                Candidate / Application
                <select
                  required
                  value={form.application_id}
                  onChange={(event) =>
                    handleApplicationChange(event.target.value)
                  }
                >
                  <option value="">Select candidate</option>
                  {applications.map((application) => (
                    <option key={application.id} value={application.id}>
                      {applicantName(application)} — {application.application_number}
                    </option>
                  ))}
                </select>

                {applications.length === 0 && (
                  <small>
                    No applications currently have INTERVIEW status.
                  </small>
                )}
              </label>

              <div className="offers-form-grid">
                <label>
                  Job title
                  <input
                    required
                    value={form.job_title}
                    onChange={(event) =>
                      setForm({ ...form, job_title: event.target.value })
                    }
                    placeholder="e.g. Software Engineer"
                  />
                </label>

                <label>
                  Employment type
                  <select
                    value={form.employment_type}
                    onChange={(event) =>
                      setForm({
                        ...form,
                        employment_type: event.target.value,
                      })
                    }
                  >
                    {employmentTypes.map((type) => (
                      <option key={type.value} value={type.value}>
                        {type.label}
                      </option>
                    ))}
                  </select>
                </label>

                <label>
                  Salary amount
                  <input
                    required
                    type="number"
                    min="0.01"
                    step="0.01"
                    value={form.salary_amount}
                    onChange={(event) =>
                      setForm({ ...form, salary_amount: event.target.value })
                    }
                    placeholder="e.g. 85000"
                  />
                </label>

                <label>
                  Currency
                  <select
                    value={form.currency}
                    onChange={(event) =>
                      setForm({ ...form, currency: event.target.value })
                    }
                  >
                    <option value="KES">KES - Kenyan Shilling</option>
                    <option value="USD">USD - US Dollar</option>
                    <option value="CAD">CAD - Canadian Dollar</option>
                    <option value="GBP">GBP - British Pound</option>
                    <option value="EUR">EUR - Euro</option>
                  </select>
                </label>

                <label>
                  Proposed start date
                  <input
                    required
                    type="date"
                    value={form.start_date}
                    onChange={(event) =>
                      setForm({ ...form, start_date: event.target.value })
                    }
                  />
                </label>

                <label>
                  Offer expiry date (optional)
                  <input
                    type="date"
                    value={form.expiry_date}
                    onChange={(event) =>
                      setForm({ ...form, expiry_date: event.target.value })
                    }
                  />
                </label>
              </div>

              <label>
                Employment terms and conditions
                <textarea
                  rows={5}
                  value={form.terms}
                  onChange={(event) =>
                    setForm({ ...form, terms: event.target.value })
                  }
                  placeholder="Enter working hours, benefits, probation, reporting arrangements and other employment conditions..."
                />
              </label>

              <div className="offers-form-note">
                <Wallet size={17} />
                <span>
                  Confirm the salary, currency, employment terms and start date
                  before sending the offer for approval.
                </span>
              </div>

              <div className="offers-modal-actions">
                <button
                  type="button"
                  className="offers-secondary-btn"
                  onClick={() => {
                    setShowCreate(false);
                    resetForm();
                  }}
                >
                  Cancel
                </button>

                <button
                  type="submit"
                  className="offers-primary-btn"
                  disabled={saving || applications.length === 0}
                >
                  {saving ? "Saving..." : "Save Draft Offer"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
