
import { useCallback, useEffect, useMemo, useState } from "react";
import {
  getCRMAccounts,
  getCRMLeads,
  getCRMContacts,
  getCRMOpportunities,
  getCRMActivities,
  getCRMFollowUps,
  createCRMLead,
  createCRMAccount,
  createCRMContact,
  createCRMOpportunity,
  createCRMActivity,
  createCRMFollowUp,
  convertCRMLead,
  changeCRMLeadStatus,
  changeCRMOpportunityStage,
  completeCRMFollowUp,
  cancelCRMFollowUp,
  type CRMAccount,
  type CRMLead,
  type CRMContact,
  type CRMOpportunity,
  type CRMActivity,
  type CRMFollowUp,
} from "../../services/crmApi";

import "./CRMWorkspacePage.css";

type Tab =
  | "leads"
  | "accounts"
  | "contacts"
  | "opportunities"
  | "activities"
  | "followups"
  | "reports";

interface Props {
  companyId: string;
}

type FieldOption = {
  value: string;
  label: string;
};

function Field({
  label,
  name,
  value,
  onChange,
  type = "text",
  options,
  required = false,
}: {
  label: string;
  name: string;
  value: string;
  onChange: (name: string, value: string) => void;
  type?: string;
  options?: FieldOption[];
  required?: boolean;
}) {
  return (
    <label className="crm-field">
      <span>{label}{required ? " *" : ""}</span>
      {options ? (
        <select
          value={value}
          required={required}
          onChange={(e) => onChange(name, e.target.value)}
        >
          <option value="">Select {label}</option>
          {options.map((option) => (
            <option key={option.value} value={option.value}>
              {option.label}
            </option>
          ))}
        </select>
      ) : (
        <input
          type={type}
          value={value}
          required={required}
          onChange={(e) => onChange(name, e.target.value)}
        />
      )}
    </label>
  );
}

const tabs: { id: Tab; label: string }[] = [
  { id: "leads", label: "Leads" },
  { id: "accounts", label: "Accounts" },
  { id: "contacts", label: "Contacts" },
  { id: "opportunities", label: "Opportunities" },
  { id: "activities", label: "Activities" },
  { id: "followups", label: "Follow-ups" },
  { id: "reports", label: "Reports" },
];

const emptyForm: Record<string, string> = {};

const money = (amount: string | number, currency = "KES") =>
  new Intl.NumberFormat("en-KE", {
    style: "currency",
    currency,
    maximumFractionDigits: 0,
  }).format(Number(amount || 0));

const displayDate = (value?: string | null) =>
  value ? new Date(value).toLocaleString("en-KE") : "—";

