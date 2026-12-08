
import { useEffect, useState } from "react";
import api from "../lib/api";

interface Summary {
  total_net_pay: string;
  total_paid: string;
  total_outstanding: string;
  employee_count: number;
  fully_paid: number;
  outstanding_count: number;
  failed_payments: number;
}

interface ReconciliationRow {
  payslip_id: string;
  payslip_number: string;
  employee_number: string;
  employee_name: string;
  period: string;
  net_pay: string;
  payment_amount: string;
  paid_amount: string;
  outstanding: string;
  payment_status: string;
  payment_reference: string;
}

interface Period {
  id: string;
  name: string;
}

export default function PayrollReconciliation() {
  const [summary, setSummary] = useState<Summary | null>(null);
  const [rows, setRows] = useState<ReconciliationRow[]>([]);
  const [periods, setPeriods] = useState<Period[]>([]);
  const [selectedPeriod, setSelectedPeriod] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadPeriods = async () => {
    try {
      const response = await api.get("/payroll/periods/");
      setPeriods(response.data.results ?? response.data);
    } catch {
      setError("Could not load payroll periods.");
    }
  };

  const loadReport = async () => {
    setLoading(true);
    setError("");

    try {
      const params = selectedPeriod
        ? { period: selectedPeriod }
        : {};

      const response = await api.get(
        "/payroll/reconciliation/",
        { params }
      );

      setSummary(response.data.summary);
      setRows(response.data.results);
    } catch (err: any) {
      setError(
        err.response?.data?.detail ||
        "Could not load payroll reconciliation."
      );
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadPeriods();
  }, []);

  useEffect(() => {
    loadReport();
  }, [selectedPeriod]);

  const money = (value: string) =>
    `KES ${Number(value).toLocaleString("en-KE", {
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    })}`;

  const exportCSV = () => {
    const headers = [
      "Employee Number",
      "Employee Name",
      "Payslip",
      "Period",
      "Net Pay",
      "Paid",
      "Outstanding",
      "Payment Status",
      "Reference",
    ];

    const csvRows = rows.map((row) => [
      row.employee_number,
      row.employee_name,
      row.payslip_number,
      row.period,
      row.net_pay,
      row.paid_amount,
      row.outstanding,
      row.payment_status,
      row.payment_reference,
    ]);

    const csv = [headers, ...csvRows]
      .map((line) =>
        line.map((value) =>
          `"${String(value ?? "").replace(/"/g, '""')}"`
        ).join(",")
      )
      .join("\n");

    const blob = new Blob([csv], {
      type: "text/csv;charset=utf-8;",
    });

    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = "payroll-reconciliation.csv";
    link.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold">Payroll Reconciliation</h1>
          <p className="text-sm text-gray-500">
            Compare approved salaries against recorded payments.
          </p>
        </div>

        <div className="flex gap-2">
          <button
            onClick={loadReport}
            className="rounded-lg border px-4 py-2"
          >
            Refresh
          </button>
          <button
            onClick={exportCSV}
            disabled={!rows.length}
            className="rounded-lg bg-blue-600 px-4 py-2 text-white disabled:opacity-50"
          >
            Export CSV
          </button>
        </div>
      </div>

      <div className="max-w-sm">
        <label className="mb-1 block text-sm font-medium">
          Payroll period
        </label>
        <select
          value={selectedPeriod}
          onChange={(e) => setSelectedPeriod(e.target.value)}
          className="w-full rounded-lg border p-2"
        >
          <option value="">All approved periods</option>
          {periods.map((period) => (
            <option key={period.id} value={period.id}>
              {period.name}
            </option>
          ))}
        </select>
      </div>

      {error && (
        <div className="rounded-lg bg-red-50 p-3 text-red-700">
          {error}
        </div>
      )}

      {loading ? (
        <p>Loading reconciliation...</p>
      ) : summary ? (
        <>
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <Metric
              label="Approved net payroll"
              value={money(summary.total_net_pay)}
            />
            <Metric
              label="Recorded as paid"
              value={money(summary.total_paid)}
            />
            <Metric
              label="Outstanding"
              value={money(summary.total_outstanding)}
            />
            <Metric
              label="Employees"
              value={String(summary.employee_count)}
            />
          </div>

          <div className="grid gap-4 sm:grid-cols-3">
            <Metric
              label="Fully paid"
              value={String(summary.fully_paid)}
            />
            <Metric
              label="Outstanding employees"
              value={String(summary.outstanding_count)}
            />
            <Metric
              label="Failed payments"
              value={String(summary.failed_payments)}
            />
          </div>

          <div className="overflow-x-auto rounded-xl border bg-white">
            <table className="w-full text-left text-sm">
              <thead className="bg-gray-50">
                <tr>
                  <th className="p-3">Employee</th>
                  <th className="p-3">Payslip</th>
                  <th className="p-3">Net pay</th>
                  <th className="p-3">Paid</th>
                  <th className="p-3">Outstanding</th>
                  <th className="p-3">Payment status</th>
                  <th className="p-3">Reference</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((row) => (
                  <tr key={row.payslip_id} className="border-t">
                    <td className="p-3">
                      <div className="font-medium">
                        {row.employee_name}
                      </div>
                      <div className="text-xs text-gray-500">
                        {row.employee_number}
                      </div>
                    </td>
                    <td className="p-3">{row.payslip_number}</td>
                    <td className="p-3">{money(row.net_pay)}</td>
                    <td className="p-3">{money(row.paid_amount)}</td>
                    <td className="p-3 font-medium">
                      {money(row.outstanding)}
                    </td>
                    <td className="p-3">
                      {row.payment_status.replace("_", " ")}
                    </td>
                    <td className="p-3">
                      {row.payment_reference || "—"}
                    </td>
                  </tr>
                ))}

                {!rows.length && (
                  <tr>
                    <td colSpan={7} className="p-6 text-center text-gray-500">
                      No approved payroll records found.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </>
      ) : null}
    </div>
  );
}

function Metric({
  label,
  value,
}: {
  label: string;
  value: string;
}) {
  return (
    <div className="rounded-xl border bg-white p-4">
      <p className="text-sm text-gray-500">{label}</p>
      <p className="mt-2 text-xl font-bold">{value}</p>
    </div>
  );
}
