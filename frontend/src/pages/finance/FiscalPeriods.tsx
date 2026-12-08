
import { useCallback, useEffect, useState } from "react";
import { Plus, RefreshCw, X, CalendarDays } from "lucide-react";

import {
  getFiscalYears,
  createFiscalYear,
  updateFiscalYear,
  getAccountingPeriods,
  createAccountingPeriod,
  updateAccountingPeriod,
} from "../../services/finance/financeApi";

import type {
  FiscalYear,
  AccountingPeriod,
} from "../../services/finance/financeApi";

interface Props {
  companyId: string;
}

type Status = "OPEN" | "CLOSED";

const initialYear = {
  name: "",
  start_date: "",
  end_date: "",
  status: "OPEN" as Status,
};

const initialPeriod = {
  fiscal_year: "",
  name: "",
  start_date: "",
  end_date: "",
  status: "OPEN" as Status,
};

function errorMessage(error: any): string {
  const data = error?.response?.data;

  if (typeof data?.detail === "string") return data.detail;

  if (data && typeof data === "object") {
    return Object.entries(data)
      .map(([key, value]) => {
        const message = Array.isArray(value)
          ? value.join(", ")
          : String(value);
        return `${key}: ${message}`;
      })
      .join(" | ");
  }

  return error?.message || "An unexpected error occurred.";
}

