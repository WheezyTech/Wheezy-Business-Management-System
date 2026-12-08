
import { useCallback, useEffect, useState } from "react";
import {
  RefreshCw,
  Download,
  FileText,
  Scale,
  TrendingUp,
  Landmark,
} from "lucide-react";

import {
  getAccounts,
  getGeneralLedger,
  getTrialBalance,
  getProfitAndLoss,
  getBalanceSheet,
} from "../../services/finance/financeApi";

import type {
  FinanceAccount,
  FinancialReportParams,
} from "../../services/finance/financeApi";

interface Props {
  companyId: string;
}

type ReportType =
  | "general-ledger"
  | "trial-balance"
  | "profit-and-loss"
  | "balance-sheet";

interface ReportColumn {
  key: string;
  label: string;
}

const reportOptions: {
  id: ReportType;
  label: string;
  description: string;
  icon: React.ElementType;
}[] = [
  {
    id: "general-ledger",
    label: "General Ledger",
    description: "Account transactions and running balances",
    icon: FileText,
  },
  {
    id: "trial-balance",
    label: "Trial Balance",
    description: "Debit and credit balances",
    icon: Scale,
  },
  {
    id: "profit-and-loss",
    label: "Profit & Loss",
    description: "Income, expenses and net result",
    icon: TrendingUp,
  },
  {
    id: "balance-sheet",
    label: "Balance Sheet",
    description: "Assets, liabilities and equity",
    icon: Landmark,
  },
];

const money = (value: unknown) => {
  const number = Number(value);

  if (!Number.isFinite(number)) return String(value ?? "");

  return new Intl.NumberFormat("en-KE", {
    style: "currency",
    currency: "KES",
    minimumFractionDigits: 2,
  }).format(number);
};

function todayLocal() {
  const date = new Date();
  const year = date.getFullYear();
  const month = String(date.getMonth() + 1).padStart(2, "0");
  const day = String(date.getDate()).padStart(2, "0");
  return `${year}-${month}-${day}`;
}

function firstDayOfYear() {
  return `${new Date().getFullYear()}-01-01`;
}

function extractRows(data: any): Record<string, any>[] {
  if (Array.isArray(data)) return data;

  if (!data || typeof data !== "object") return [];

  const possibleKeys = [
    "results",
    "entries",
    "transactions",
    "accounts",
    "lines",
    "data",
    "rows",
  ];

  for (const key of possibleKeys) {
    if (Array.isArray(data[key])) return data[key];
  }

  return [];
}

function extractSummary(data: any) {
  if (!data || typeof data !== "object" || Array.isArray(data)) {
    return {};
  }

  const ignored = [
    "results",
    "entries",
    "transactions",
    "accounts",
    "lines",
    "data",
    "rows",
  ];

  return Object.fromEntries(
    Object.entries(data).filter(
      ([key, value]) =>
        !ignored.includes(key) &&
        (typeof value !== "object" || value === null)
    )
  );
}

function formatLabel(key: string) {
  return key
    .replace(/_/g, " ")
    .replace(/\b\w/g, (letter) => letter.toUpperCase());
}

function displayValue(key: string, value: any) {
  if (value === null || value === undefined || value === "") return "—";

  if (
    typeof value === "number" &&
    /(amount|balance|debit|credit|income|expense|profit|loss|total)/i.test(key)
  ) {
    return money(value);
  }

  if (typeof value === "boolean") return value ? "Yes" : "No";

  if (typeof value === "object") return JSON.stringify(value);

  return String(value);
}

function downloadCsv(
  filename: string,
  columns: ReportColumn[],
  rows: Record<string, any>[]
) {
  const escapeCsv = (value: unknown) => {
    const text = String(value ?? "");
    return `"${text.replace(/"/g, '""')}"`;
  };

  const lines = [
    columns.map((column) => escapeCsv(column.label)).join(","),
    ...rows.map((row) =>
      columns.map((column) => escapeCsv(row[column.key])).join(",")
    ),
  ];

  const blob = new Blob(["\uFEFF" + lines.join("\r\n")], {
    type: "text/csv;charset=utf-8;",
  });

  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");

  link.href = url;
  link.download = filename;
  link.click();

  URL.revokeObjectURL(url);
}

