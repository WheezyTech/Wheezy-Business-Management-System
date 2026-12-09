import {
  Users,
  LayoutDashboard,
  Wallet,
  BriefcaseBusiness,
  Laptop,
  ShieldCheck,
  BarChart3,
  Settings,
  FolderKanban,
  Headset,
  Building2,
  CalendarDays,
  FileText,
  UserCheck,
  LogOut,
  Banknote,
} from "lucide-react";

import { useAuth } from "../auth/AuthContext";

const modules = [
  {
    title: "Human Resources",
    description: "Employees, attendance, leave and payroll records.",
    icon: Users,
    path: "/hr",
  },
  {
    title: "Payroll",
    description: "Manage payroll periods, runs, payslips and payments.",
    icon: Banknote,
    path: "/payroll",
  },
  {
    title: "Finance",
    description: "Budgets, expenses, invoices and financial records.",
    icon: Wallet,
    path: "/finance",
  },
  {
    title: "Projects",
    description: "Manage company projects, milestones and delivery.",
    icon: FolderKanban,
    path: "/projects",
  },
  {
    title: "CRM & Clients",
    description: "Manage clients, leads and business relationships.",
    icon: Building2,
    path: "/crm",
  },
  {
    title: "Vacancy Management",
    description: "Draft, review and publish company job vacancies.",
    icon: BriefcaseBusiness,
    path: "/recruitment/jobs",
  },
  {
    title: "IT & Assets",
    description: "Computers, software, equipment and IT support.",
    icon: Laptop,
    path: "/assets",
  },
  {
    title: "Security",
    description: "Access control, audit logs and security monitoring.",
    icon: ShieldCheck,
    path: "/security",
  },
  {
    title: "Reports & Analytics",
    description: "Company performance and management reports.",
    icon: BarChart3,
    path: "/reports",
  },
  {
    title: "Client Support",
    description: "Support tickets and client communication.",
    icon: Headset,
    path: "/support",
  },
  {
    title: "Company Settings",
    description: "Company information and system configuration.",
    icon: Settings,
    path: "/settings",
  },
];

export default function AdminDashboard() {
  const { user, logout } = useAuth();

  return (
    <div className="admin-layout">
      <aside className="admin-sidebar">
        <div className="admin-brand">
          <Building2 size={28} />
          <div>
            <strong>WHEEZY SYSTEMS</strong>
            <small>WBMS Administration</small>
          </div>
        </div>

        <nav className="admin-nav">
          <a className="active" href="/admin-dashboard">
            <BarChart3 size={18} /> Dashboard
          </a>
          <a href="/hr"><Users size={18} /> Human Resources</a>
          <a href="/payroll"><Banknote size={18} /> Payroll</a>
          <a href="/payroll/payments"><Banknote size={18} /> Payroll Payments</a>
          <a href="/payroll/reconciliation">
            <Banknote size={18} /> Payroll Reconciliation
          </a>
          <a href="/projects"><FolderKanban size={18} /> Projects</a>
          <a href="/crm">
            <LayoutDashboard size={18} /> CRM Dashboard
          </a>
          <a href="/crm/manage">
            <Users size={18} /> CRM Management
          </a>
          <a href="/finance"><Wallet size={18} /> Finance &amp; Accounting</a>
          <a href="/recruitment/jobs">
            <BriefcaseBusiness size={18} /> Vacancy Management
          </a>
          <a href="/recruitment/applications">
            <FileText size={18} /> Applications
          </a>
          <a href="/recruitment/interviews">
            <CalendarDays size={18} /> Interview Management
          </a>
          <a href="/recruitment/offers">
            <FileText size={18} /> Job Offers
          </a>
          <a href="/recruitment/onboarding">
            <UserCheck size={18} /> Recruitment Onboarding
          </a>
          <a href="/assets"><Laptop size={18} /> IT & Assets</a>
          <a href="/reports"><BarChart3 size={18} /> Reports</a>
          <a href="/settings"><Settings size={18} /> Settings</a>
        </nav>

        <button className="admin-logout" onClick={logout}>
          <LogOut size={18} /> Sign out
        </button>
      </aside>

      <main className="admin-main">
        <header className="admin-topbar">
          <div>
            <h2>Management Dashboard</h2>
            <p>Company operations overview</p>
          </div>

          <div className="admin-profile">
            <div className="admin-avatar">
              {user?.first_name?.charAt(0) || "A"}
            </div>
            <div>
              <strong>{user?.full_name || user?.email}</strong>
              <small>Administrator</small>
            </div>
          </div>
        </header>

        <section className="admin-welcome">
          <div>
            <h1>Welcome back, {user?.first_name || "Administrator"}!</h1>
            <p>
              Manage your company departments, employees, clients and projects
              from one central platform.
            </p>
          </div>
          <CalendarDays size={42} />
        </section>

        <section className="admin-stats">
          <div className="admin-stat-card">
            <Users />
            <span>Employee Management</span>
            <strong>HR</strong>
          </div>

          <div className="admin-stat-card">
            <BriefcaseBusiness />
            <span>Business Operations</span>
            <strong>Projects</strong>
          </div>

          <div className="admin-stat-card">
            <Wallet />
            <span>Financial Management</span>
            <strong>Finance</strong>
          </div>

          <div className="admin-stat-card">
            <ShieldCheck />
            <span>System Protection</span>
            <strong>Security</strong>
          </div>
        </section>

        <section className="admin-modules-section">
          <div className="admin-section-heading">
            <h2>Company Modules</h2>
            <p>Choose a department or business function</p>
          </div>

          <div className="admin-module-grid">
            {modules.map((module) => {
              const Icon = module.icon;

              return (
                <a
                  href={module.path}
                  className="admin-module-card"
                  key={module.title}
                >
                  <div className="admin-module-icon">
                    <Icon size={25} />
                  </div>

                  <h3>{module.title}</h3>
                  <p>{module.description}</p>
                  <span>Open module →</span>
                </a>
              );
            })}
          </div>
        </section>
      </main>
    </div>
  );
}