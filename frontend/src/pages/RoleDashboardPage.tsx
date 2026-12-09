import { useCallback, useEffect, useMemo, useState } from "react";
import axios from "axios";
import {
  Activity,
  ArrowRight,
  Banknote,
  BarChart3,
  BookOpen,
  BriefcaseBusiness,
  Building2,
  CalendarDays,
  FileText,
  FolderKanban,
  Headset,
  Laptop,
  LogOut,
  RefreshCw,
  ShieldCheck,
  Users,
  UserCheck,
  Wallet,
  type LucideIcon,
} from "lucide-react";
import { Link } from "react-router-dom";

import { useAuth } from "../auth/AuthContext";
import {
  getPrimaryDashboardRole,
  type DashboardRoleCode,
} from "../auth/dashboardRole";
import api from "../lib/api";
import "./RoleDashboardPage.css";

type MetricKey =
  | "employees"
  | "pending_leaves"
  | "departments"
  | "payroll_runs"
  | "payroll_periods"
  | "attendance_today"
  | "finance_income"
  | "finance_expenses"
  | "finance_profit";

interface WorkspaceLink {
  title: string;
  description: string;
  icon: LucideIcon;
  path?: string;
}

interface RoleDashboardConfig {
  title: string;
  group: string;
  description: string;
  focus: string[];
  metrics: MetricKey[];
  workspaces: WorkspaceLink[];
}

interface MetricDefinition {
  label: string;
  icon: LucideIcon;
  key: MetricKey;
}

interface MetricState {
  value: string;
  error?: string;
}

type MetricValues = Partial<Record<MetricKey, MetricState>>;

const EMPTY_METRIC_KEYS: MetricKey[] = [];

const METRICS: Record<MetricKey, Omit<MetricDefinition, "key">> = {
  employees: { label: "Employees", icon: Users },
  pending_leaves: { label: "Pending leave requests", icon: CalendarDays },
  departments: { label: "Departments", icon: Building2 },
  payroll_runs: { label: "Payroll runs", icon: Banknote },
  payroll_periods: { label: "Payroll periods", icon: FileText },
  attendance_today: { label: "Today's attendance", icon: Activity },
  finance_income: { label: "Year-to-date income", icon: Wallet },
  finance_expenses: { label: "Year-to-date expenses", icon: Banknote },
  finance_profit: { label: "Year-to-date net result", icon: BarChart3 },
};

const HR_WORKSPACES: WorkspaceLink[] = [
  {
    title: "Employee management",
    description: "Review employee records and HR operations.",
    icon: Users,
    path: "/hr",
  },
];

const RECRUITMENT_WORKSPACES: WorkspaceLink[] = [
  {
    title: "Vacancy Management",
    description: "Draft, review and publish company job vacancies.",
    icon: BriefcaseBusiness,
    path: "/recruitment/jobs",
  },
  {
    title: "Applications",
    description: "Review applications and manage candidate progress.",
    icon: FileText,
    path: "/recruitment/applications",
  },
  {
    title: "Interview Management",
    description: "Schedule interviews and review panel feedback.",
    icon: CalendarDays,
    path: "/recruitment/interviews",
  },
  {
    title: "Job Offers",
    description: "Prepare and send employment offers.",
    icon: FileText,
    path: "/recruitment/offers",
  },
  {
    title: "Recruitment Onboarding",
    description: "Connect hired candidates to employee records and track onboarding.",
    icon: UserCheck,
    path: "/recruitment/onboarding",
  },
];

const PAYROLL_WORKSPACES: WorkspaceLink[] = [
  {
    title: "Payroll",
    description: "Review payroll periods, runs and payments.",
    icon: Banknote,
    path: "/payroll",
  },
  {
    title: "Payroll periods",
    description: "Maintain the payroll calendar.",
    icon: CalendarDays,
    path: "/payroll/periods",
  },
  {
    title: "Payslips",
    description: "View your personal payslips.",
    icon: FileText,
    path: "/payroll/my-payslips",
  },
];

