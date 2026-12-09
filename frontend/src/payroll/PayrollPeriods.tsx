
import { useEffect, useState, type FormEvent } from "react";
import { Plus, CalendarDays, RefreshCw } from "lucide-react";
import api from "../lib/api";

interface Company {
  id: string;
  name: string;
}

interface PayrollPeriod {
  id: string;
  company: string;
  company_name: string;
  name: string;
  start_date: string;
  end_date: string;
  payment_date: string;
  status: string;
}

const initialForm = {
  company: "",
  name: "",
  start_date: "",
  end_date: "",
  payment_date: "",
};

export default function PayrollPeriods() {
  const [companies, setCompanies] = useState<Company[]>([]);
  const [periods, setPeriods] = useState<PayrollPeriod[]>([]);
  const [form, setForm] = useState(initialForm);
  const [showForm, setShowForm] = useState(false);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  async function loadData() {
    setLoading(true);
    setError("");

    try {
      const [companyResponse, periodResponse] = await Promise.all([
        api.get("/organizations/companies/"),
        api.get("/payroll/periods/"),
      ]);

      const companyData = companyResponse.data;
      const periodData = periodResponse.data;

      setCompanies(
        Array.isArray(companyData)
          ? companyData
          : companyData.results || []
      );

      setPeriods(
        Array.isArray(periodData)
          ? periodData
          : periodData.results || []
      );
    } catch {
      setError("Unable to load companies or payroll periods.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadData();
  }, []);

  function updateField(
    event: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>
  ) {
    setForm((previous) => ({
      ...previous,
      [event.target.name]: event.target.value,
    }));
  }

  async function createPeriod(event: FormEvent) {
    event.preventDefault();
    setSaving(true);
    setError("");
    setSuccess("");

    try {
      await api.post("/payroll/periods/", form);

      setForm(initialForm);
      setShowForm(false);
      setSuccess("Payroll period created successfully.");
      await loadData();
    } catch (err: any) {
      const data = err.response?.data;
      setError(
        typeof data === "string"
          ? data
          : data?.detail ||
            Object.entries(data || {})
              .map(([key, value]) => `${key}: ${value}`)
              .join(" | ") ||
            "Unable to create payroll period."
      );
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="space-y-6 p-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">Payroll Periods</h1>
          <p className="text-gray-500">
            Create and manage company payroll periods.
          </p>
        </div>

        <div className="flex gap-2">
          <button
            onClick={loadData}
            className="flex items-center gap-2 rounded-lg border px-4 py-2"
          >
            <RefreshCw size={16} /> Refresh
          </button>

          <button
            onClick={() => setShowForm(!showForm)}
            className="flex items-center gap-2 rounded-lg bg-blue-600 px-4 py-2 text-white"
          >
            <Plus size={17} /> New period
          </button>
        </div>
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

      {showForm && (
        <form
          onSubmit={createPeriod}
          className="space-y-4 rounded-xl border bg-white p-5"
        >
          <h2 className="font-semibold">Create payroll period</h2>

          <div>
            <label className="mb-1 block text-sm font-medium">
              Company
            </label>
            <select
              name="company"
              value={form.company}
              onChange={updateField}
              required
              className="w-full rounded-lg border p-3"
            >
              <option value="">Select company</option>
              {companies.map((company) => (
                <option key={company.id} value={company.id}>
                  {company.name}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="mb-1 block text-sm font-medium">
              Period name
            </label>
            <input
              name="name"
              value={form.name}
              onChange={updateField}
              placeholder="December 2026 Payroll"
              required
              className="w-full rounded-lg border p-3"
            />
          </div>

          <div className="grid gap-4 md:grid-cols-3">
            <div>
              <label className="mb-1 block text-sm font-medium">
                Start date
              </label>
              <input
                type="date"
                name="start_date"
                value={form.start_date}
                onChange={updateField}
                required
                className="w-full rounded-lg border p-3"
              />
            </div>

            <div>
              <label className="mb-1 block text-sm font-medium">
                End date
              </label>
              <input
                type="date"
                name="end_date"
                value={form.end_date}
                onChange={updateField}
                required
                className="w-full rounded-lg border p-3"
              />
            </div>

            <div>
              <label className="mb-1 block text-sm font-medium">
                Payment date
              </label>
              <input
                type="date"
                name="payment_date"
                value={form.payment_date}
                onChange={updateField}
                required
                className="w-full rounded-lg border p-3"
              />
            </div>
          </div>

          <div className="flex gap-3">
            <button
              disabled={saving}
              className="rounded-lg bg-blue-600 px-5 py-2 text-white disabled:opacity-50"
            >
              {saving ? "Saving..." : "Create period"}
            </button>

            <button
              type="button"
              onClick={() => setShowForm(false)}
              className="rounded-lg border px-5 py-2"
            >
              Cancel
            </button>
          </div>
        </form>
      )}

      <section className="overflow-hidden rounded-xl border bg-white">
        <div className="border-b p-5">
          <h2 className="font-semibold">Existing periods</h2>
        </div>

        {loading ? (
          <p className="p-5 text-gray-500">Loading periods...</p>
        ) : periods.length === 0 ? (
          <div className="p-8 text-center text-gray-500">
            <CalendarDays className="mx-auto mb-3" size={32} />
            No payroll periods created yet.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-gray-50">
                <tr>
                  <th className="p-4">Period</th>
                  <th className="p-4">Company</th>
                  <th className="p-4">Start</th>
                  <th className="p-4">End</th>
                  <th className="p-4">Payment date</th>
                  <th className="p-4">Status</th>
                </tr>
              </thead>

              <tbody>
                {periods.map((period) => (
                  <tr key={period.id} className="border-t">
                    <td className="p-4 font-medium">{period.name}</td>
                    <td className="p-4">{period.company_name}</td>
                    <td className="p-4">{period.start_date}</td>
                    <td className="p-4">{period.end_date}</td>
                    <td className="p-4">{period.payment_date}</td>
                    <td className="p-4">
                      <span className="rounded-full bg-gray-100 px-3 py-1">
                        {period.status}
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
