
import { useCallback, useEffect, useState } from "react";
import {
  Wallet,
  Landmark,
  BookOpen,
  TrendingUp,
  TrendingDown,
  FileText,
  CalendarDays,
  RefreshCw,
  ArrowUpRight,
  AlertCircle,
} from "lucide-react";

import {
  getAccounts,
  getJournalEntries,
  getTrialBalance,
  getProfitAndLoss,
  type FinanceAccount,
  type JournalEntry,
} from "../../services/finance/financeApi";

interface Props {
  companyId: string;
}

interface DashboardData {
  accounts: FinanceAccount[];
  journals: JournalEntry[];
  trialBalance: {
    total_debit: string;
    total_credit: string;
    balanced: boolean;
  };
  profitAndLoss: {
    total_income: string;
    total_expenses: string;
    net_profit: string;
  };
}

const money = (value: string | number | undefined) =>
  new Intl.NumberFormat("en-KE", {
    style: "currency",
    currency: "KES",
    minimumFractionDigits: 2,
  }).format(Number(value || 0));

const FinanceDashboard = ({ companyId }: Props) => {
  const [data, setData] = useState<DashboardData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const today = new Date().toISOString().slice(0, 10);
  const yearStart = `${new Date().getFullYear()}-01-01`;

  const loadDashboard = useCallback(async () => {
    if (!companyId) {
      setError("Select a company to view its finance dashboard.");
      setLoading(false);
      return;
    }

    try {
      setLoading(true);
      setError("");

      const [
        accounts,
        journals,
        trialBalance,
        profitAndLoss,
      ] = await Promise.all([
        getAccounts({ company: companyId }),
        getJournalEntries({ company: companyId }),
        getTrialBalance({
          company: companyId,
          to_date: today,
        }),
        getProfitAndLoss({
          company: companyId,
          from_date: yearStart,
          to_date: today,
        }),
      ]);

      setData({
        accounts,
        journals,
        trialBalance,
        profitAndLoss,
      });
    } catch (err: any) {
      setError(
        err?.response?.data?.detail ||
        err?.response?.data?.message ||
        "Unable to load finance dashboard. Check your permissions and API connection."
      );
    } finally {
      setLoading(false);
    }
  }, [companyId, today, yearStart]);

  useEffect(() => {
    loadDashboard();
  }, [loadDashboard]);

  const recentJournals = data?.journals.slice(0, 6) || [];

  const totalAccounts = data?.accounts.length || 0;
  const activeAccounts =
    data?.accounts.filter((account) => account.is_active).length || 0;

  const draftJournals =
    data?.journals.filter((journal) => journal.status === "DRAFT").length || 0;

  const postedJournals =
    data?.journals.filter((journal) => journal.status === "POSTED").length || 0;

  const cards = [
    {
      title: "Total accounts",
      value: totalAccounts.toString(),
      description: `${activeAccounts} active accounts`,
      icon: Landmark,
    },
    {
      title: "Journal entries",
      value: (data?.journals.length || 0).toString(),
      description: `${postedJournals} posted`,
      icon: BookOpen,
    },
    {
      title: "Total income",
      value: money(data?.profitAndLoss.total_income),
      description: "Year to date",
      icon: TrendingUp,
    },
    {
      title: "Total expenses",
      value: money(data?.profitAndLoss.total_expenses),
      description: "Year to date",
      icon: TrendingDown,
    },
  ];

  if (loading && !data) {
    return (
      <div className="flex min-h-80 items-center justify-center">
        <RefreshCw className="animate-spin text-blue-600" size={28} />
        <span className="ml-3 text-gray-600">
          Loading finance dashboard...
        </span>
      </div>
    );
  }

  if (error && !data) {
    return (
      <div className="rounded-xl border border-red-200 bg-red-50 p-6">
        <div className="flex items-center gap-2 font-semibold text-red-700">
          <AlertCircle size={20} />
          Finance dashboard unavailable
        </div>
        <p className="mt-2 text-sm text-red-600">{error}</p>
        <button
          onClick={loadDashboard}
          className="mt-4 rounded-lg bg-red-600 px-4 py-2 text-sm text-white hover:bg-red-700"
        >
          Try again
        </button>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">
            Finance Dashboard
          </h1>
          <p className="mt-1 text-sm text-gray-500">
            Financial overview and accounting activity
          </p>
        </div>

        <button
          onClick={loadDashboard}
          disabled={loading}
          className="flex items-center gap-2 rounded-lg border border-gray-300 bg-white px-4 py-2 text-sm font-medium hover:bg-gray-50 disabled:opacity-50"
        >
          <RefreshCw size={16} className={loading ? "animate-spin" : ""} />
          Refresh
        </button>
      </div>

      {error && (
        <div className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
          {error}
        </div>
      )}

      {/* Summary cards */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {cards.map((card) => {
          const Icon = card.icon;

          return (
            <div
              key={card.title}
              className="rounded-xl border border-gray-200 bg-white p-5 shadow-sm"
            >
              <div className="flex items-center justify-between">
                <p className="text-sm font-medium text-gray-500">
                  {card.title}
                </p>
                <div className="rounded-lg bg-blue-50 p-2 text-blue-700">
                  <Icon size={20} />
                </div>
              </div>

              <p className="mt-4 break-words text-2xl font-bold text-gray-900">
                {card.value}
              </p>

              <p className="mt-1 text-xs text-gray-500">
                {card.description}
              </p>
            </div>
          );
        })}
      </div>

      {/* Profit and trial balance */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <div className="rounded-xl border border-gray-200 bg-white p-6 shadow-sm">
          <div className="flex items-center gap-3">
            <div className="rounded-lg bg-green-50 p-2 text-green-700">
              <Wallet size={21} />
            </div>
            <div>
              <h2 className="font-semibold text-gray-900">
                Net profit / loss
              </h2>
              <p className="text-xs text-gray-500">
                Year-to-date accounting result
              </p>
            </div>
          </div>

          <p className="mt-5 text-3xl font-bold text-gray-900">
            {money(data?.profitAndLoss.net_profit)}
          </p>

          <p className="mt-2 text-sm text-gray-500">
            Income less expenses
          </p>
        </div>

        <div className="rounded-xl border border-gray-200 bg-white p-6 shadow-sm">
          <div className="flex items-center gap-3">
            <div className="rounded-lg bg-purple-50 p-2 text-purple-700">
              <FileText size={21} />
            </div>
            <div>
              <h2 className="font-semibold text-gray-900">
                Trial balance
              </h2>
              <p className="text-xs text-gray-500">
                As at {today}
              </p>
            </div>
          </div>

          <div className="mt-5 grid grid-cols-2 gap-4">
            <div>
              <p className="text-xs text-gray-500">Debit balance</p>
              <p className="mt-1 break-words font-semibold text-gray-900">
                {money(data?.trialBalance.total_debit)}
              </p>
            </div>

            <div>
              <p className="text-xs text-gray-500">Credit balance</p>
              <p className="mt-1 break-words font-semibold text-gray-900">
                {money(data?.trialBalance.total_credit)}
              </p>
            </div>
          </div>

          <p className="mt-4 text-sm">
            <span
              className={
                data?.trialBalance.balanced
                  ? "font-semibold text-green-700"
                  : "font-semibold text-red-700"
              }
            >
              {data?.trialBalance.balanced
                ? "Debit and credit balances agree"
                : "Trial balance is not balanced"}
            </span>
          </p>
        </div>
      </div>

      {/* Journal activity */}
      <div className="overflow-hidden rounded-xl border border-gray-200 bg-white shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-gray-200 p-5">
          <div>
            <h2 className="font-semibold text-gray-900">
              Recent journal entries
            </h2>
            <p className="text-xs text-gray-500">
              Latest accounting transactions
            </p>
          </div>

          <span className="text-sm text-gray-500">
            {draftJournals} draft journals
          </span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="bg-gray-50 text-xs uppercase text-gray-500">
              <tr>
                <th className="px-5 py-3">Journal number</th>
                <th className="px-5 py-3">Date</th>
                <th className="px-5 py-3">Description</th>
                <th className="px-5 py-3">Status</th>
                <th className="px-5 py-3 text-right">Debit</th>
              </tr>
            </thead>

            <tbody className="divide-y divide-gray-100">
              {recentJournals.map((journal) => (
                <tr key={journal.id} className="hover:bg-gray-50">
                  <td className="whitespace-nowrap px-5 py-4 font-medium text-gray-900">
                    {journal.entry_number}
                  </td>
                  <td className="whitespace-nowrap px-5 py-4 text-gray-600">
                    {journal.entry_date}
                  </td>
                  <td className="min-w-48 px-5 py-4 text-gray-600">
                    {journal.description}
                  </td>
                  <td className="px-5 py-4">
                    <span
                      className={`rounded-full px-2.5 py-1 text-xs font-medium ${
                        journal.status === "POSTED"
                          ? "bg-green-100 text-green-700"
                          : journal.status === "REVERSED"
                          ? "bg-red-100 text-red-700"
                          : "bg-yellow-100 text-yellow-700"
                      }`}
                    >
                      {journal.status}
                    </span>
                  </td>
                  <td className="whitespace-nowrap px-5 py-4 text-right font-medium">
                    {money(journal.debit_total)}
                  </td>
                </tr>
              ))}

              {recentJournals.length === 0 && (
                <tr>
                  <td
                    colSpan={5}
                    className="px-5 py-10 text-center text-gray-500"
                  >
                    No journal entries have been recorded yet.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Quick links */}
      <div>
        <h2 className="mb-4 font-semibold text-gray-900">
          Finance modules
        </h2>

        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 xl:grid-cols-4">
          {[
            {
              title: "Chart of Accounts",
              description: "Manage financial accounts",
              path: "/finance/accounts",
              icon: Landmark,
            },
            {
              title: "Fiscal Years",
              description: "Manage financial years",
              path: "/finance/fiscal-years",
              icon: CalendarDays,
            },
            {
              title: "Accounting Periods",
              description: "Manage open and closed periods",
              path: "/finance/periods",
              icon: CalendarDays,
            },
            {
              title: "Journal Entries",
              description: "Record and post transactions",
              path: "/finance/journals",
              icon: BookOpen,
            },
          ].map((item) => {
            const Icon = item.icon;

            return (
              <a
                key={item.path}
                href={item.path}
                className="flex items-center justify-between rounded-xl border border-gray-200 bg-white p-4 transition hover:border-blue-300 hover:shadow-sm"
              >
                <div className="flex items-center gap-3">
                  <Icon className="text-blue-700" size={21} />
                  <div>
                    <p className="text-sm font-semibold text-gray-900">
                      {item.title}
                    </p>
                    <p className="text-xs text-gray-500">
                      {item.description}
                    </p>
                  </div>
                </div>
                <ArrowUpRight size={17} className="text-gray-400" />
              </a>
            );
          })}
        </div>
      </div>
    </div>
  );
};

export default FinanceDashboard;