const FINANCE_WORKSPACES: WorkspaceLink[] = [
  {
    title: "Finance dashboard",
    description: "Open the company accounting workspace.",
    icon: Wallet,
    path: "/finance",
  },
  {
    title: "Financial reports",
    description: "Review financial statements and ledger reports.",
    icon: BarChart3,
    path: "/finance/reports",
  },
  {
    title: "Chart of accounts",
    description: "Browse the company ledger accounts.",
    icon: BookOpen,
    path: "/finance/accounts",
  },
];

const ROLE_DASHBOARDS: Record<DashboardRoleCode, RoleDashboardConfig> = {
  SUPER_ADMIN: {
    title: "Executive Dashboard",
    group: "System Administration",
    description:
      "A company-wide overview of operational and financial activity.",
    focus: ["Organization health", "People operations", "Financial oversight"],
    metrics: [
      "employees",
      "pending_leaves",
      "payroll_runs",
      "finance_profit",
    ],
    workspaces: [
      ...HR_WORKSPACES,
      ...RECRUITMENT_WORKSPACES,
      ...PAYROLL_WORKSPACES.slice(0, 2),
      ...FINANCE_WORKSPACES,
    ],
  },
  CEO: {
    title: "Executive Dashboard",
    group: "Executive Leadership",
    description:
      "Monitor workforce and financial performance across your organization.",
    focus: ["Company performance", "Workforce overview", "Financial results"],
    metrics: ["employees", "finance_profit"],
    workspaces: [
      ...FINANCE_WORKSPACES.slice(0, 2),
      ...HR_WORKSPACES,
    ],
  },
  COO: {
    title: "Operations Dashboard",
    group: "Business Operations",
    description:
      "Keep a clear view of organizational structure and people operations.",
    focus: ["Departments", "Employee operations", "Operational follow-up"],
    metrics: ["departments", "employees"],
    workspaces: HR_WORKSPACES,
  },
  FINANCE_MANAGER: {
    title: "Finance Manager Dashboard",
    group: "Finance & Accounting",
    description:
      "Track year-to-date results and open the company finance workspaces.",
    focus: ["Income and expenditure", "Payroll oversight", "Financial reporting"],
    metrics: [
      "finance_income",
      "finance_expenses",
      "finance_profit",
      "payroll_runs",
    ],
    workspaces: [...FINANCE_WORKSPACES, ...PAYROLL_WORKSPACES.slice(0, 2)],
  },
  HR_MANAGER: {
    title: "HR Manager Dashboard",
    group: "Human Resources",
    description:
      "Monitor staffing, leave requests and payroll activity in one place.",
    focus: ["Employee records", "Leave decisions", "Payroll coordination"],
    metrics: ["employees", "pending_leaves", "payroll_periods"],
    workspaces: [
      ...HR_WORKSPACES,
      ...RECRUITMENT_WORKSPACES,
      ...PAYROLL_WORKSPACES.slice(0, 2),
    ],
  },
  PROJECT_MANAGER: {
    title: "Project Manager Dashboard",
    group: "Projects & Delivery",
    description:
      "Your role overview for project delivery and team coordination.",
    focus: ["Project delivery", "Task coordination", "Client communication"],
    metrics: [],
    workspaces: [
      {
        title: "Projects",
        description: "Project and milestone workspace.",
        icon: FolderKanban,
      },
      {
        title: "Tasks",
        description: "Team tasks and delivery tracking.",
        icon: BriefcaseBusiness,
      },
    ],
  },
  SALES_MANAGER: {
    title: "Sales Dashboard",
    group: "Sales & Marketing",
    description:
      "Your role overview for client relationships and sales performance.",
    focus: ["Client relationships", "Sales activity", "Performance reporting"],
    metrics: [],
    workspaces: [
      {
        title: "Clients & CRM",
        description: "Client records and relationship management.",
        icon: Building2,
      },
      {
        title: "Reports",
        description: "Sales performance and management reports.",
        icon: BarChart3,
      },
    ],
  },
  ACCOUNTANT: {
    title: "Accounting Dashboard",
    group: "Finance & Accounting",
    description:
      "Review current financial results and continue accounting work.",
    focus: ["Ledger accuracy", "Financial statements", "Journal activity"],
    metrics: ["finance_income", "finance_expenses", "finance_profit"],
    workspaces: FINANCE_WORKSPACES,
  },
  HR_OFFICER: {
    title: "HR Operations Dashboard",
    group: "Human Resources",
    description:
      "Keep employee records and leave administration moving smoothly.",
    focus: ["Employee records", "Leave administration", "HR follow-up"],
    metrics: ["employees", "pending_leaves"],
    workspaces: [...HR_WORKSPACES, ...RECRUITMENT_WORKSPACES],
  },
  CYBERSECURITY_ANALYST: {
    title: "Security Operations Dashboard",
    group: "Cybersecurity",
    description:
      "Your role overview for security operations and audit visibility.",
    focus: ["Security monitoring", "Incident response", "Audit review"],
    metrics: [],
    workspaces: [
      {
        title: "Security monitoring",
        description: "Security events and incident-response workspace.",
        icon: ShieldCheck,
      },
      {
        title: "IT assets",
        description: "Review managed devices and infrastructure.",
        icon: Laptop,
      },
    ],
  },
  NETWORK_ENGINEER: {
    title: "Network Operations Dashboard",
    group: "IT & Infrastructure",
    description:
      "Your role overview for network services and infrastructure assets.",
    focus: ["Network availability", "Infrastructure inventory", "Service health"],
    metrics: [],
    workspaces: [
      {
        title: "Network assets",
        description: "Network inventory and infrastructure workspace.",
        icon: Laptop,
      },
      {
        title: "Security",
        description: "Security events relevant to network operations.",
        icon: ShieldCheck,
      },
    ],
  },
  DATABASE_ADMIN: {
    title: "Database Operations Dashboard",
    group: "IT & Infrastructure",
    description:
      "Your role overview for database administration and audit review.",
    focus: ["Database health", "Data operations", "Audit review"],
    metrics: [],
    workspaces: [
      {
        title: "Database assets",
        description: "Database inventory and operations workspace.",
        icon: Laptop,
      },
      {
        title: "Audit logs",
        description: "Review system audit activity.",
        icon: FileText,
      },
    ],
  },
  IT_SUPPORT: {
    title: "IT Support Dashboard",
    group: "IT Support",
    description:
      "Your role overview for internal support and asset operations.",
    focus: ["Support requests", "IT assets", "Service follow-up"],
    metrics: [],
    workspaces: [
      {
        title: "Support queue",
        description: "Support tickets and communication.",
        icon: Headset,
      },
      {
        title: "IT assets",
        description: "Managed devices and asset records.",
        icon: Laptop,
      },
    ],
  },
  SOFTWARE_ENGINEER: {
    title: "Engineering Dashboard",
    group: "Software Development",
    description:
      "Your role overview for engineering delivery and team tasks.",
    focus: ["Engineering work", "Task delivery", "Team coordination"],
    metrics: [],
    workspaces: [
      {
        title: "Projects",
        description: "Assigned projects and milestones.",
        icon: FolderKanban,
      },
      {
        title: "Tasks",
        description: "Engineering tasks and delivery tracking.",
        icon: BriefcaseBusiness,
      },
    ],
  },
  SUPPORT_AGENT: {
    title: "Client Support Dashboard",
    group: "Client Services",
    description:
      "Your role overview for customer requests and service follow-up.",
    focus: ["Support requests", "Client communication", "Resolution follow-up"],
    metrics: [],
    workspaces: [
      {
        title: "Support queue",
        description: "Customer support tickets and communication.",
        icon: Headset,
      },
      {
        title: "Employee portal",
        description: "Open your personal attendance workspace.",
        icon: Users,
        path: "/employee",
      },
    ],
  },
  CLIENT_ADMIN: {
    title: "Client Administrator Dashboard",
    group: "Client Workspace",
    description:
      "Your overview for client-side project coordination and support.",
    focus: ["Project visibility", "Team coordination", "Support requests"],
    metrics: [],
    workspaces: [
      {
        title: "Projects",
        description: "Review assigned project work.",
        icon: FolderKanban,
      },
      {
        title: "Support",
        description: "Contact and follow up with client support.",
        icon: Headset,
      },
    ],
  },
  CLIENT_USER: {
    title: "Client Workspace",
    group: "Client Workspace",
    description:
      "Your overview for assigned work and client support.",
    focus: ["Assigned work", "Project updates", "Support requests"],
    metrics: [],
    workspaces: [
      {
        title: "Projects",
        description: "Review your assigned project work.",
        icon: FolderKanban,
      },
      {
        title: "Support",
        description: "Contact client support.",
        icon: Headset,
      },
    ],
  },
  EMPLOYEE: {
    title: "Employee Dashboard",
    group: "Employee Self-Service",
    description:
      "Review your attendance and open personal employee resources.",
    focus: ["Daily attendance", "Working hours", "Personal records"],
    metrics: ["attendance_today"],
    workspaces: [
      {
        title: "Attendance",
        description: "View attendance and clock-in activity.",
        icon: CalendarDays,
        path: "/employee",
      },
      ...PAYROLL_WORKSPACES.slice(2),
    ],
  },
};

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null;
}