export default function FiscalPeriods({ companyId }: Props) {
  const [years, setYears] = useState<FiscalYear[]>([]);
  const [periods, setPeriods] = useState<AccountingPeriod[]>([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  const [yearModal, setYearModal] = useState(false);
  const [periodModal, setPeriodModal] = useState(false);

  const [editingYear, setEditingYear] = useState<string | null>(null);
  const [editingPeriod, setEditingPeriod] = useState<string | null>(null);

  const [yearForm, setYearForm] = useState(initialYear);
  const [periodForm, setPeriodForm] = useState(initialPeriod);

  const [selectedYear, setSelectedYear] = useState("ALL");

  const loadData = useCallback(async () => {
    if (!companyId) {
      setError("Select a company before managing accounting periods.");
      setLoading(false);
      return;
    }

    try {
      setLoading(true);
      setError("");

      const [yearResponse, periodResponse] = await Promise.all([
        getFiscalYears({ company: companyId }),
        getAccountingPeriods({ company: companyId }),
      ]);

      setYears(yearResponse);
      setPeriods(periodResponse);
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [companyId]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const openYearCreate = () => {
    setEditingYear(null);
    setYearForm(initialYear);
    setYearModal(true);
    setError("");
  };

  const openPeriodCreate = () => {
    setEditingPeriod(null);
    setPeriodForm({
      ...initialPeriod,
      fiscal_year:
        selectedYear !== "ALL" ? selectedYear : years[0]?.id || "",
    });
    setPeriodModal(true);
    setError("");
  };

  const saveYear = async (event: React.FormEvent) => {
    event.preventDefault();

    try {
      setSaving(true);
      setError("");

      if (editingYear) {
        await updateFiscalYear(editingYear, yearForm);
      } else {
        await createFiscalYear({
          ...yearForm,
          company: companyId,
        });
      }

      setYearModal(false);
      setEditingYear(null);
      await loadData();
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  const savePeriod = async (event: React.FormEvent) => {
    event.preventDefault();

    try {
      setSaving(true);
      setError("");

      if (editingPeriod) {
        await updateAccountingPeriod(editingPeriod, periodForm);
      } else {
        await createAccountingPeriod({
          ...periodForm,
          company: companyId,
        });
      }

      setPeriodModal(false);
      setEditingPeriod(null);
      await loadData();
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  const toggleYearStatus = async (year: FiscalYear) => {
    if (
      !window.confirm(
        `Change fiscal year "${year.name}" to ${
          year.status === "OPEN" ? "CLOSED" : "OPEN"
        }?`
      )
    ) return;

    try {
      setError("");
      await updateFiscalYear(year.id, {
        status: year.status === "OPEN" ? "CLOSED" : "OPEN",
      });
      await loadData();
    } catch (err) {
      setError(errorMessage(err));
    }
  };

  const togglePeriodStatus = async (period: AccountingPeriod) => {
    if (
      !window.confirm(
        `Change accounting period "${period.name}" to ${
          period.status === "OPEN" ? "CLOSED" : "OPEN"
        }?`
      )
    ) return;

    try {
      setError("");
      await updateAccountingPeriod(period.id, {
        status: period.status === "OPEN" ? "CLOSED" : "OPEN",
      });
      await loadData();
    } catch (err) {
      setError(errorMessage(err));
    }
  };

  const visiblePeriods = periods.filter((period) => {
    return selectedYear === "ALL" ||
      period.fiscal_year === selectedYear;
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">
            Fiscal Years & Accounting Periods
          </h1>
          <p className="mt-1 text-sm text-gray-500">
            Configure financial years and posting periods.
          </p>
        </div>

        <button
          onClick={loadData}
          className="inline-flex items-center gap-2 rounded-lg border px-4 py-2 text-sm hover:bg-gray-50"
        >
          <RefreshCw size={16} />
          Refresh
        </button>
      </div>

      {error && (
        <div className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
          {error}
        </div>
      )}

      {/* FISCAL YEARS */}
      <section className="overflow-hidden rounded-xl border bg-white">
        <div className="flex flex-col justify-between gap-3 border-b p-5 sm:flex-row sm:items-center">
          <div>
            <h2 className="font-semibold text-gray-900">Fiscal Years</h2>
            <p className="text-sm text-gray-500">
              Define your company's financial years.
            </p>
          </div>

          <button
            onClick={openYearCreate}
            className="inline-flex items-center gap-2 rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white"
          >
            <Plus size={16} />
            Add Fiscal Year
          </button>
        </div>

        {loading ? (
          <p className="p-8 text-center text-sm text-gray-500">
            Loading...
          </p>
        ) : years.length === 0 ? (
          <p className="p-8 text-center text-sm text-gray-500">
            No fiscal years created yet.
          </p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-gray-50 text-xs uppercase text-gray-500">
                <tr>
                  <th className="px-5 py-3">Financial year</th>
                  <th className="px-5 py-3">Start date</th>
                  <th className="px-5 py-3">End date</th>
                  <th className="px-5 py-3">Status</th>
                  <th className="px-5 py-3">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y">
                {years.map((year) => (
                  <tr key={year.id}>
                    <td className="px-5 py-4 font-medium">{year.name}</td>
                    <td className="px-5 py-4">{year.start_date}</td>
                    <td className="px-5 py-4">{year.end_date}</td>
                    <td className="px-5 py-4">
                      <span className={`rounded-full px-2.5 py-1 text-xs ${
                        year.status === "OPEN"
                          ? "bg-green-100 text-green-700"
                          : "bg-gray-100 text-gray-600"
                      }`}>
                        {year.status}
                      </span>
                    </td>
                    <td className="px-5 py-4">
                      <div className="flex gap-2">
                        <button
                          onClick={() => {
                            setEditingYear(year.id);
                            setYearForm({
                              name: year.name,
                              start_date: year.start_date,
                              end_date: year.end_date,
                              status: year.status,
                            });
                            setYearModal(true);
                          }}
                          className="rounded border px-3 py-1.5 text-xs"
                        >
                          Edit
                        </button>
                        <button
                          onClick={() => toggleYearStatus(year)}
                          className="rounded border px-3 py-1.5 text-xs"
                        >
                          {year.status === "OPEN" ? "Close" : "Reopen"}
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {/* ACCOUNTING PERIODS */}
      <section className="overflow-hidden rounded-xl border bg-white">
        <div className="flex flex-col justify-between gap-3 border-b p-5 sm:flex-row sm:items-center">
          <div>
            <h2 className="font-semibold text-gray-900">
              Accounting Periods
            </h2>
            <p className="text-sm text-gray-500">
              Manage monthly, quarterly, or custom posting periods.
            </p>
          </div>

          <button
            onClick={openPeriodCreate}
            disabled={years.length === 0}
            className="inline-flex items-center gap-2 rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white disabled:opacity-50"
          >
            <Plus size={16} />
            Add Period
          </button>
        </div>

        <div className="flex flex-col gap-3 border-b p-4 sm:flex-row sm:items-center">
          <CalendarDays size={18} className="text-gray-500" />
          <label className="text-sm font-medium">Fiscal year:</label>
          <select
            value={selectedYear}
            onChange={(event) => setSelectedYear(event.target.value)}
            className="rounded-lg border px-3 py-2 text-sm"
          >
            <option value="ALL">All fiscal years</option>
            {years.map((year) => (
              <option key={year.id} value={year.id}>
                {year.name}
              </option>
            ))}
          </select>
        </div>

        {loading ? (
          <p className="p-8 text-center text-sm text-gray-500">
            Loading...
          </p>
        ) : visiblePeriods.length === 0 ? (
          <p className="p-8 text-center text-sm text-gray-500">
            No accounting periods found.
          </p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-gray-50 text-xs uppercase text-gray-500">
                <tr>
                  <th className="px-5 py-3">Period</th>
                  <th className="px-5 py-3">Fiscal year</th>
                  <th className="px-5 py-3">Start date</th>
                  <th className="px-5 py-3">End date</th>
                  <th className="px-5 py-3">Status</th>
                  <th className="px-5 py-3">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y">
                {visiblePeriods.map((period) => (
                  <tr key={period.id}>
                    <td className="px-5 py-4 font-medium">{period.name}</td>
                    <td className="px-5 py-4">
                      {period.fiscal_year_name || years.find(
                        (year) => year.id === period.fiscal_year
                      )?.name || "—"}
                    </td>
                    <td className="px-5 py-4">{period.start_date}</td>
                    <td className="px-5 py-4">{period.end_date}</td>
                    <td className="px-5 py-4">
                      <span className={`rounded-full px-2.5 py-1 text-xs ${
                        period.status === "OPEN"
                          ? "bg-green-100 text-green-700"
                          : "bg-gray-100 text-gray-600"
                      }`}>
                        {period.status}
                      </span>
                    </td>
                    <td className="px-5 py-4">
                      <div className="flex gap-2">
                        <button
                          onClick={() => {
                            setEditingPeriod(period.id);
                            setPeriodForm({
                              fiscal_year: period.fiscal_year,
                              name: period.name,
                              start_date: period.start_date,
                              end_date: period.end_date,
                              status: period.status,
                            });
                            setPeriodModal(true);
                          }}
                          className="rounded border px-3 py-1.5 text-xs"
                        >
                          Edit
                        </button>
                        <button
                          onClick={() => togglePeriodStatus(period)}
                          className="rounded border px-3 py-1.5 text-xs"
                        >
                          {period.status === "OPEN" ? "Close" : "Reopen"}
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {/* FISCAL YEAR FORM */}
      {yearModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center overflow-y-auto bg-black/40 p-4">
          <form
            onSubmit={saveYear}
            className="my-8 w-full max-w-lg space-y-4 rounded-xl bg-white p-6 shadow-xl"
          >
            <div className="flex justify-between">
              <h2 className="text-lg font-bold">
                {editingYear ? "Edit Fiscal Year" : "Create Fiscal Year"}
              </h2>
              <button type="button" onClick={() => setYearModal(false)}>
                <X size={20} />
              </button>
            </div>

            <label className="block text-sm">
              Name *
              <input
                required
                value={yearForm.name}
                onChange={(e) => setYearForm({
                  ...yearForm,
                  name: e.target.value,
                })}
                className="mt-1 w-full rounded-lg border p-2"
                placeholder="FY 2027"
              />
            </label>

            <div className="grid grid-cols-2 gap-3">
              <label className="block text-sm">
                Start date *
                <input
                  type="date"
                  required
                  value={yearForm.start_date}
                  onChange={(e) => setYearForm({
                    ...yearForm,
                    start_date: e.target.value,
                  })}
                  className="mt-1 w-full rounded-lg border p-2"
                />
              </label>

              <label className="block text-sm">
                End date *
                <input
                  type="date"
                  required
                  min={yearForm.start_date || undefined}
                  value={yearForm.end_date}
                  onChange={(e) => setYearForm({
                    ...yearForm,
                    end_date: e.target.value,
                  })}
                  className="mt-1 w-full rounded-lg border p-2"
                />
              </label>
            </div>

            <label className="block text-sm">
              Status
              <select
                value={yearForm.status}
                onChange={(e) => setYearForm({
                  ...yearForm,
                  status: e.target.value as Status,
                })}
                className="mt-1 w-full rounded-lg border p-2"
              >
                <option value="OPEN">Open</option>
                <option value="CLOSED">Closed</option>
              </select>
            </label>

            <div className="flex justify-end gap-2 border-t pt-4">
              <button
                type="button"
                onClick={() => setYearModal(false)}
                className="rounded-lg border px-4 py-2 text-sm"
              >
                Cancel
              </button>
              <button
                disabled={saving}
                className="rounded-lg bg-blue-600 px-4 py-2 text-sm text-white disabled:opacity-50"
              >
                {saving ? "Saving..." : "Save Fiscal Year"}
              </button>
            </div>
          </form>
        </div>
      )}

      {/* ACCOUNTING PERIOD FORM */}
      {periodModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center overflow-y-auto bg-black/40 p-4">
          <form
            onSubmit={savePeriod}
            className="my-8 w-full max-w-lg space-y-4 rounded-xl bg-white p-6 shadow-xl"
          >
            <div className="flex justify-between">
              <h2 className="text-lg font-bold">
                {editingPeriod ? "Edit Accounting Period" : "Create Accounting Period"}
              </h2>
              <button type="button" onClick={() => setPeriodModal(false)}>
                <X size={20} />
              </button>
            </div>

            <label className="block text-sm">
              Fiscal year *
              <select
                required
                value={periodForm.fiscal_year}
                onChange={(e) => setPeriodForm({
                  ...periodForm,
                  fiscal_year: e.target.value,
                })}
                className="mt-1 w-full rounded-lg border p-2"
              >
                <option value="">Select fiscal year</option>
                {years.map((year) => (
                  <option key={year.id} value={year.id}>
                    {year.name}
                  </option>
                ))}
              </select>
            </label>

            <label className="block text-sm">
              Period name *
              <input
                required
                value={periodForm.name}
                onChange={(e) => setPeriodForm({
                  ...periodForm,
                  name: e.target.value,
                })}
                className="mt-1 w-full rounded-lg border p-2"
                placeholder="January 2027"
              />
            </label>

            <div className="grid grid-cols-2 gap-3">
              <label className="block text-sm">
                Start date *
                <input
                  type="date"
                  required
                  value={periodForm.start_date}
                  onChange={(e) => setPeriodForm({
                    ...periodForm,
                    start_date: e.target.value,
                  })}
                  className="mt-1 w-full rounded-lg border p-2"
                />
              </label>

              <label className="block text-sm">
                End date *
                <input
                  type="date"
                  required
                  min={periodForm.start_date || undefined}
                  value={periodForm.end_date}
                  onChange={(e) => setPeriodForm({
                    ...periodForm,
                    end_date: e.target.value,
                  })}
                  className="mt-1 w-full rounded-lg border p-2"
                />
              </label>
            </div>

            <label className="block text-sm">
              Status
              <select
                value={periodForm.status}
                onChange={(e) => setPeriodForm({
                  ...periodForm,
                  status: e.target.value as Status,
                })}
                className="mt-1 w-full rounded-lg border p-2"
              >
                <option value="OPEN">Open</option>
                <option value="CLOSED">Closed</option>
              </select>
            </label>

            <div className="flex justify-end gap-2 border-t pt-4">
              <button
                type="button"
                onClick={() => setPeriodModal(false)}
                className="rounded-lg border px-4 py-2 text-sm"
              >
                Cancel
              </button>
              <button
                disabled={saving}
                className="rounded-lg bg-blue-600 px-4 py-2 text-sm text-white disabled:opacity-50"
              >
                {saving ? "Saving..." : "Save Period"}
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
