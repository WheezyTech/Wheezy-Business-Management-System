
import { useEffect, useMemo, useState } from "react";
import type { FormEvent } from "react";
import {
  Download,
  FileSpreadsheet,
  Printer,
  RefreshCw,
} from "lucide-react";

import {
  getFinanceAccounts,
  getFinanceReport,
  type FinanceAccountOption,
  type FinanceReportType,
} from "../../services/financeReportsApi";

import "./FinanceReportsPage.css";

interface Props {
  companyId: string;
}

const REPORTS: { value: FinanceReportType; label: string }[] = [
  { value: "trial-balance", label: "Trial Balance" },
  { value: "general-ledger", label: "General Ledger" },
  { value: "profit-and-loss", label: "Profit & Loss" },
  { value: "balance-sheet", label: "Balance Sheet" },
  { value: "cash-bank-movement", label: "Cash & Bank Movement" },
];

const today = new Date().toISOString().slice(0, 10);
const yearStart = `${new Date().getFullYear()}-01-01`;

function getRows(data: any): Record<string, any>[] {
  if (Array.isArray(data)) return data;

  if (!data || typeof data !== "object") return [];

  for (const key of [
    "rows",
    "results",
    "accounts",
    "lines",
    "transactions",
    "movements",
    "items",
  ]) {
    if (Array.isArray(data[key])) return data[key];
  }

  return [];
}

function formatValue(value: any): string {
  if (value === null || value === undefined) return "—";

  if (typeof value === "number") {
    return value.toLocaleString("en-KE", {
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    });
  }

  if (typeof value === "boolean") return value ? "Yes" : "No";

  if (typeof value === "object") return JSON.stringify(value);

  return String(value);
}

function money(value: any): string {
  const number = Number(value ?? 0);

  if (!Number.isFinite(number)) return "—";

  return `KES ${number.toLocaleString("en-KE", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  })}`;
}