function collectionFrom(data: unknown): unknown[] {
  if (Array.isArray(data)) return data;

  if (isRecord(data)) {
    if (Array.isArray(data.results)) return data.results;
    if (Array.isArray(data.data)) return data.data;
  }

  throw new Error("The server returned an unexpected list response.");
}

function collectionCount(data: unknown): number {
  if (isRecord(data) && typeof data.count === "number") return data.count;
  return collectionFrom(data).length;
}

function metricEndpoint(key: MetricKey) {
  switch (key) {
    case "employees":
      return "/hr/employees/";
    case "pending_leaves":
      return "/hr/leave-requests/";
    case "departments":
      return "/organizations/departments/";
    case "payroll_runs":
      return "/payroll/runs/";
    case "payroll_periods":
      return "/payroll/periods/";
    case "attendance_today":
      return "/hr/my-attendance/";
    case "finance_income":
    case "finance_expenses":
    case "finance_profit":
      return "/finance/reports/profit-and-loss/";
  }
}

function metricParams(key: MetricKey, companyId: string | null) {
  if (key === "employees" || key === "pending_leaves" || key === "departments") {
    return {
      ...(companyId ? { company: companyId } : {}),
      ...(key === "pending_leaves" ? { status: "PENDING" } : {}),
    };
  }

  if (key === "finance_income" || key === "finance_expenses" || key === "finance_profit") {
    const today = new Date().toISOString().slice(0, 10);
    return companyId
      ? {
          company_id: companyId,
          start_date: `${today.slice(0, 4)}-01-01`,
          end_date: today,
        }
      : null;
  }

  return {};
}

