
import { useCallback, useEffect, useState } from "react";
import {
  Plus,
  RefreshCw,
  Search,
  Eye,
  X,
  Trash2,
  Send,
  RotateCcw,
} from "lucide-react";
import axios from "axios";

import {
  getAccounts,
  getAccountingPeriods,
  getJournals,
  createJournal,
  getJournalLines,
  addJournalLine,
  deleteJournalLine,
  postJournal,
  reverseJournal,
} from "../../services/finance/financeApi";

import type {
  FinanceAccount,
  AccountingPeriod,
  JournalEntry,
  JournalLine,
} from "../../services/finance/financeApi";

interface Props {
  companyId: string;
}

interface LineForm {
  account: string;
  description: string;
  debit: string;
  credit: string;
}

const emptyLine: LineForm = {
  account: "",
  description: "",
  debit: "",
  credit: "",
};

function getErrorMessage(error: unknown): string {
  const data = axios.isAxiosError(error) ? error.response?.data : undefined;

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

  return error instanceof Error
    ? error.message
    : "An unexpected error occurred.";
}

function money(value: string | number) {
  return new Intl.NumberFormat("en-KE", {
    style: "currency",
    currency: "KES",
  }).format(Number(value || 0));
}

export default function JournalManagement({ companyId }: Props) {
  const [journals, setJournals] = useState<JournalEntry[]>([]);
  const [accounts, setAccounts] = useState<FinanceAccount[]>([]);
  const [periods, setPeriods] = useState<AccountingPeriod[]>([]);

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("ALL");

  const [showCreate, setShowCreate] = useState(false);
  const [selectedJournal, setSelectedJournal] =
    useState<JournalEntry | null>(null);

  const [journalLines, setJournalLines] = useState<JournalLine[]>([]);
  const [linesLoading, setLinesLoading] = useState(false);

  const [journalForm, setJournalForm] = useState({
    period: "",
    entry_date: new Date().toLocaleDateString("en-CA"),
    reference: "",
    description: "",
  });

  const [lineForm, setLineForm] = useState<LineForm>(emptyLine);

  const fetchData = useCallback(
    () =>
      Promise.all([
        getJournals({ company: companyId }),
        getAccounts({ company: companyId }),
        getAccountingPeriods({ company: companyId }),
      ]),
    [companyId]
  );

  const loadData = useCallback(async () => {
    try {
      const [journalResponse, accountResponse, periodResponse] =
        await fetchData();
      setError("");
      setJournals(journalResponse);
      setAccounts(accountResponse.filter((account) => account.is_active));
      setPeriods(periodResponse);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [fetchData]);

  useEffect(() => {
    let active = true;

    async function loadInitialData() {
      try {
        const [journalResponse, accountResponse, periodResponse] =
          await fetchData();
        if (!active) return;

        setError("");
        setJournals(journalResponse);
        setAccounts(accountResponse.filter((account) => account.is_active));
        setPeriods(periodResponse);
      } catch (err) {
        if (active) {
          setError(getErrorMessage(err));
        }
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    }

    loadInitialData();

    return () => {
      active = false;
    };
  }, [fetchData]);

  const openCreate = () => {
    setJournalForm({
      period: "",
      entry_date: new Date().toLocaleDateString("en-CA"),
      reference: "",
      description: "",
    });
    setError("");
    setShowCreate(true);
  };

  const createNewJournal = async (event: React.FormEvent) => {
    event.preventDefault();

    try {
      setSaving(true);
      setError("");

      const created = await createJournal({
        ...journalForm,
        company: companyId,
      });

      setShowCreate(false);
      await loadData();

      if (created?.id) {
        await openJournal(created);
      }
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  const openJournal = async (journal: JournalEntry) => {
    try {
      setSelectedJournal(journal);
      setJournalLines([]);
      setLinesLoading(true);
      setError("");

      const response = await getJournalLines(journal.id);

      setJournalLines(response);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLinesLoading(false);
    }
  };

  const addLine = async (event: React.FormEvent) => {
    event.preventDefault();

    if (!selectedJournal) return;

    const debit = Number(lineForm.debit || 0);
    const credit = Number(lineForm.credit || 0);

    if ((debit > 0 && credit > 0) || (debit === 0 && credit === 0)) {
      setError("Enter either a debit or a credit amount, not both.");
      return;
    }

    try {
      setSaving(true);
      setError("");

      await addJournalLine(selectedJournal.id, {
        account: lineForm.account,
        description: lineForm.description,
        debit: debit.toFixed(2),
        credit: credit.toFixed(2),
      });

      setLineForm(emptyLine);
      await openJournal(selectedJournal);
      await loadData();
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  const removeLine = async (line: JournalLine) => {
    if (!selectedJournal) return;

    if (!window.confirm("Remove this journal line?")) return;

    try {
      setError("");
      await deleteJournalLine(selectedJournal.id, line.id);
      await openJournal(selectedJournal);
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  const handlePost = async (journal: JournalEntry) => {
    const confirmed = window.confirm(
      `Post journal ${journal.entry_number}? Posted journals cannot be edited.`
    );

    if (!confirmed) return;

    try {
      setSaving(true);
      setError("");

      await postJournal(journal.id);
      setSelectedJournal(null);
      await loadData();
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  const handleReverse = async (journal: JournalEntry) => {
    const periodId = window.prompt(
      "Enter the UUID of the OPEN accounting period for the reversal:"
    );

    if (!periodId) return;

    const reversalDate = window.prompt(
      "Enter reversal date (YYYY-MM-DD):",
      new Date().toLocaleDateString("en-CA")
    );

    if (!reversalDate) return;

    if (!window.confirm(`Reverse journal ${journal.entry_number}?`)) return;

    try {
      setSaving(true);
      setError("");

      await reverseJournal(journal.id, {
        period_id: periodId,
        date: reversalDate,
      });

      setSelectedJournal(null);
      await loadData();
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  const debitTotal = journalLines.reduce(
    (sum, line) => sum + Number(line.debit || 0),
    0
  );

  const creditTotal = journalLines.reduce(
    (sum, line) => sum + Number(line.credit || 0),
    0
  );

  const filteredJournals = journals.filter((journal) => {
    const matchesSearch =
      journal.entry_number.toLowerCase().includes(search.toLowerCase()) ||
      (journal.description || "").toLowerCase().includes(search.toLowerCase()) ||
      (journal.reference || "").toLowerCase().includes(search.toLowerCase());

    const matchesStatus =
      statusFilter === "ALL" || journal.status === statusFilter;

    return matchesSearch && matchesStatus;
  });

  const openPeriods = periods.filter(
    (period) => period.status === "OPEN"
  );

  const availableAccounts = accounts.filter(
    (account) => account.allow_manual_entries
  );

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">
            Journal Management
          </h1>
          <p className="mt-1 text-sm text-gray-500">
            Record and manage double-entry financial transactions.
          </p>
        </div>

        <div className="flex gap-2">
          <button
            onClick={loadData}
            className="inline-flex items-center gap-2 rounded-lg border px-4 py-2 text-sm"
          >
            <RefreshCw size={16} />
            Refresh
          </button>

          <button
            onClick={openCreate}
            disabled={openPeriods.length === 0}
            className="inline-flex items-center gap-2 rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white disabled:opacity-50"
          >
            <Plus size={17} />
            New Journal
          </button>
        </div>
      </div>

      {error && (
        <div className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
          {error}
        </div>
      )}

      <div className="flex flex-col gap-3 sm:flex-row">
        <div className="relative flex-1">
          <Search
            size={17}
            className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400"
          />
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search journal number, reference or description..."
            className="w-full rounded-lg border py-2.5 pl-10 pr-3 text-sm"
          />
        </div>

        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="rounded-lg border px-3 py-2.5 text-sm"
        >
          <option value="ALL">All statuses</option>
          <option value="DRAFT">Draft</option>
          <option value="POSTED">Posted</option>
          <option value="REVERSED">Reversed</option>
        </select>
      </div>

      <div className="overflow-hidden rounded-xl border bg-white">
        {loading ? (
          <p className="p-10 text-center text-sm text-gray-500">
            Loading journals...
          </p>
        ) : filteredJournals.length === 0 ? (
          <p className="p-10 text-center text-sm text-gray-500">
            No journal entries found.
          </p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-gray-50 text-xs uppercase text-gray-500">
                <tr>
                  <th className="px-5 py-3">Journal number</th>
                  <th className="px-5 py-3">Date</th>
                  <th className="px-5 py-3">Reference</th>
                  <th className="px-5 py-3">Description</th>
                  <th className="px-5 py-3">Status</th>
                  <th className="px-5 py-3 text-right">Actions</th>
                </tr>
              </thead>

              <tbody className="divide-y">
                {filteredJournals.map((journal) => (
                  <tr key={journal.id} className="hover:bg-gray-50">
                    <td className="px-5 py-4 font-mono font-medium">
                      {journal.entry_number}
                    </td>
                    <td className="px-5 py-4">{journal.entry_date}</td>
                    <td className="px-5 py-4">{journal.reference || "—"}</td>
                    <td className="max-w-xs truncate px-5 py-4">
                      {journal.description}
                    </td>
                    <td className="px-5 py-4">
                      <span className={`rounded-full px-2.5 py-1 text-xs ${
                        journal.status === "POSTED"
                          ? "bg-green-100 text-green-700"
                          : journal.status === "REVERSED"
                          ? "bg-red-100 text-red-700"
                          : "bg-yellow-100 text-yellow-700"
                      }`}>
                        {journal.status}
                      </span>
                    </td>
                    <td className="px-5 py-4 text-right">
                      <div className="flex justify-end gap-2">
                        <button
                          onClick={() => openJournal(journal)}
                          className="rounded border p-2 hover:bg-gray-100"
                          title="View journal"
                        >
                          <Eye size={15} />
                        </button>

                        {journal.status === "POSTED" && (
                          <button
                            onClick={() => handleReverse(journal)}
                            className="rounded border p-2 text-red-600 hover:bg-red-50"
                            title="Reverse journal"
                          >
                            <RotateCcw size={15} />
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* CREATE JOURNAL */}
      {showCreate && (
        <div className="fixed inset-0 z-50 flex items-center justify-center overflow-y-auto bg-black/40 p-4">
          <form
            onSubmit={createNewJournal}
            className="my-8 w-full max-w-xl space-y-4 rounded-xl bg-white p-6 shadow-xl"
          >
            <div className="flex justify-between">
              <h2 className="text-lg font-bold">Create Journal Entry</h2>
              <button type="button" onClick={() => setShowCreate(false)}>
                <X size={20} />
              </button>
            </div>

            <label className="block text-sm">
              Accounting period *
              <select
                required
                value={journalForm.period}
                onChange={(e) => setJournalForm({
                  ...journalForm,
                  period: e.target.value,
                })}
                className="mt-1 w-full rounded-lg border p-2"
              >
                <option value="">Select open period</option>
                {openPeriods.map((period) => (
                  <option key={period.id} value={period.id}>
                    {period.name} ({period.start_date} – {period.end_date})
                  </option>
                ))}
              </select>
            </label>

            <div className="grid grid-cols-2 gap-3">
              <label className="block text-sm">
                Journal date *
                <input
                  type="date"
                  required
                  value={journalForm.entry_date}
                  onChange={(e) => setJournalForm({
                    ...journalForm,
                    entry_date: e.target.value,
                  })}
                  className="mt-1 w-full rounded-lg border p-2"
                />
              </label>

              <label className="block text-sm">
                Reference
                <input
                  value={journalForm.reference}
                  onChange={(e) => setJournalForm({
                    ...journalForm,
                    reference: e.target.value,
                  })}
                  className="mt-1 w-full rounded-lg border p-2"
                  placeholder="Invoice / receipt number"
                />
              </label>
            </div>

            <label className="block text-sm">
              Description *
              <textarea
                required
                rows={3}
                value={journalForm.description}
                onChange={(e) => setJournalForm({
                  ...journalForm,
                  description: e.target.value,
                })}
                className="mt-1 w-full rounded-lg border p-2"
                placeholder="Explain the transaction..."
              />
            </label>

            <div className="flex justify-end gap-2 border-t pt-4">
              <button
                type="button"
                onClick={() => setShowCreate(false)}
                className="rounded-lg border px-4 py-2 text-sm"
              >
                Cancel
              </button>
              <button
                disabled={saving}
                className="rounded-lg bg-blue-600 px-4 py-2 text-sm text-white disabled:opacity-50"
              >
                {saving ? "Creating..." : "Create Journal"}
              </button>
            </div>
          </form>
        </div>
      )}

      {/* JOURNAL DETAILS */}
      {selectedJournal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center overflow-y-auto bg-black/40 p-4">
          <div className="my-8 w-full max-w-5xl rounded-xl bg-white shadow-xl">
            <div className="flex items-center justify-between border-b p-5">
              <div>
                <h2 className="text-lg font-bold">
                  {selectedJournal.entry_number}
                </h2>
                <p className="text-sm text-gray-500">
                  {selectedJournal.entry_date} · {selectedJournal.description}
                </p>
              </div>

              <button onClick={() => setSelectedJournal(null)}>
                <X size={20} />
              </button>
            </div>

            <div className="space-y-5 p-5">
              {linesLoading ? (
                <p className="py-8 text-center text-sm text-gray-500">
                  Loading journal lines...
                </p>
              ) : (
                <>
                  <div className="overflow-x-auto rounded-lg border">
                    <table className="w-full text-left text-sm">
                      <thead className="bg-gray-50 text-xs uppercase text-gray-500">
                        <tr>
                          <th className="px-4 py-3">Account</th>
                          <th className="px-4 py-3">Description</th>
                          <th className="px-4 py-3 text-right">Debit</th>
                          <th className="px-4 py-3 text-right">Credit</th>
                          {selectedJournal.status === "DRAFT" && (
                            <th className="px-4 py-3">Action</th>
                          )}
                        </tr>
                      </thead>

                      <tbody className="divide-y">
                        {journalLines.map((line) => (
                          <tr key={line.id}>
                            <td className="px-4 py-3">
                              {line.account_name || line.account}
                            </td>
                            <td className="px-4 py-3">
                              {line.description || "—"}
                            </td>
                            <td className="px-4 py-3 text-right">
                              {money(line.debit)}
                            </td>
                            <td className="px-4 py-3 text-right">
                              {money(line.credit)}
                            </td>

                            {selectedJournal.status === "DRAFT" && (
                              <td className="px-4 py-3">
                                <button
                                  onClick={() => removeLine(line)}
                                  className="text-red-600"
                                  title="Remove line"
                                >
                                  <Trash2 size={16} />
                                </button>
                              </td>
                            )}
                          </tr>
                        ))}
                      </tbody>

                      <tfoot className="border-t bg-gray-50 font-semibold">
                        <tr>
                          <td className="px-4 py-3" colSpan={2}>Totals</td>
                          <td className="px-4 py-3 text-right">
                            {money(debitTotal)}
                          </td>
                          <td className="px-4 py-3 text-right">
                            {money(creditTotal)}
                          </td>
                          {selectedJournal.status === "DRAFT" && <td />}
                        </tr>
                      </tfoot>
                    </table>
                  </div>

                  <div className={`rounded-lg p-3 text-sm ${
                    Math.abs(debitTotal - creditTotal) < 0.005
                      ? "bg-green-50 text-green-700"
                      : "bg-yellow-50 text-yellow-800"
                  }`}>
                    {Math.abs(debitTotal - creditTotal) < 0.005
                      ? "Debits and credits are balanced."
                      : `Difference: ${money(Math.abs(debitTotal - creditTotal))}`}
                  </div>

                  {selectedJournal.status === "DRAFT" && (
                    <form
                      onSubmit={addLine}
                      className="space-y-3 rounded-lg border p-4"
                    >
                      <h3 className="font-semibold">Add Journal Line</h3>

                      <div className="grid gap-3 sm:grid-cols-2">
                        <label className="text-sm">
                          Account *
                          <select
                            required
                            value={lineForm.account}
                            onChange={(e) => setLineForm({
                              ...lineForm,
                              account: e.target.value,
                            })}
                            className="mt-1 w-full rounded-lg border p-2"
                          >
                            <option value="">Select account</option>
                            {availableAccounts.map((account) => (
                              <option key={account.id} value={account.id}>
                                {account.code} - {account.name}
                              </option>
                            ))}
                          </select>
                        </label>

                        <label className="text-sm">
                          Description
                          <input
                            value={lineForm.description}
                            onChange={(e) => setLineForm({
                              ...lineForm,
                              description: e.target.value,
                            })}
                            className="mt-1 w-full rounded-lg border p-2"
                          />
                        </label>

                        <label className="text-sm">
                          Debit (KES)
                          <input
                            type="number"
                            min="0"
                            step="0.01"
                            value={lineForm.debit}
                            onChange={(e) => setLineForm({
                              ...lineForm,
                              debit: e.target.value,
                              credit: e.target.value ? "" : lineForm.credit,
                            })}
                            className="mt-1 w-full rounded-lg border p-2"
                          />
                        </label>

                        <label className="text-sm">
                          Credit (KES)
                          <input
                            type="number"
                            min="0"
                            step="0.01"
                            value={lineForm.credit}
                            onChange={(e) => setLineForm({
                              ...lineForm,
                              credit: e.target.value,
                              debit: e.target.value ? "" : lineForm.debit,
                            })}
                            className="mt-1 w-full rounded-lg border p-2"
                          />
                        </label>
                      </div>

                      <div className="flex justify-end">
                        <button
                          disabled={saving}
                          className="inline-flex items-center gap-2 rounded-lg bg-blue-600 px-4 py-2 text-sm text-white disabled:opacity-50"
                        >
                          <Plus size={15} />
                          Add Line
                        </button>
                      </div>
                    </form>
                  )}

                  <div className="flex flex-wrap justify-end gap-2 border-t pt-4">
                    {selectedJournal.status === "DRAFT" && (
                      <button
                        onClick={() => handlePost(selectedJournal)}
                        disabled={
                          saving ||
                          journalLines.length < 2 ||
                          Math.abs(debitTotal - creditTotal) >= 0.005 ||
                          debitTotal <= 0
                        }
                        className="inline-flex items-center gap-2 rounded-lg bg-green-600 px-4 py-2 text-sm text-white disabled:opacity-50"
                      >
                        <Send size={15} />
                        Post Journal
                      </button>
                    )}

                    {selectedJournal.status === "POSTED" && (
                      <button
                        onClick={() => handleReverse(selectedJournal)}
                        disabled={saving}
                        className="inline-flex items-center gap-2 rounded-lg bg-red-600 px-4 py-2 text-sm text-white disabled:opacity-50"
                      >
                        <RotateCcw size={15} />
                        Reverse Journal
                      </button>
                    )}
                  </div>
                </>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
