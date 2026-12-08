
import { useEffect, useState } from "react";
import {
  Play,
  Plus,
  RefreshCw,
  Send,
  Eye,
} from "lucide-react";
import { Link } from "react-router-dom";
import api from "../lib/api";

interface PayrollPeriod {
  id: string;
  name: string;
  company_name: string;
  status: string;
}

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
}

export default function PayrollRuns() {
  const [periods, setPeriods] = useState<PayrollPeriod[]>([]);
  const [runs, setRuns] = useState<PayrollRun[]>([]);
  const [selectedPeriod, setSelectedPeriod] = useState("");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [processing, setProcessing] = useState("");
  const [submitting, setSubmitting] = useState("");
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  async function loadData() {
    setLoading(true);
    setError("");

    try {
      const [periodResponse, runResponse] = await Promise.all([
        api.get("/payroll/periods/"),
        api.get("/payroll/runs/"),
      ]);

      const periodData = periodResponse.data;
      const runData = runResponse.data;

      setPeriods(
        (Array.isArray(periodData)
          ? periodData
          : periodData.results || []
        ).filter((period: PayrollPeriod) => period.status === "OPEN")
      );

      setRuns(
        Array.isArray(runData)
          ? runData
          : runData.results || []
      );
    } catch {
      setError("Unable to load payroll data.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadData();
  }, []);

  const formatMoney = (amount: string) =>
    new Intl.NumberFormat("en-KE", {
      style: "currency",
      currency: "KES",
    }).format(Number(amount || 0));

  async function createRun() {
    if (!selectedPeriod) {
      setError("Select a payroll period first.");
      return;
    }

    setSaving(true);
    setError("");
    setSuccess("");

    try {
      await api.post("/payroll/runs/", {
        period: selectedPeriod,
      });

      setSelectedPeriod("");
      setSuccess("Payroll run created.");
      await loadData();
    } catch (err: any) {
      setError(
        err.response?.data?.detail ||
        "Unable to create payroll run."
      );
    } finally {
      setSaving(false);
    }
  }

  async function processRun(id: string) {
    if (
      !window.confirm(
        "Generate payslips for all eligible employees in this payroll period?"
      )
    ) return;

    setProcessing(id);
    setError("");
    setSuccess("");

    try {
      await api.post(`/payroll/runs/${id}/process/`);
      setSuccess("Payroll processed successfully.");
      await loadData();
    } catch (err: any) {
      setError(
        err.response?.data?.detail ||
        "Payroll processing failed."
      );
    } finally {
      setProcessing("");
    }
  }

  async function submitRun(id: string) {
    if (
      !window.confirm(
        "Submit this payroll run for management approval?"
      )
    ) return;

    setSubmitting(id);
    setError("");
    setSuccess("");

    try {
      await api.post(`/payroll/runs/${id}/submit/`);
      setSuccess("Payroll submitted for approval.");
      await loadData();
    } catch (err: any) {
      setError(
        err.response?.data?.detail ||
        "Unable to submit payroll."
      );
    } finally {
      setSubmitting("");
    }
  }

  if (loading) {
    return <div className="p-6">Loading payroll runs...</div>;
  }

  return (
    <div className="space-y-6 p-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">Payroll Runs</h1>
          <p className="text-gray-500">
            Generate, review and submit employee payroll.
          </p>
        </div>

        <button
          onClick={loadData}
          className="flex items-center gap-2 rounded-lg border px-4 py-2"
        >
          <RefreshCw size={16} /> Refresh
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

      <section className="rounded-xl border bg-white p-5">
        <h2 className="mb-4 font-semibold">Create payroll run</h2>

        <div className="flex flex-wrap gap-3">
          <select
            value={selectedPeriod}
            onChange={(event) => setSelectedPeriod(event.target.value)}
            className="min-w-64 flex-1 rounded-lg border p-3"
          >
            <option value="">Select open payroll period</option>
            {periods.map((period) => (
              <option key={period.id} value={period.id}>
                {period.name} — {period.company_name}
              </option>
            ))}
          </select>

          <button
            onClick={createRun}
            disabled={saving || !selectedPeriod}
            className="flex items-center gap-2 rounded-lg bg-blue-600 px-5 py-3 text-white disabled:opacity-50"
          >
            <Plus size={17} />
            {saving ? "Creating..." : "Create run"}
          </button>
        </div>

        {periods.length === 0 && (
          <p className="mt-3 text-sm text-gray-500">
            No open payroll periods are available.
          </p>
        )}
      </section>

      <section className="overflow-hidden rounded-xl border bg-white">
        <div className="border-b p-5">
          <h2 className="font-semibold">Payroll runs history</h2>
        </div>

        {runs.length === 0 ? (
          <p className="p-6 text-gray-500">
            No payroll runs created yet.
          </p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-gray-50">
                <tr>
                  <th className="p-4">Period</th>
                  <th className="p-4">Company</th>
                  <th className="p-4">Employees</th>
                  <th className="p-4">Gross pay</th>
                  <th className="p-4">Deductions</th>
                  <th className="p-4">Net pay</th>
                  <th className="p-4">Status</th>
                  <th className="p-4">Actions</th>
                </tr>
              </thead>

              <tbody>
                {runs.map((run) => (
                  <tr key={run.id} className="border-t">
                    <td className="p-4">
                      {run.period_name}
                      <div className="text-xs text-gray-500">
                        Run #{run.run_number}
                      </div>
                    </td>
                    <td className="p-4">{run.company_name}</td>
                    <td className="p-4">{run.employee_count}</td>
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
                      <span className="rounded-full bg-gray-100 px-3 py-1">
                        {run.status}
                      </span>
                    </td>
                    <td className="p-4">
                      <div className="flex flex-wrap gap-2">
                        {run.status === "DRAFT" && (
                          <button
                            onClick={() => processRun(run.id)}
                            disabled={processing === run.id}
                            className="flex items-center gap-1 rounded bg-blue-600 px-3 py-2 text-white disabled:opacity-50"
                          >
                            <Play size={14} />
                            {processing === run.id
                              ? "Processing..."
                              : "Process"}
                          </button>
                        )}

                        {run.status === "CALCULATED" && (
                          <button
                            onClick={() => submitRun(run.id)}
                            disabled={submitting === run.id}
                            className="flex items-center gap-1 rounded bg-green-600 px-3 py-2 text-white disabled:opacity-50"
                          >
                            <Send size={14} />
                            {submitting === run.id
                              ? "Submitting..."
                              : "Submit"}
                          </button>
                        )}

                        <Link
                          to={`/payroll/runs/${run.id}`}
                          className="flex items-center gap-1 rounded border px-3 py-2"
                        >
                          <Eye size={14} /> View
                        </Link>
                      </div>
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
