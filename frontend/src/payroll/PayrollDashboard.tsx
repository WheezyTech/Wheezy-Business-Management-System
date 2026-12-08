
import { useEffect, useState } from "react";
import {
  Banknote,
  CalendarDays,
  FileText,
  Users,
  ArrowRight,
} from "lucide-react";
import { Link } from "react-router-dom";
import api from "../lib/api";

interface PayrollRun {
  id: string;
  period_name: string;
  company_name: string;
  status: string;
  total_gross_pay: string;
  total_deductions: string;
  total_net_pay: string;
  employee_count: number;
}

interface PayrollPeriod {
  id: string;
  name: string;
  start_date: string;
  end_date: string;
  payment_date: string;
  status: string;
}

export default function PayrollDashboard() {
  const [runs, setRuns] = useState<PayrollRun[]>([]);
  const [periods, setPeriods] = useState<PayrollPeriod[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    async function loadPayroll() {
      try {
        const [runsResponse, periodsResponse] = await Promise.all([
          api.get("/payroll/runs/"),
          api.get("/payroll/periods/"),
        ]);

        setRuns(
          Array.isArray(runsResponse.data)
            ? runsResponse.data
            : runsResponse.data.results || []
        );

        setPeriods(
          Array.isArray(periodsResponse.data)
            ? periodsResponse.data
            : periodsResponse.data.results || []
        );
      } catch {
        setError("Unable to load payroll information.");
      } finally {
        setLoading(false);
      }
    }

    loadPayroll();
  }, []);

  const approvedRuns = runs.filter(
    (run) => run.status === "APPROVED" || run.status === "PAID"
  );

  const totalNetPay = approvedRuns.reduce(
    (sum, run) => sum + Number(run.total_net_pay || 0),
    0
  );

  const pendingApprovals = runs.filter(
    (run) => run.status === "SUBMITTED"
  ).length;

  const formatMoney = (amount: number) =>
    new Intl.NumberFormat("en-KE", {
      style: "currency",
      currency: "KES",
      maximumFractionDigits: 2,
    }).format(amount);

  if (loading) {
    return <div className="p-6">Loading payroll dashboard...</div>;
  }

  return (
    <div className="space-y-6 p-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">Payroll Management</h1>
          <p className="text-gray-500">
            Manage payroll periods, employee salaries and payments.
          </p>
        </div>

        <Link
          to="/payroll/periods"
          className="rounded-lg bg-blue-600 px-4 py-2 text-white"
        >
          Manage periods
        </Link>
      </div>

      {error && (
        <div className="rounded-lg bg-red-100 p-3 text-red-700">
          {error}
        </div>
      )}

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <SummaryCard
          title="Payroll runs"
          value={String(runs.length)}
          icon={<FileText />}
        />

        <SummaryCard
          title="Payroll periods"
          value={String(periods.length)}
          icon={<CalendarDays />}
        />

        <SummaryCard
          title="Pending approvals"
          value={String(pendingApprovals)}
          icon={<Users />}
        />

        <SummaryCard
          title="Approved net payroll"
          value={formatMoney(totalNetPay)}
          icon={<Banknote />}
        />
      </div>

      <section className="rounded-xl border bg-white p-5">
        <div className="mb-4 flex items-center justify-between">
          <h2 className="font-semibold">Recent payroll runs</h2>
          <Link
            to="/payroll/runs"
            className="flex items-center gap-1 text-sm text-blue-600"
          >
            View all <ArrowRight size={16} />
          </Link>
        </div>

        {runs.length === 0 ? (
          <p className="text-gray-500">
            No payroll runs have been created.
          </p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead>
                <tr className="border-b text-gray-500">
                  <th className="p-3">Period</th>
                  <th className="p-3">Company</th>
                  <th className="p-3">Employees</th>
                  <th className="p-3">Net pay</th>
                  <th className="p-3">Status</th>
                </tr>
              </thead>

              <tbody>
                {runs.slice(0, 10).map((run) => (
                  <tr key={run.id} className="border-b">
                    <td className="p-3">{run.period_name}</td>
                    <td className="p-3">{run.company_name}</td>
                    <td className="p-3">{run.employee_count}</td>
                    <td className="p-3">
                      {formatMoney(Number(run.total_net_pay))}
                    </td>
                    <td className="p-3">
                      <span className="rounded-full bg-gray-100 px-3 py-1">
                        {run.status}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}

function SummaryCard({
  title,
  value,
  icon,
}: {
  title: string;
  value: string;
  icon: React.ReactNode;
}) {
  return (
    <div className="rounded-xl border bg-white p-5">
      <div className="mb-3 flex items-center justify-between text-gray-500">
        <span>{title}</span>
        {icon}
      </div>
      <p className="text-xl font-bold">{value}</p>
    </div>
  );
}