export default function CRMWorkspacePage({ companyId }: Props) {
  const [activeTab, setActiveTab] = useState<Tab>("leads");
  const [accounts, setAccounts] = useState<CRMAccount[]>([]);
  const [leads, setLeads] = useState<CRMLead[]>([]);
  const [contacts, setContacts] = useState<CRMContact[]>([]);
  const [opportunities, setOpportunities] = useState<CRMOpportunity[]>([]);
  const [activities, setActivities] = useState<CRMActivity[]>([]);
  const [followUps, setFollowUps] = useState<CRMFollowUp[]>([]);

  const [form, setForm] = useState<Record<string, string>>(emptyForm);
  const [showForm, setShowForm] = useState(false);
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const loadData = useCallback(async () => {
    if (!companyId) {
      setError("Select a company before opening CRM.");
      setLoading(false);
      return;
    }

    setLoading(true);
    setError("");

    try {
      const [
        accountRows,
        leadRows,
        contactRows,
        opportunityRows,
        activityRows,
        followUpRows,
      ] = await Promise.all([
        getCRMAccounts(companyId),
        getCRMLeads(companyId),
        getCRMContacts(companyId),
        getCRMOpportunities(companyId),
        getCRMActivities(companyId),
        getCRMFollowUps(companyId),
      ]);

      setAccounts(accountRows);
      setLeads(leadRows);
      setContacts(contactRows);
      setOpportunities(opportunityRows);
      setActivities(activityRows);
      setFollowUps(followUpRows);
    } catch (err: any) {
      setError(
        err?.response?.data?.detail ||
        err?.response?.data?.message ||
        JSON.stringify(err?.response?.data || "Unable to load CRM records."),
      );
    } finally {
      setLoading(false);
    }
  }, [companyId]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const updateField = (name: string, value: string) => {
    setForm((current) => ({ ...current, [name]: value }));
  };

  const resetForm = () => {
    setForm({});
    setShowForm(false);
  };

  const filtered = <T extends object>(
    rows: T[],
    fields: (keyof T)[],
  ) =>
    rows.filter((row) =>
      fields.some((field) =>
        String(row[field] ?? "")
          .toLowerCase()
          .includes(search.toLowerCase()),
      ),
    );

  const accountOptions = accounts.map((account) => ({
    value: account.id,
    label: account.name,
  }));

  const leadOptions = leads
    .filter((lead) => lead.status !== "CONVERTED")
    .map((lead) => ({ value: lead.id, label: lead.full_name }));

  const contactOptions = contacts.map((contact) => ({
    value: contact.id,
    label: contact.full_name,
  }));

  const opportunityOptions = opportunities.map((item) => ({
    value: item.id,
    label: item.title,
  }));

  const submitForm = async (event: React.FormEvent) => {
    event.preventDefault();
    setSaving(true);
    setError("");
    setSuccess("");

    try {
      if (activeTab === "leads") {
        await createCRMLead(companyId, {
          first_name: form.first_name,
          last_name: form.last_name,
          job_title: form.job_title,
          organization_name: form.organization_name,
          email: form.email,
          phone: form.phone,
          source: form.source || "OTHER",
          rating: form.rating || "WARM",
          estimated_value: form.estimated_value || "0",
          currency_code: form.currency_code || "KES",
          assigned_to: form.assigned_to || null,
        });
        setSuccess("Lead created successfully.");
      }

      if (activeTab === "accounts") {
        await createCRMAccount(companyId, {
          name: form.name,
          account_type: (form.account_type || "PROSPECT") as CRMAccount["account_type"],
          industry: form.industry,
          website: form.website,
          email: form.email,
          phone: form.phone,
          country: form.country || "Kenya",
          owner: form.owner || null,
        });
        setSuccess("Account created successfully.");
      }

      if (activeTab === "contacts") {
        await createCRMContact(companyId, {
          first_name: form.first_name,
          last_name: form.last_name,
          job_title: form.job_title,
          email: form.email,
          phone: form.phone,
          account: form.account || null,
          lead: form.lead || null,
          is_primary: form.is_primary === "true",
        });
        setSuccess("Contact created successfully.");
      }

      if (activeTab === "opportunities") {
        await createCRMOpportunity(companyId, {
          title: form.title,
          description: form.description,
          account: form.account,
          primary_contact: form.primary_contact || null,
          amount: form.amount || "0",
          currency_code: form.currency_code || "KES",
          probability: Number(form.probability || 10),
          expected_close_date: form.expected_close_date || null,
          assigned_to: form.assigned_to || null,
        });
        setSuccess("Sales opportunity created successfully.");
      }

      if (activeTab === "activities") {
        await createCRMActivity(companyId, {
          activity_type: form.activity_type || "NOTE",
          subject: form.subject,
          description: form.description,
          activity_date: form.activity_date || new Date().toISOString(),
          lead: form.lead || null,
          account: form.account || null,
          contact: form.contact || null,
          opportunity: form.opportunity || null,
        });
        setSuccess("CRM activity recorded successfully.");
      }

      if (activeTab === "followups") {
        await createCRMFollowUp(companyId, {
          title: form.title,
          description: form.description,
          due_at: form.due_at,
          lead: form.lead || null,
          account: form.account || null,
          opportunity: form.opportunity || null,
          assigned_to: form.assigned_to || null,
        });
        setSuccess("Follow-up created successfully.");
      }

      resetForm();
      await loadData();
    } catch (err: any) {
      setError(
        err?.response?.data?.detail ||
        JSON.stringify(err?.response?.data || "Unable to save CRM record."),
      );
    } finally {
      setSaving(false);
    }
  };

  const convertLead = async (lead: CRMLead) => {
    if (!window.confirm(`Convert ${lead.full_name} into a customer account?`)) {
      return;
    }

    try {
      setError("");
      await convertCRMLead(lead.id, "CUSTOMER");
      setSuccess(`${lead.full_name} converted into an account.`);
      await loadData();
    } catch (err: any) {
      setError(
        err?.response?.data?.detail ||
        JSON.stringify(err?.response?.data || "Lead conversion failed."),
      );
    }
  };

  const updateLeadStatus = async (lead: CRMLead, status: string) => {
    try {
      await changeCRMLeadStatus(lead.id, status);
      setSuccess(`Lead ${lead.full_name} updated to ${status}.`);
      await loadData();
    } catch (err: any) {
      setError(
        err?.response?.data?.detail ||
        JSON.stringify(err?.response?.data || "Unable to update lead status."),
      );
    }
  };

  const moveOpportunity = async (
    opportunity: CRMOpportunity,
    stage: string,
  ) => {
    let lostReason = "";

    if (stage === "LOST") {
      lostReason = window.prompt("Enter the reason for losing this opportunity:") || "";
      if (!lostReason.trim()) return;
    }

    try {
      setError("");
      await changeCRMOpportunityStage(
        opportunity.id,
        stage,
        lostReason,
      );
      setSuccess(`Opportunity moved to ${stage}.`);
      await loadData();
    } catch (err: any) {
      setError(
        err?.response?.data?.detail ||
        JSON.stringify(err?.response?.data || "Stage update failed."),
      );
    }
  };

  const finishFollowUp = async (item: CRMFollowUp) => {
    try {
      await completeCRMFollowUp(item.id);
      setSuccess("Follow-up completed.");
      await loadData();
    } catch (err: any) {
      setError(
        err?.response?.data?.detail ||
        JSON.stringify(err?.response?.data || "Unable to complete follow-up."),
      );
    }
  };

  const stopFollowUp = async (item: CRMFollowUp) => {
    if (!window.confirm("Cancel this follow-up?")) return;

    try {
      await cancelCRMFollowUp(item.id);
      setSuccess("Follow-up cancelled.");
      await loadData();
    } catch (err: any) {
      setError(
        err?.response?.data?.detail ||
        JSON.stringify(err?.response?.data || "Unable to cancel follow-up."),
      );
    }
  };

  const report = useMemo(() => {
    const openLeads = leads.filter(
      (item) => !["CONVERTED", "LOST", "UNQUALIFIED"].includes(item.status),
    );
    const openDeals = opportunities.filter(
      (item) => !["WON", "LOST"].includes(item.stage),
    );

    return {
      openLeads: openLeads.length,
      convertedLeads: leads.filter((item) => item.status === "CONVERTED").length,
      customers: accounts.filter((item) => item.account_type === "CUSTOMER").length,
      openDeals: openDeals.length,
      pipeline: openDeals.reduce((sum, item) => sum + Number(item.amount || 0), 0),
      weighted: openDeals.reduce(
        (sum, item) =>
          sum + Number(item.amount || 0) * Number(item.probability || 0) / 100,
        0,
      ),
      won: opportunities
        .filter((item) => item.stage === "WON")
        .reduce((sum, item) => sum + Number(item.amount || 0), 0),
      overdue: followUps.filter(
        (item) =>
          item.status === "PENDING" &&
          new Date(item.due_at).getTime() < Date.now(),
      ).length,
    };
  }, [leads, accounts, opportunities, followUps]);

  const renderForm = () => {
    if (!showForm) return null;

    const field = (
      label: string,
      name: string,
      type = "text",
      required = false,
      options?: FieldOption[],
    ) => (
      <Field
        key={name}
        label={label}
        name={name}
        type={type}
        value={form[name] || ""}
        onChange={updateField}
        required={required}
        options={options}
      />
    );

    return (
      <form className="crm-work-form" onSubmit={submitForm}>
        <div className="crm-form-heading">
          <h3>New {activeTab === "followups" ? "Follow-up" : activeTab.slice(0, -1)}</h3>
          <button type="button" onClick={resetForm}>Close</button>
        </div>

        <div className="crm-form-grid">
          {activeTab === "leads" && <>
            {field("First name", "first_name", "text", true)}
            {field("Last name", "last_name", "text", true)}
            {field("Organization", "organization_name")}
            {field("Job title", "job_title")}
            {field("Email", "email", "email")}
            {field("Phone", "phone", "tel", true)}
            {field("Lead source", "source", "text", false, [
              { value: "WEBSITE", label: "Website" },
              { value: "REFERRAL", label: "Referral" },
              { value: "SOCIAL_MEDIA", label: "Social media" },
              { value: "EMAIL", label: "Email" },
              { value: "PHONE", label: "Phone" },
              { value: "ADVERTISING", label: "Advertising" },
              { value: "WALK_IN", label: "Walk-in" },
              { value: "OTHER", label: "Other" },
            ])}
            {field("Lead rating", "rating", "text", false, [
              { value: "HOT", label: "Hot" },
              { value: "WARM", label: "Warm" },
              { value: "COLD", label: "Cold" },
            ])}
            {field("Estimated value (KES)", "estimated_value", "number")}
            {field("Assigned staff user ID", "assigned_to")}
          </>}

          {activeTab === "accounts" && <>
            {field("Account name", "name", "text", true)}
            {field("Account type", "account_type", "text", true, [
              { value: "PROSPECT", label: "Prospect" },
              { value: "CUSTOMER", label: "Customer" },
              { value: "PARTNER", label: "Partner" },
              { value: "SUPPLIER", label: "Supplier" },
            ])}
            {field("Industry", "industry")}
            {field("Website", "website", "url")}
            {field("Email", "email", "email")}
            {field("Phone", "phone", "tel")}
            {field("Country", "country")}
            {field("Owner user ID", "owner")}
          </>}

          {activeTab === "contacts" && <>
            {field("First name", "first_name", "text", true)}
            {field("Last name", "last_name", "text", true)}
            {field("Job title", "job_title")}
            {field("Email", "email", "email")}
            {field("Phone", "phone", "tel")}
            {field("Account", "account", "text", false, accountOptions)}
            {field("Lead", "lead", "text", false, leadOptions)}
            {field("Primary contact?", "is_primary", "text", false, [
              { value: "true", label: "Yes" },
              { value: "false", label: "No" },
            ])}
          </>}

          {activeTab === "opportunities" && <>
            {field("Opportunity title", "title", "text", true)}
            {field("Account", "account", "text", true, accountOptions)}
            {field("Primary contact", "primary_contact", "text", false, contactOptions)}
            {field("Amount", "amount", "number", true)}
            {field("Currency", "currency_code")}
            {field("Probability (%)", "probability", "number")}
            {field("Expected close date", "expected_close_date", "date")}
            {field("Assigned staff user ID", "assigned_to")}
          </>}

          {activeTab === "activities" && <>
            {field("Subject", "subject", "text", true)}
            {field("Activity type", "activity_type", "text", true, [
              { value: "CALL", label: "Call" },
              { value: "EMAIL", label: "Email" },
              { value: "MEETING", label: "Meeting" },
              { value: "NOTE", label: "Note" },
              { value: "DEMONSTRATION", label: "Demonstration" },
              { value: "OTHER", label: "Other" },
            ])}
            {field("Lead", "lead", "text", false, leadOptions)}
            {field("Account", "account", "text", false, accountOptions)}
            {field("Contact", "contact", "text", false, contactOptions)}
            {field("Opportunity", "opportunity", "text", false, opportunityOptions)}
            {field("Date and time", "activity_date", "datetime-local")}
            <label className="crm-field crm-field-wide">
              <span>Description</span>
              <textarea
                value={form.description || ""}
                onChange={(e) => updateField("description", e.target.value)}
              />
            </label>
          </>}

          {activeTab === "followups" && <>
            {field("Task title", "title", "text", true)}
            {field("Due date and time", "due_at", "datetime-local", true)}
            {field("Lead", "lead", "text", false, leadOptions)}
            {field("Account", "account", "text", false, accountOptions)}
            {field("Opportunity", "opportunity", "text", false, opportunityOptions)}
            {field("Assigned staff user ID", "assigned_to")}
            <label className="crm-field crm-field-wide">
              <span>Description</span>
              <textarea
                value={form.description || ""}
                onChange={(e) => updateField("description", e.target.value)}
              />
            </label>
          </>}
        </div>

        <div className="crm-form-actions">
          <button type="button" className="crm-button secondary" onClick={resetForm}>
            Cancel
          </button>
          <button type="submit" className="crm-button primary" disabled={saving}>
            {saving ? "Saving..." : "Save record"}
          </button>
        </div>
      </form>
    );
  };

  const renderContent = () => {
    if (activeTab === "leads") {
      const rows = filtered(leads, [
        "full_name", "organization_name", "email", "phone", "status",
      ]);
      return (
        <div className="crm-record-list">
          {rows.map((lead) => (
            <article className="crm-record" key={lead.id}>
              <div>
                <strong>{lead.full_name}</strong>
                <p>{lead.organization_name || "Individual prospect"} · {lead.phone}</p>
                <small>{lead.email || "No email"} · {lead.source} · {lead.rating}</small>
              </div>
              <div className="crm-record-side">
                <span className={`crm-status ${lead.status.toLowerCase()}`}>
                  {lead.status.replaceAll("_", " ")}
                </span>
                <strong>{money(lead.estimated_value, lead.currency_code)}</strong>
                {lead.status === "NEW" && (
                  <button
                    className="crm-button small"
                    onClick={() => updateLeadStatus(lead, "CONTACTED")}
                  >
                    Mark contacted
                  </button>
                )}
                {["NEW", "CONTACTED"].includes(lead.status) && (
                  <button
                    className="crm-button small"
                    onClick={() => updateLeadStatus(lead, "QUALIFIED")}
                  >
                    Qualify lead
                  </button>
                )}
                {lead.status === "QUALIFIED" && (
                  <button
                    className="crm-button small primary"
                    onClick={() => convertLead(lead)}
                  >
                    Convert to account
                  </button>
                )}
              </div>
            </article>
          ))}
          {!rows.length && <p className="crm-empty">No matching leads.</p>}
        </div>
      );
    }

    if (activeTab === "accounts") {
      const rows = filtered(accounts, ["name", "email", "phone", "industry"]);
      return (
        <div className="crm-record-list">
          {rows.map((account) => (
            <article className="crm-record" key={account.id}>
              <div>
                <strong>{account.name}</strong>
                <p>{account.industry || "Industry not specified"} · {account.country}</p>
                <small>{account.email || "No email"} · {account.phone || "No phone"}</small>
              </div>
              <div className="crm-record-side">
                <span className="crm-status">{account.account_type}</span>
                <span>{account.status}</span>
              </div>
            </article>
          ))}
          {!rows.length && <p className="crm-empty">No matching accounts.</p>}
        </div>
      );
    }

    if (activeTab === "contacts") {
      const rows = filtered(contacts, ["full_name", "email", "phone", "job_title"]);
      return (
        <div className="crm-record-list">
          {rows.map((contact) => (
            <article className="crm-record" key={contact.id}>
              <div>
                <strong>{contact.full_name}</strong>
                <p>{contact.job_title || "Contact"} · {contact.email}</p>
                <small>{contact.account_name || contact.lead_name || "No linked record"}</small>
              </div>
              <div className="crm-record-side">
                <span>{contact.phone}</span>
                {contact.is_primary && <span className="crm-status">Primary</span>}
              </div>
            </article>
          ))}
          {!rows.length && <p className="crm-empty">No matching contacts.</p>}
        </div>
      );
    }

    if (activeTab === "opportunities") {
      const rows = filtered(opportunities, ["title", "account_name", "stage"]);
      return (
        <div className="crm-record-list">
          {rows.map((item) => (
            <article className="crm-record" key={item.id}>
              <div>
                <strong>{item.title}</strong>
                <p>{item.account_name} · {item.stage.replaceAll("_", " ")}</p>
                <small>
                  Probability: {item.probability}% · Expected close: {item.expected_close_date || "Not set"}
                </small>
              </div>
              <div className="crm-record-side">
                <strong>{money(item.amount, item.currency_code)}</strong>
                {item.stage !== "WON" && item.stage !== "LOST" && (
                  <div className="crm-action-row">
                    {item.stage === "QUALIFICATION" && (
                      <button className="crm-button small" onClick={() => moveOpportunity(item, "NEEDS_ANALYSIS")}>Needs analysis</button>
                    )}
                    {item.stage === "NEEDS_ANALYSIS" && (
                      <button className="crm-button small" onClick={() => moveOpportunity(item, "PROPOSAL")}>Proposal</button>
                    )}
                    {item.stage === "PROPOSAL" && (
                      <button className="crm-button small" onClick={() => moveOpportunity(item, "NEGOTIATION")}>Negotiation</button>
                    )}
                    {item.stage === "NEGOTIATION" && (
                      <button className="crm-button small primary" onClick={() => moveOpportunity(item, "WON")}>Mark won</button>
                    )}
                    <button className="crm-button small danger" onClick={() => moveOpportunity(item, "LOST")}>Lost</button>
                  </div>
                )}
              </div>
            </article>
          ))}
          {!rows.length && <p className="crm-empty">No matching opportunities.</p>}
        </div>
      );
    }

    if (activeTab === "activities") {
      const rows = filtered(activities, ["subject", "activity_type", "description"]);
      return (
        <div className="crm-record-list">
          {rows.map((activity) => (
            <article className="crm-record" key={activity.id}>
              <div>
                <strong>{activity.subject}</strong>
                <p>{activity.activity_type} · {activity.account_name || activity.lead_name || activity.opportunity_title || "CRM record"}</p>
                <small>{activity.description}</small>
              </div>
              <div className="crm-record-side">
                <span>{displayDate(activity.activity_date)}</span>
                <small>{activity.created_by_name}</small>
              </div>
            </article>
          ))}
          {!rows.length && <p className="crm-empty">No matching activities.</p>}
        </div>
      );
    }

    if (activeTab === "followups") {
      const rows = filtered(followUps, ["title", "description", "status"]);
      return (
        <div className="crm-record-list">
          {rows.map((item) => (
            <article className="crm-record" key={item.id}>
              <div>
                <strong>{item.title}</strong>
                <p>{item.description || "No description"}</p>
                <small>Due: {displayDate(item.due_at)} · {item.assigned_to_name || "Unassigned"}</small>
              </div>
              <div className="crm-record-side">
                <span className="crm-status">{item.status}</span>
                {item.status === "PENDING" && (
                  <div className="crm-action-row">
                    <button className="crm-button small primary" onClick={() => finishFollowUp(item)}>Complete</button>
                    <button className="crm-button small danger" onClick={() => stopFollowUp(item)}>Cancel</button>
                  </div>
                )}
              </div>
            </article>
          ))}
          {!rows.length && <p className="crm-empty">No matching follow-ups.</p>}
        </div>
      );
    }

    return (
      <div className="crm-report-grid">
        <article><span>Open leads</span><strong>{report.openLeads}</strong></article>
        <article><span>Converted leads</span><strong>{report.convertedLeads}</strong></article>
        <article><span>Customer accounts</span><strong>{report.customers}</strong></article>
        <article><span>Open opportunities</span><strong>{report.openDeals}</strong></article>
        <article><span>Pipeline value</span><strong>{money(report.pipeline)}</strong></article>
        <article><span>Weighted pipeline</span><strong>{money(report.weighted)}</strong></article>
        <article><span>Won opportunity value</span><strong>{money(report.won)}</strong></article>
        <article><span>Overdue follow-ups</span><strong>{report.overdue}</strong></article>
      </div>
    );
  };

  if (loading) {
    return <div className="crm-work-loading">Loading CRM workspace...</div>;
  }

  return (
    <main className="crm-workspace">
      <header className="crm-work-header">
        <div>
          <span className="crm-work-eyebrow">WHEEZY SYSTEMS AND INNOVATIONS</span>
          <h1>Customer Relationship Management</h1>
          <p>Manage prospects, clients, sales opportunities and customer engagement.</p>
        </div>
        <button className="crm-button" onClick={loadData}>Refresh data</button>
      </header>

      {error && <div className="crm-work-error">{error}</div>}
      {success && <div className="crm-work-success">{success}</div>}

      <nav className="crm-tabs">
        {tabs.map((tab) => (
          <button
            key={tab.id}
            className={activeTab === tab.id ? "active" : ""}
            onClick={() => {
              setActiveTab(tab.id);
              setSearch("");
              resetForm();
              setError("");
              setSuccess("");
            }}
          >
            {tab.label}
          </button>
        ))}
      </nav>

      <section className="crm-work-panel">
        <div className="crm-work-toolbar">
          <div>
            <h2>{tabs.find((tab) => tab.id === activeTab)?.label}</h2>
            <p>Manage your company's CRM records.</p>
          </div>

          {activeTab !== "reports" && (
            <button
              className="crm-button primary"
              onClick={() => {
                setForm({});
                setShowForm(true);
              }}
            >
              + Add new
            </button>
          )}
        </div>

        {renderForm()}

        {activeTab !== "reports" && (
          <input
            className="crm-search"
            placeholder={`Search ${activeTab}...`}
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        )}

        {renderContent()}
      </section>
    </main>
  );
}