export default function FinanceReports({ companyId }: Props) {
  const [reportType, setReportType] =
    useState<ReportType>("trial-balance");

  const [accounts, setAccounts] = useState<FinanceAccount[]>([]);
  const [accountId, setAccountId] = useState("");

  const [fromDate, setFromDate] = useState(firstDayOfYear());
  const [toDate, setToDate] = useState(todayLocal());

  const [reportData, setReportData] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const loadAccounts = useCallback(async () => {
    if (!companyId) return;

    try {
      const response = await getAccounts({ company: companyId });
      setAccounts(response);
    } catch {
      setAccounts([]);
    }
  }, [companyId]);

  useEffect(() => {
    loadAccounts();
  }, [loadAccounts]);

  const loadReport = useCallback(async () => {
    if (!companyId) {
      setError("Select a company first.");
      return;
    }

    if (fromDate && toDate && fromDate > toDate) {
      setError("The start date cannot be after the end date.");
      return;
    }

    try {
      setLoading(true);
      setError("");
      setReportData(null);

      const params: FinancialReportParams = {
        company: companyId,
      };

      if (fromDate) params.from_date = fromDate;
      if (toDate) params.to_date = toDate;
      if (accountId && reportType === "general-ledger") {
        params.account = accountId;
      }

      let response;

      switch (reportType) {
        case "general-ledger":
          response = await getGeneralLedger(params);
          break;

        case "trial-balance":
          response = await getTrialBalance(params);
          break;

        case "profit-and-loss":
          response = await getProfitAndLoss(params);
          break;

        case "balance-sheet":
          response = await getBalanceSheet({
            company: companyId,
            to_date: toDate,
          });
          break;
      }

      setReportData(response);
    } catch (err: any) {
      const data = err?.response?.data;

      setError(
        typeof data?.detail === "string"
          ? data.detail
          : data
            ? JSON.stringify(data)
            : err?.message || "Unable to load report."
      );
    } finally {
      setLoading(false);
    }
  }, [companyId, reportType, fromDate, toDate, accountId]);

  useEffect(() => {
    if (companyId) loadReport();
  }, [companyId, reportType, loadReport]);

  const rows = extractRows(reportData);
  const summary = extractSummary(reportData);

  const columns: ReportColumn[] = rows.length
    ? Object.keys(rows[0]).map((key) => ({
        key,
        label: formatLabel(key),
      }))
    : [];

  const currentReport = reportOptions.find(
    (report) => report.id === reportType
  );

  const exportReport = () => {
    if (!rows.length || !columns.length) {
      setError("There are no tabular report rows to export.");
      return;
    }

    downloadCsv(
      `${reportType}-${toDate}.csv`,
      columns,
      rows
    );
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">
            Financial Reports
          </h1>
          <p className="mt-1 text-sm text-gray-500">
            Review financial performance and accounting balances.
          </p>
        </div>

        <div className="flex gap-2">
          <button
            onClick={loadReport}
            disabled={loading}
            className="inline-flex items-center gap-2 rounded-lg border px-4 py-2 text-sm hover:bg-gray-50 disabled:opacity-50"
          >
            <RefreshCw size={16} />
            Refresh
          </button>

          <button
            onClick={exportReport}
            disabled={!rows.length}
            className="inline-flex items-center gap-2 rounded-lg bg-green-600 px-4 py-2 text-sm font-medium text-white disabled:opacity-50"
          >
            <Download size={16} />
            Export CSV
          </button>
        </div>
      </div>

      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        {reportOptions.map((report) => {
          const Icon = report.icon;
          const active = reportType === report.id;

          return (
            <button
              key={report.id}
              onClick={() => setReportType(report.id)}
              className={`rounded-xl border p-4 text-left transition ${
                active
                  ? "border-blue-500 bg-blue-50"
                  : "border-gray-200 bg-white hover:bg-gray-50"
              }`}
            >
              <Icon
                size={22}
                className={active ? "text-blue-600" : "text-gray-500"}
              />
              <h3 className="mt-3 font-semibold text-gray-900">
                {report.label}
              </h3>
              <p className="mt-1 text-xs text-gray-500">
                {report.description}
              </p>
            </button>
          );
        })}
      </div>

      <section className="space-y-4 rounded-xl border bg-white p-5">
        <h2 className="font-semibold text-gray-900">
          Report filters
        </h2>

        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <label className="text-sm">
            From date
            <input
              type="date"
              value={fromDate}
              onChange={(e) => setFromDate(e.target.value)}
              className="mt-1 w-full rounded-lg border p-2"
              disabled={reportType === "balance-sheet"}
            />
          </label>

          <label className="text-sm">
            To date
            <input
              type="date"
              value={toDate}
              onChange={(e) => setToDate(e.target.value)}
              className="mt-1 w-full rounded-lg border p-2"
            />
          </label>

          {reportType === "general-ledger" && (
            <label className="text-sm">
              Account
              <select
                value={accountId}
                onChange={(e) => setAccountId(e.target.value)}
                className="mt-1 w-full rounded-lg border p-2"
              >
                <option value="">All accounts</option>
                {accounts.map((account) => (
                  <option key={account.id} value={account.id}>
                    {account.code} - {account.name}
                  </option>
                ))}
              </select>
            </label>
          )}

          <div className="flex items-end">
            <button
              onClick={loadReport}
              disabled={loading}
              className="w-full rounded-lg bg-blue-600 px-4 py-2.5 text-sm font-medium text-white disabled:opacity-50"
            >
              {loading ? "Generating..." : "Generate Report"}
            </button>
          </div>
        </div>

        {reportType === "balance-sheet" && (
          <p className="text-xs text-gray-500">
            Balance Sheet reports show cumulative balances up to the selected date.
          </p>
        )}
      </section>

      {error && (
        <div className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
          {error}
        </div>
      )}

      <section className="overflow-hidden rounded-xl border bg-white">
        <div className="flex flex-col justify-between gap-2 border-b p-5 sm:flex-row sm:items-center">
          <div>
            <h2 className="text-lg font-semibold text-gray-900">
              {currentReport?.label}
            </h2>
            <p className="text-sm text-gray-500">
              {reportType === "balance-sheet"
                ? `Balances up to ${toDate}`
                : `${fromDate} to ${toDate}`}
            </p>
          </div>

          <span className="rounded-full bg-gray-100 px-3 py-1 text-xs text-gray-600">
            Currency: KES
          </span>
        </div>

        {loading ? (
          <div className="p-12 text-center text-sm text-gray-500">
            Generating financial report...
          </div>
        ) : !reportData ? (
          <div className="p-12 text-center text-sm text-gray-500">
            Select your filters and generate a report.
          </div>
        ) : (
          <div className="space-y-5 p-5">
            {Object.keys(summary).length > 0 && (
              <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
                {Object.entries(summary).map(([key, value]) => (
                  <div
                    key={key}
                    className="rounded-lg border bg-gray-50 p-4"
                  >
                    <p className="text-xs text-gray-500">
                      {formatLabel(key)}
                    </p>
                    <p className="mt-2 break-words text-lg font-semibold text-gray-900">
                      {displayValue(key, value)}
                    </p>
                  </div>
                ))}
              </div>
            )}

            {rows.length > 0 ? (
              <div className="overflow-x-auto rounded-lg border">
                <table className="w-full text-left text-sm">
                  <thead className="bg-gray-50 text-xs uppercase text-gray-500">
                    <tr>
                      {columns.map((column) => (
                        <th
                          key={column.key}
                          className="whitespace-nowrap px-4 py-3"
                        >
                          {column.label}
                        </th>
                      ))}
                    </tr>
                  </thead>

                  <tbody className="divide-y">
                    {rows.map((row, index) => (
                      <tr key={row.id || index} className="hover:bg-gray-50">
                        {columns.map((column) => (
                          <td
                            key={column.key}
                            className="whitespace-nowrap px-4 py-3"
                          >
                            {displayValue(
                              column.key,
                              row[column.key]
                            )}
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <div className="rounded-lg border border-dashed p-8 text-center text-sm text-gray-500">
                No report rows were returned for this period.
              </div>
            )}

            {rows.length === 0 &&
              Object.keys(summary).length === 0 && (
                <pre className="overflow-x-auto rounded-lg bg-gray-50 p-4 text-xs">
                  {JSON.stringify(reportData, null, 2)}
                </pre>
              )}
          </div>
        )}
      </section>
    </div>
  );
}