function currency(value: unknown): string {
  const amount = Number(value);
  if (!Number.isFinite(amount)) {
    throw new Error("The report did not include a valid financial amount.");
  }

  return new Intl.NumberFormat("en-KE", {
    style: "currency",
    currency: "KES",
    maximumFractionDigits: 2,
  }).format(amount);
}

function errorMessage(error: unknown): string {
  if (axios.isAxiosError(error)) {
    const detail = error.response?.data?.detail;
    if (typeof detail === "string") return detail;
    if (typeof error.message === "string" && error.message) {
      return error.message;
    }
  }

  if (error instanceof Error) return error.message;
  return "The dashboard metric could not be loaded.";
}

async function loadRoleMetrics(
  keys: MetricKey[],
  companyId: string | null
): Promise<MetricValues> {
  const requests = new Map<string, Promise<unknown>>();

  return Object.fromEntries(
    await Promise.all(
      keys.map(async (key) => {
        const params = metricParams(key, companyId);
        if (params === null) {
          return [
            key,
            {
              value: "Unavailable",
              error: "Select a company in Finance to view financial reports.",
            },
          ] as const;
        }

        const path = metricEndpoint(key);
        const requestKey = `${path}?${JSON.stringify(params)}`;
        let request = requests.get(requestKey);

        if (!request) {
          request = api
            .get<unknown>(path, { params })
            .then((response) => response.data);
          requests.set(requestKey, request);
        }

        try {
          const data = await request;
          if (key === "attendance_today") {
            const today = new Intl.DateTimeFormat("en-CA", {
              timeZone: "Africa/Nairobi",
            }).format(new Date());
            const record = collectionFrom(data).find(
              (item) =>
                isRecord(item) && item.attendance_date === today
            );
            const value =
              isRecord(record) && typeof record.status === "string"
                ? record.status
                : "No record";
            return [key, { value }] as const;
          }

          if (
            key === "finance_income" ||
            key === "finance_expenses" ||
            key === "finance_profit"
          ) {
            if (!isRecord(data)) {
              throw new Error("The server returned an unexpected report.");
            }

            const field =
              key === "finance_income"
                ? "total_income"
                : key === "finance_expenses"
                  ? "total_expenses"
                  : "net_profit";
            return [key, { value: currency(data[field]) }] as const;
          }

          return [key, { value: String(collectionCount(data)) }] as const;
        } catch (error) {
          return [key, { value: "Unavailable", error: errorMessage(error) }] as const;
        }
      })
    )
  );
}

