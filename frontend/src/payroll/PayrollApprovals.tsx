
import { useEffect, useState } from "react";
import {
  CheckCircle,
  RefreshCw,
  ShieldCheck,
  Users,
  Banknote,
} from "lucide-react";
import api from "../lib/api";

interface PayrollRun {
  id: string;
  period: string;
  period_name: string;
  company_name: string;
  run_number: number;
  status: string;
  employee_count: number;
  total_gross_pay: string;
  total_deductions: string;
  total_net_pay: string;
  submitted_at?: string;
}

export default function PayrollApprovals() {
  const [runs, setRuns] = useState<PayrollRun[]>([]);
  const [loading, setLoading] = useState(true);
  const [approving, setApproving] = useState("");
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  async function loadRuns() {
    setLoading(true);
    setError("");

    try {
      const response = await api.get("/payroll/runs/");
      const data = response.data;

      const allRuns = Array.isArray(data)
        ? data
        : data.results || [];

      setRuns(
        allRuns.filter(
          (run: PayrollRun) => run.status === "SUBMITTED"
        )
      );
    } catch (err: any) {
      setError(
        err.response?.data?.detail ||
        "Unable to load payroll approval requests."
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadRuns();
  }, []);

  const formatMoney = (amount: string) =>
    new Intl.NumberFormat("en-KE", {
      style: "currency",
      currency: "KES",
      minimumFractionDigits: 2,
    }).format(Number(amount || 0));

  async function approvePayroll(run: PayrollRun) {
    const confirmed = window.confirm(
      `Approve ${run.period_name}, Run #${run.run_number} for ${run.company_name}?`
    );

    if (!confirmed) return;

    setApproving(run.id);
    setError("");
    setSuccess("");

    try {
      await api.post(`/payroll/runs/${run.id}/approve/`);

      setSuccess(
        `Payroll run #${run.run_number} has been approved.`
      );

      await loadRuns();
    } catch (err: any) {
      setError(
        err.response?.data?.detail ||
        "Payroll approval failed."
      );
    } finally {
      setApproving("");
    }
  }

  const totalPending = runs.reduce(
    (sum, run) => sum + Number(run.total_net_pay || 0),
    0
  );

  if (loading) {
    return <div className="p-6">Loading approval centre...</div>;
  }

  return (
    <div className="space-y-6 p-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">
            Payroll Approval Centre
          </h1>
          <p className="text-gray-500">
            Review and authorize submitted payroll runs.
          </p>
        </div>

        <button
          onClick={loadRuns}
          className="flex items-center gap-2 rounded-lg border px-4 py-2"
        >
          <RefreshCw size={16} />
          Refresh
        </button>
      </div>

      {error && (
        <div className="rounded-lg bg-red-100 p-3 text-red-700">
          {error}
        </div>
      )}

      {success && (
        <div className="rounded-lg bg-green-100 p-3 text-green-700">
          {success}
        </div>
      )}

      <div className="grid gap-4 md:grid-cols-3">
        <SummaryCard
          title="Pending approvals"
          value={String(runs.length)}
          icon={<ShieldCheck />}
        />

        <SummaryCard
          title="Employees affected"
          value={String(
            runs.reduce(
              (sum, run) => sum + run.employee_count,
              0
            )
          )}
          icon={<Users />}
        />

        <SummaryCard
          title="Pending net payroll"
          value={formatMoney(String(totalPending))}
          icon={<Banknote />}
        />
      </div>

      <section className="overflow-hidden rounded-xl border bg-white">
        <div className="border-b p-5">
          <h2 className="font-semibold">
            Submitted payroll requiring approval
          </h2>
        </div>

        {runs.length === 0 ? (
          <div className="p-10 text-center">
            <CheckCircle
              size={36}
              className="mx-auto mb-3 text-green-600"
            />
            <h3 className="font-semibold">
              No pending approvals
            </h3>
            <p className="mt-1 text-sm text-gray-500">
              There are currently no submitted payroll runs awaiting approval.
            </p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-gray-50">
                <tr>
                  <th className="p-4">Payroll period</th>
                  <th className="p-4">Company</th>
                  <th className="p-4">Employees</th>
                  <th className="p-4">Gross pay</th>
                  <th className="p-4">Deductions</th>
                  <th className="p-4">Net pay</th>
                  <th className="p-4">Action</th>
                </tr>
              </thead>

              <tbody>
                {runs.map((run) => (
                  <tr key={run.id} className="border-t">
                    <td className="p-4">
                      <div className="font-medium">
                        {run.period_name}
                      </div>
                      <div className="text-xs text-gray-500">
                        Run #{run.run_number}
                      </div>
                    </td>

                    <td className="p-4">
                      {run.company_name}
                    </td>

                    <td className="p-4">
                      {run.employee_count}
                    </td>

                    <td className="p-4">
                      {formatMoney(run.total_gross_pay)}
                    </td>

                    <td className="p-4">
                      {formatMoney(run.total_deductions)}
                    </td>

                    <td className="p-4 font-semibold">
                      {formatMoney(run.total_net_pay)}
                    </td>

                    <td className="p-4">
                      <button
                        onClick={() => approvePayroll(run)}
                        disabled={approving === run.id}
                        className="flex items-center gap-2 whitespace-nowrap rounded-lg bg-green-600 px-3 py-2 text-white disabled:opacity-50"
                      >
                        <CheckCircle size={15} />
                        {approving === run.id
                          ? "Approving..."
                          : "Approve"}
                      </button>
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
