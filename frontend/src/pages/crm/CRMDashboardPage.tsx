
import { useCallback, useEffect, useMemo, useState } from "react";
import {
  Users,
  Building2,
  BriefcaseBusiness,
  CalendarClock,
  Phone,
  TrendingUp,
  RefreshCw,
  AlertCircle,
  ArrowUpRight,
} from "lucide-react";

import {
  getCRMAccounts,
  getCRMLeads,
  getCRMOpportunities,
  getCRMFollowUps,
  getCRMActivities,
  type CRMAccount,
  type CRMLead,
  type CRMOpportunity,
  type CRMFollowUp,
  type CRMActivity,
} from "../../services/crmApi";

import "./CRMDashboardPage.css";

interface Props {
  companyId: string;
}

const currency = (amount: number, code = "KES") =>
  new Intl.NumberFormat("en-KE", {
    style: "currency",
    currency: code,
    maximumFractionDigits: 0,
  }).format(amount);

const dateTime = (value: string) =>
  new Date(value).toLocaleString("en-KE", {
    dateStyle: "medium",
    timeStyle: "short",
  });

export default function CRMDashboardPage({ companyId }: Props) {
  const [accounts, setAccounts] = useState<CRMAccount[]>([]);
  const [leads, setLeads] = useState<CRMLead[]>([]);
  const [opportunities, setOpportunities] = useState<CRMOpportunity[]>([]);
  const [followUps, setFollowUps] = useState<CRMFollowUp[]>([]);
  const [activities, setActivities] = useState<CRMActivity[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadDashboard = useCallback(async () => {
    if (!companyId) {
      setError("Select a company to view its CRM dashboard.");
      setLoading(false);
      return;
    }

    try {
      setLoading(true);
      setError("");

      const [
        accountData,
        leadData,
        opportunityData,
        followUpData,
        activityData,
      ] = await Promise.all([
        getCRMAccounts(companyId),
        getCRMLeads(companyId),
        getCRMOpportunities(companyId),
        getCRMFollowUps(companyId),
        getCRMActivities(companyId),
      ]);

      setAccounts(accountData);
      setLeads(leadData);
      setOpportunities(opportunityData);
      setFollowUps(followUpData);
      setActivities(activityData);
    } catch (err: any) {
      setError(
        err?.response?.data?.detail ||
        err?.response?.data?.message ||
        "Unable to load CRM dashboard. Check your access and API connection.",
      );
    } finally {
      setLoading(false);
    }
  }, [companyId]);

  useEffect(() => {
    loadDashboard();
  }, [loadDashboard]);

  const stats = useMemo(() => {
    const activeAccounts = accounts.filter(
      (item) => item.status === "ACTIVE",
    ).length;

    const openLeads = leads.filter(
      (item) =>
        !["CONVERTED", "LOST", "UNQUALIFIED"].includes(item.status),
    ).length;

    const openOpportunities = opportunities.filter(
      (item) => !["WON", "LOST"].includes(item.stage),
    );

    const pipelineValue = openOpportunities.reduce(
      (total, item) => total + Number(item.amount || 0),
      0,
    );

    const weightedPipeline = openOpportunities.reduce(
      (total, item) =>
        total +
        Number(item.amount || 0) * (Number(item.probability || 0) / 100),
      0,
    );

    const wonValue = opportunities
      .filter((item) => item.stage === "WON")
      .reduce((total, item) => total + Number(item.amount || 0), 0);

    const pendingFollowUps = followUps.filter(
      (item) => item.status === "PENDING",
    );

    const overdueFollowUps = pendingFollowUps.filter(
      (item) => new Date(item.due_at).getTime() < Date.now(),
    );

    return {
      activeAccounts,
      openLeads,
      openOpportunities: openOpportunities.length,
      pipelineValue,
      weightedPipeline,
      wonValue,
      pendingFollowUps: pendingFollowUps.length,
      overdueFollowUps: overdueFollowUps.length,
    };
  }, [accounts, leads, opportunities, followUps]);

  const pipelineStages = [
    { key: "QUALIFICATION", label: "Qualification" },
    { key: "NEEDS_ANALYSIS", label: "Needs analysis" },
    { key: "PROPOSAL", label: "Proposal" },
    { key: "NEGOTIATION", label: "Negotiation" },
    { key: "WON", label: "Won" },
    { key: "LOST", label: "Lost" },
  ];

  const stageCounts = pipelineStages.map((stage) => {
    const items = opportunities.filter(
      (item) => item.stage === stage.key,
    );

    return {
      ...stage,
      count: items.length,
      amount: items.reduce(
        (total, item) => total + Number(item.amount || 0),
        0,
      ),
    };
  });

  const upcomingFollowUps = [...followUps]
    .filter((item) => item.status === "PENDING")
    .sort(
      (a, b) =>
        new Date(a.due_at).getTime() - new Date(b.due_at).getTime(),
    )
    .slice(0, 6);

  const recentActivities = [...activities]
    .sort(
      (a, b) =>
        new Date(b.activity_date).getTime() -
        new Date(a.activity_date).getTime(),
    )
    .slice(0, 6);

  if (loading) {
    return (
      <div className="crm-loading">
        <RefreshCw className="crm-spin" size={22} />
        <span>Loading CRM dashboard...</span>
      </div>
    );
  }

  return (
    <main className="crm-dashboard">
      <header className="crm-page-header">
        <div>
          <span className="crm-eyebrow">CUSTOMER RELATIONSHIP MANAGEMENT</span>
          <h1>CRM Dashboard</h1>
          <p>Monitor clients, leads, sales opportunities and follow-ups.</p>
        </div>

        <button
          type="button"
          className="crm-refresh-button"
          onClick={loadDashboard}
        >
          <RefreshCw size={16} />
          Refresh
        </button>
      </header>

      {error && (
        <div className="crm-error">
          <AlertCircle size={18} />
          {error}
        </div>
      )}

      <section className="crm-stat-grid">
        <article className="crm-stat-card">
          <div className="crm-stat-icon blue">
            <Users size={21} />
          </div>
          <span>Open Leads</span>
          <strong>{stats.openLeads}</strong>
          <small>{leads.length} total lead records</small>
        </article>

        <article className="crm-stat-card">
          <div className="crm-stat-icon green">
            <Building2 size={21} />
          </div>
          <span>Active Accounts</span>
          <strong>{stats.activeAccounts}</strong>
          <small>{accounts.length} total accounts</small>
        </article>

        <article className="crm-stat-card">
          <div className="crm-stat-icon purple">
            <BriefcaseBusiness size={21} />
          </div>
          <span>Open Opportunities</span>
          <strong>{stats.openOpportunities}</strong>
          <small>{currency(stats.pipelineValue)} pipeline value</small>
        </article>

        <article className="crm-stat-card">
          <div className="crm-stat-icon orange">
            <CalendarClock size={21} />
          </div>
          <span>Pending Follow-ups</span>
          <strong>{stats.pendingFollowUps}</strong>
          <small>{stats.overdueFollowUps} overdue</small>
        </article>
      </section>

      <section className="crm-highlight-grid">
        <article className="crm-highlight-card">
          <span>Weighted Sales Pipeline</span>
          <strong>{currency(stats.weightedPipeline)}</strong>
          <small>Opportunity amount multiplied by its probability</small>
        </article>

        <article className="crm-highlight-card">
          <span>Won Opportunities</span>
          <strong>{currency(stats.wonValue)}</strong>
          <small>Value of opportunities marked won</small>
        </article>

        <article className="crm-highlight-card">
          <span>Total CRM Activities</span>
          <strong>{activities.length}</strong>
          <small>Recorded calls, emails, meetings and notes</small>
        </article>
      </section>

      <section className="crm-content-grid">
        <article className="crm-panel">
          <div className="crm-panel-heading">
            <div>
              <h2>Sales Pipeline</h2>
              <p>Opportunities grouped by their current stage</p>
            </div>
            <TrendingUp size={20} />
          </div>

          <div className="crm-pipeline-list">
            {stageCounts.map((stage) => (
              <div className="crm-pipeline-row" key={stage.key}>
                <div className="crm-pipeline-label">
                  <span>{stage.label}</span>
                  <strong>{stage.count}</strong>
                </div>
                <div className="crm-pipeline-track">
                  <div
                    className="crm-pipeline-fill"
                    style={{
                      width: `${
                        opportunities.length
                          ? (stage.count / opportunities.length) * 100
                          : 0
                      }%`,
                    }}
                  />
                </div>
                <small>{currency(stage.amount)}</small>
              </div>
            ))}
          </div>
        </article>

        <article className="crm-panel">
          <div className="crm-panel-heading">
            <div>
              <h2>Follow-up Reminders</h2>
              <p>Your next pending customer actions</p>
            </div>
            <CalendarClock size={20} />
          </div>

          {upcomingFollowUps.length === 0 ? (
            <div className="crm-empty">No pending follow-ups.</div>
          ) : (
            <div className="crm-activity-list">
              {upcomingFollowUps.map((item) => (
                <div className="crm-activity-item" key={item.id}>
                  <div className="crm-activity-icon">
                    <Phone size={17} />
                  </div>
                  <div className="crm-activity-details">
                    <strong>{item.title}</strong>
                    <span>{item.assigned_to_name || "Unassigned"}</span>
                    <small>{dateTime(item.due_at)}</small>
                  </div>
                  {new Date(item.due_at).getTime() < Date.now() && (
                    <span className="crm-overdue-label">Overdue</span>
                  )}
                </div>
              ))}
            </div>
          )}
        </article>
      </section>

      <section className="crm-panel crm-recent-panel">
        <div className="crm-panel-heading">
          <div>
            <h2>Recent Customer Activities</h2>
            <p>Latest recorded CRM interactions</p>
          </div>
          <ArrowUpRight size={20} />
        </div>

        {recentActivities.length === 0 ? (
          <div className="crm-empty">No CRM activities have been recorded yet.</div>
        ) : (
          <div className="crm-table-wrapper">
            <table className="crm-table">
              <thead>
                <tr>
                  <th>Activity</th>
                  <th>Type</th>
                  <th>Related record</th>
                  <th>Created by</th>
                  <th>Date</th>
                </tr>
              </thead>
              <tbody>
                {recentActivities.map((activity) => (
                  <tr key={activity.id}>
                    <td>{activity.subject}</td>
                    <td>
                      <span className="crm-type-label">
                        {activity.activity_type}
                      </span>
                    </td>
                    <td>
                      {activity.account_name ||
                        activity.lead_name ||
                        activity.opportunity_title ||
                        "CRM record"}
                    </td>
                    <td>{activity.created_by_name || "—"}</td>
                    <td>{dateTime(activity.activity_date)}</td>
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