function downloadCsv(filename: string, rows: Record<string, any>[]) {
  if (!rows.length) return;

  const headers = Array.from(
    new Set(rows.flatMap((row) => Object.keys(row)))
  );

  const escapeCsv = (value: any) => {
    const text = formatValue(value).replace(/"/g, '""');
    return `"${text}"`;
  };

  const csv = [
    headers.map(escapeCsv).join(","),
    ...rows.map((row) =>
      headers.map((header) => escapeCsv(row[header])).join(",")
    ),
  ].join("\r\n");

  const blob = new Blob(["\uFEFF" + csv], {
    type: "text/csv;charset=utf-8;",
  });

  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");

  link.href = url;
  link.download = filename;
  link.click();

  URL.revokeObjectURL(url);
}

export default function FinanceReportsPage({ companyId }: Props) {
  const [reportType, setReportType] =
    useState<FinanceReportType>("trial-balance");

  const [accounts, setAccounts] = useState<FinanceAccountOption[]>([]);
  const [accountId, setAccountId] = useState("");
  const [cashAccountIds, setCashAccountIds] = useState<string[]>([]);

  const [startDate, setStartDate] = useState(yearStart);
  const [endDate, setEndDate] = useState(today);
  const [asOfDate, setAsOfDate] = useState(today);

  const [reportData, setReportData] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!companyId) return;

    getFinanceAccounts(companyId)
      .then(setAccounts)
      .catch(() => setAccounts([]));
  }, [companyId]);

  const selectedReport = useMemo(
    () => REPORTS.find((item) => item.value === reportType),
    [reportType]
  );

  const rows = useMemo(() => getRows(reportData), [reportData]);

  const isDateRangeReport = [
    "general-ledger",
    "profit-and-loss",
    "cash-bank-movement",
  ].includes(reportType);

  async function handleGenerate(event: FormEvent) {
    event.preventDefault();
    setError("");
    setReportData(null);

    if (!companyId) {
      setError("Select a company before generating a report.");
      return;
    }

    if (isDateRangeReport && startDate > endDate) {
      setError("The start date cannot be later than the end date.");
      return;
    }

    if (reportType === "general-ledger" && !accountId) {
      setError("Select an account for the General Ledger.");
      return;
    }

    if (
      reportType === "cash-bank-movement" &&
      cashAccountIds.length === 0
    ) {
      setError("Select at least one cash or bank account.");
      return;
    }

    const filters = {
      company_id: companyId,
      ...(isDateRangeReport
        ? { start_date: startDate, end_date: endDate }
        : { as_of: asOfDate }),
      ...(reportType === "general-ledger" ? { account_id: accountId } : {}),
      ...(reportType === "cash-bank-movement"
        ? { account_ids: cashAccountIds }
        : {}),
    };

    setLoading(true);

    try {
      const result = await getFinanceReport(reportType, filters);
      setReportData(result);
    } catch (err: any) {
      setError(
        err?.response?.data?.detail ||
          err?.response?.data?.error ||
          "Unable to generate this report. Check your access and report filters."
      );
    } finally {
      setLoading(false);
    }
  }

  function toggleCashAccount(id: string) {
    setCashAccountIds((current) =>
      current.includes(id)
        ? current.filter((item) => item !== id)
        : [...current, id]
    );
  }

  function exportReport() {
    if (!reportData) return;

    const exportRows = rows.length
      ? rows
      : Object.entries(reportData).map(([key, value]) => ({
          field: key,
          value: formatValue(value),
        }));

    downloadCsv(`${reportType}-${today}.csv`, exportRows);
  }

  return (
    <div className="finance-reports-page">
      <div className="reports-heading">
        <div>
          <span className="reports-eyebrow">FINANCE MODULE</span>
          <h1>Financial Reports</h1>
          <p>Generate and review accounting reports for your company.</p>
        </div>

        <div className="reports-heading-icon">
          <FileSpreadsheet size={28} />
        </div>
      </div>

      <form className="reports-filter-card" onSubmit={handleGenerate}>
        <div className="reports-filter-title">
          <h2>Report configuration</h2>
          <span>Choose a report and reporting period</span>
        </div>

        <div className="reports-filter-grid">
          <label>
            Report type
            <select
              value={reportType}
              onChange={(event) => {
                setReportType(event.target.value as FinanceReportType);
                setReportData(null);
                setError("");
              }}
            >
              {REPORTS.map((report) => (
                <option key={report.value} value={report.value}>
                  {report.label}
                </option>
              ))}
            </select>
          </label>

          {isDateRangeReport ? (
            <>
              <label>
                Start date
                <input
                  type="date"
                  value={startDate}
                  onChange={(event) => setStartDate(event.target.value)}
                  required
                />
              </label>

              <label>
                End date
                <input
                  type="date"
                  value={endDate}
                  onChange={(event) => setEndDate(event.target.value)}
                  required
                />
              </label>
            </>
          ) : (
            <label>
              Report as at
              <input
                type="date"
                value={asOfDate}
                onChange={(event) => setAsOfDate(event.target.value)}
                required
              />
            </label>
          )}

          {reportType === "general-ledger" && (
            <label>
              Account
              <select
                value={accountId}
                onChange={(event) => setAccountId(event.target.value)}
                required
              >
                <option value="">Select account</option>
                {accounts.map((account) => (
                  <option key={account.id} value={account.id}>
                    {account.code} — {account.name}
                  </option>
                ))}
              </select>
            </label>
          )}
        </div>

        {reportType === "cash-bank-movement" && (
          <div className="cash-account-selector">
            <span>Select cash and bank accounts</span>

            <div className="cash-account-options">
              {accounts
                .filter((account) => account.account_type === "ASSET")
                .map((account) => (
                  <label key={account.id} className="cash-account-option">
                    <input
                      type="checkbox"
                      checked={cashAccountIds.includes(account.id)}
                      onChange={() => toggleCashAccount(account.id)}
                    />
                    {account.code} — {account.name}
                  </label>
                ))}
            </div>
          </div>
        )}

        <div className="reports-filter-actions">
          <button type="submit" disabled={loading}>
            {loading ? (
              <RefreshCw className="spin" size={17} />
            ) : (
              <FileSpreadsheet size={17} />
            )}
            {loading ? "Generating..." : "Generate report"}
          </button>
        </div>

        {error && <div className="reports-error">{error}</div>}
      </form>

      {reportData && (
        <section className="report-result-card">
          <div className="report-result-heading">
            <div>
              <span className="reports-eyebrow">GENERATED REPORT</span>
              <h2>{selectedReport?.label}</h2>
              <p>
                {isDateRangeReport
                  ? `${startDate} to ${endDate}`
                  : `As at ${asOfDate}`}
              </p>
            </div>

            <div className="report-actions">
              <button type="button" onClick={exportReport}>
                <Download size={16} />
                Export CSV
              </button>

              <button type="button" onClick={() => window.print()}>
                <Printer size={16} />
                Print / Save PDF
              </button>
            </div>
          </div>

          <div className="report-summary-grid">
            {[
              ["Total Debits", reportData.total_debit ?? reportData.total_debits],
              ["Total Credits", reportData.total_credit ?? reportData.total_credits],
              ["Total Income", reportData.total_income],
              ["Total Expenses", reportData.total_expenses],
              ["Net Profit", reportData.net_profit],
              ["Difference", reportData.difference],
            ]
              .filter(([, value]) => value !== undefined)
              .map(([label, value]) => (
                <div className="report-summary-item" key={String(label)}>
                  <span>{label}</span>
                  <strong>{money(value)}</strong>
                </div>
              ))}
          </div>

          {reportData.is_balanced !== undefined && (
            <div
              className={`report-balance-status ${
                reportData.is_balanced ? "balanced" : "unbalanced"
              }`}
            >
              {reportData.is_balanced
                ? "The report is balanced."
                : "The report is not balanced. Review the figures."}
            </div>
          )}

          {rows.length > 0 ? (
            <div className="report-table-wrapper">
              <table className="report-table">
                <thead>
                  <tr>
                    {Array.from(
                      new Set(rows.flatMap((row) => Object.keys(row)))
                    ).map((key) => (
                      <th key={key}>
                        {key.replace(/_/g, " ")}
                      </th>
                    ))}
                  </tr>
                </thead>

                <tbody>
                  {rows.map((row, index) => {
                    const columns = Array.from(
                      new Set(rows.flatMap((item) => Object.keys(item)))
                    );

                    return (
                      <tr key={row.id ?? index}>
                        {columns.map((column) => (
                          <td key={column}>
                            {formatValue(row[column])}
                          </td>
                        ))}
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          ) : (
            <pre className="report-raw-data">
              {JSON.stringify(reportData, null, 2)}
            </pre>
          )}
        </section>
      )}
    </div>
  );
}