export default function RoleDashboardPage() {
  const { user, logout } = useAuth();
  const roleCode = getPrimaryDashboardRole(user);
  const config = roleCode ? ROLE_DASHBOARDS[roleCode] : null;
  const metricKeys = config?.metrics ?? EMPTY_METRIC_KEYS;
  const assignment = user?.role_assignments?.find(
    (item) => item.role_code === roleCode
  );
  const companyId = assignment?.company ?? null;
  const metricDefinitions = useMemo<MetricDefinition[]>(
    () =>
      metricKeys.map((key) => ({
        key,
        ...METRICS[key],
      })),
    [metricKeys]
  );
  const [metrics, setMetrics] = useState<MetricValues>({});
  const [loading, setLoading] = useState(metricDefinitions.length > 0);

  const refreshDashboard = useCallback(async () => {
    if (metricKeys.length === 0) return;

    setLoading(true);
    setMetrics(await loadRoleMetrics(metricKeys, companyId));
    setLoading(false);
  }, [companyId, metricKeys]);

  useEffect(() => {
    if (metricKeys.length === 0) return;

    let active = true;
    async function load() {
      const values = await loadRoleMetrics(metricKeys, companyId);
      if (active) {
        setMetrics(values);
        setLoading(false);
      }
    }

    void load();
    return () => {
      active = false;
    };
  }, [companyId, metricKeys]);

  return (
    <div className="role-dashboard">
      <header className="role-dashboard-topbar">
        <Link to="/dashboard" className="role-dashboard-brand">
          <span className="role-dashboard-brand-mark">
            <Building2 size={21} />
          </span>
          <span>
            <strong>WBMS</strong>
            <small>Business workspace</small>
          </span>
        </Link>

        <div className="role-dashboard-user">
          <div className="role-dashboard-avatar">
            {(user?.first_name?.[0] || user?.email?.[0] || "U").toUpperCase()}
          </div>
          <div className="role-dashboard-user-copy">
            <strong>{user?.full_name || user?.email || "User"}</strong>
            <small>{assignment?.role_name || config?.group || "Team member"}</small>
          </div>
          <button
            className="role-dashboard-logout"
            type="button"
            onClick={logout}
          >
            <LogOut size={17} />
            <span>Sign out</span>
          </button>
        </div>
      </header>

      <main className="role-dashboard-content">
        <section className="role-dashboard-hero">
          <div>
            <p className="role-dashboard-eyebrow">
              {config?.group || "WBMS WORKSPACE"}
            </p>
            <h1>{config?.title || "Workspace Dashboard"}</h1>
            <p className="role-dashboard-description">
              {config?.description ||
                "Your account does not currently have an active dashboard role. Contact an administrator to review your access."}
            </p>
            {assignment?.company_name && (
              <span className="role-dashboard-company">
                <Building2 size={15} />
                {assignment.company_name}
              </span>
            )}
          </div>

          {metricDefinitions.length > 0 && (
            <button
              type="button"
              className="role-dashboard-refresh"
              onClick={refreshDashboard}
              disabled={loading}
            >
              <RefreshCw
                size={16}
                className={loading ? "role-dashboard-spinning" : ""}
              />
              Refresh
            </button>
          )}
        </section>

        {metricDefinitions.length > 0 ? (
          <section className="role-dashboard-metrics" aria-label="Live metrics">
            {metricDefinitions.map(({ key, label, icon: Icon }) => {
              const metric = metrics[key];
              return (
                <article className="role-dashboard-metric" key={key}>
                  <div className="role-dashboard-metric-icon">
                    <Icon size={20} />
                  </div>
                  <span>{label}</span>
                  <strong>
                    {loading && !metric ? "Loading..." : metric?.value || "—"}
                  </strong>
                  {metric?.error && (
                    <small className="role-dashboard-metric-error">
                      {metric.error}
                    </small>
                  )}
                  {!metric?.error && (
                    <small>Live data from your permitted workspace</small>
                  )}
                </article>
              );
            })}
          </section>
        ) : (
          <section className="role-dashboard-no-metrics">
            <div className="role-dashboard-metric-icon">
              <Activity size={20} />
            </div>
            <div>
              <strong>Role overview</strong>
              <p>
                Live metrics for this role are not connected yet. The work areas
                below reflect current WBMS module availability.
              </p>
            </div>
          </section>
        )}

        <div className="role-dashboard-lower">
          <section className="role-dashboard-panel">
            <div className="role-dashboard-section-heading">
              <div>
                <span>YOUR ROLE</span>
                <h2>Focus areas</h2>
              </div>
              <BriefcaseBusiness size={20} />
            </div>
            <div className="role-dashboard-focus-list">
              {(config?.focus ?? ["Confirm your role assignment"]).map(
                (focus, index) => (
                  <div className="role-dashboard-focus-item" key={focus}>
                    <span>{String(index + 1).padStart(2, "0")}</span>
                    <strong>{focus}</strong>
                  </div>
                )
              )}
            </div>
          </section>

          <section className="role-dashboard-panel role-dashboard-workspaces">
            <div className="role-dashboard-section-heading">
              <div>
                <span>QUICK ACCESS</span>
                <h2>Workspaces</h2>
              </div>
              <ArrowRight size={20} />
            </div>
            <div className="role-dashboard-workspace-grid">
              {(config?.workspaces ?? []).map((workspace) => {
                const Icon = workspace.icon;
                const contents = (
                  <>
                    <span className="role-dashboard-workspace-icon">
                      <Icon size={19} />
                    </span>
                    <span className="role-dashboard-workspace-copy">
                      <strong>{workspace.title}</strong>
                      <small>{workspace.description}</small>
                    </span>
                    {workspace.path ? (
                      <ArrowRight size={16} className="role-dashboard-link-icon" />
                    ) : (
                      <span className="role-dashboard-workspace-status">
                        Not connected
                      </span>
                    )}
                  </>
                );

                return workspace.path ? (
                  <Link
                    className="role-dashboard-workspace"
                    key={workspace.title}
                    to={workspace.path}
                  >
                    {contents}
                  </Link>
                ) : (
                  <div
                    className="role-dashboard-workspace role-dashboard-workspace-disabled"
                    key={workspace.title}
                    aria-label={`${workspace.title} is not connected`}
                  >
                    {contents}
                  </div>
                );
              })}
            </div>
          </section>
        </div>
      </main>
    </div>
  );
}
