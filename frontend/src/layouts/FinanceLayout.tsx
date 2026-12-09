
import { NavLink, Outlet, useOutletContext } from "react-router-dom";
import {
  LayoutDashboard,
  BookOpen,
  CalendarDays,
  Receipt,
  FileSpreadsheet,
  Landmark,
  Building2,
} from "lucide-react";

const links = [
  { to: "/finance", label: "Dashboard", icon: LayoutDashboard, end: true },
  { to: "/finance/accounts", label: "Chart of Accounts", icon: BookOpen },
  { to: "/finance/fiscal-years", label: "Fiscal Years", icon: CalendarDays },
  { to: "/finance/periods", label: "Accounting Periods", icon: CalendarDays },
  { to: "/finance/journals", label: "Journal Entries", icon: Receipt },
  {
    to: "/finance/reports",
    label: "Financial Reports",
    icon: FileSpreadsheet,
  },
  {
    to: "/finance/bank-reconciliation",
    label: "Bank Reconciliation",
    icon: Landmark,
  },
  { to: "/banking", label: "Banking Dashboard", icon: Landmark },
  { to: "/banking/accounts", label: "Bank Accounts", icon: Building2 },
  {
    to: "/banking/statements",
    label: "Bank Statements",
    icon: FileSpreadsheet,
  },
];

export default function FinanceLayout() {
  const activeCompanyId = useOutletContext<string>();

  return (
    <div className="min-h-screen bg-slate-50">
      <div className="border-b bg-white px-6 py-4">
        <h1 className="text-xl font-bold text-slate-900">
          Finance & Accounting
        </h1>
        <p className="text-sm text-slate-500">
          Manage accounts, journals and financial reports
        </p>
      </div>

      <div className="flex flex-col md:flex-row">
        <aside className="w-full border-b bg-white p-4 md:min-h-screen md:w-64 md:border-b-0 md:border-r">
          <nav className="flex gap-2 overflow-x-auto md:flex-col">
            {links.map(({ to, label, icon: Icon, end }) => (
              <NavLink
                key={to}
                to={to}
                end={end}
                className={({ isActive }) =>
                  `flex shrink-0 items-center gap-3 rounded-lg px-4 py-3 text-sm font-medium transition ${
                    isActive
                      ? "bg-blue-50 text-blue-700"
                      : "text-slate-600 hover:bg-slate-100"
                  }`
                }
              >
                <Icon size={18} />
                {label}
              </NavLink>
            ))}
          </nav>
        </aside>

        <main className="min-w-0 flex-1 p-4 md:p-6">
          <Outlet context={activeCompanyId} />
        </main>
      </div>
    </div>
  );
}
