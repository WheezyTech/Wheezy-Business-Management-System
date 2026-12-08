
import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Activity,
  ArrowDownToLine,
  ArrowUpFromLine,
  Banknote,
  BookOpen,
  FileBarChart,
  FileText,
  RefreshCw,
  Scale,
  Wallet,
} from "lucide-react";

import { getFinanceReport } from "../../services/financeReportsApi";
import "./FinanceDashboardPage.css";

interface Props {
  companyId: string;
}

interface DashboardData {
  trialBalance: any;
  profitAndLoss: any;
  balanceSheet: any;
}

const today = new Date().toISOString().slice(0, 10);
const yearStart = `${new Date().getFullYear()}-01-01`;

function amount(value: unknown): string {
  const number = Number(value ?? 0);

  if (!Number.isFinite(number)) return "KES 0.00";

  return `KES ${number.toLocaleString("en-KE", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  })}`;
}

function firstValue(data: any, keys: string[]): unknown {
  for (const key of keys) {
    if (data?.[key] !== undefined && data?.[key] !== null) {
      return data[key];
    }
  }
  return 0;
}

export default function FinanceDashboardPage({ companyId }: Props) {
  const [data, setData] = useState<DashboardData | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [asOf, setAsOf] = useState(today);
  const [startDate, setStartDate] = useState(yearStart);
  const [endDate, setEndDate] = useState(today);

  const loadDashboard = useCallback(async () => {
    if (!companyId) {
      setError("Select a company to view its financial dashboard.");
      return;
    }

    setLoading(true);
    setError("");

    try {
      const [trialBalance, profitAndLoss, balanceSheet] =
        await Promise.all([
          getFinanceReport("trial-balance", {
            company_id: companyId,
            as_of: asOf,
          }),
          getFinanceReport("profit-and-loss", {
            company_id: companyId,
            start_date: startDate,
            end_date: endDate,
          }),
          getFinanceReport("balance-sheet", {
            company_id: companyId,
            as_of: asOf,
          }),
        ]);

      setData({ trialBalance, profitAndLoss, balanceSheet });
    } catch (err: any) {
      setError(
        err?.response?.data?.detail ||
          err?.response?.data?.error ||
          "Could not load the financial dashboard."
      );
    } finally {
      setLoading(false);
    }
  }, [companyId, asOf, startDate, endDate]);

  useEffect(() => {
    loadDashboard();
  }, [loadDashboard]);

  const cards = data
    ? [
        {
          label: "Total Income",
          value: amount(
            firstValue(data.profitAndLoss, ["total_income", "income"])
          ),
          icon: ArrowUpFromLine,
          className: "income",
        },
        {
          label: "Total Expenses",
          value: amount(
            firstValue(data.profitAndLoss, ["total_expenses", "expenses"])
          ),
          icon: ArrowDownToLine,
          className: "expenses",
        },
        {
          label: "Net Profit / Loss",
          value: amount(
            firstValue(data.profitAndLoss, ["net_profit", "profit", "net_income"])
          ),
          icon: Activity,
          className: "profit",
        },
        {
          label: "Total Assets",
          value: amount(
            firstValue(data.balanceSheet, ["total_assets", "assets_total"])
          ),
          icon: Wallet,
          className: "assets",
        },
        {
          label: "Total Liabilities",
          value: amount(
            firstValue(data.balanceSheet, [
              "total_liabilities",
              "liabilities_total",
            ])
          ),
          icon: Scale,
          className: "liabilities",
        },
        {
          label: "Total Equity",
          value: amount(
            firstValue(data.balanceSheet, ["total_equity", "equity_total"])
          ),
          icon: Banknote,
          className: "equity",
        },
      ]
    : [];

  const shortcuts = [
    {
      title: "Chart of Accounts",
      description: "Manage ledger accounts and account classifications.",
      path: "/finance/accounts",
      icon: BookOpen,
    },
    {
      title: "Journals",
      description: "Create, review, post and reverse journal entries.",
      path: "/finance/journals",
      icon: FileText,
    },
    {
      title: "Financial Reports",
      description: "Trial balance, ledger, profit and loss and balance sheet.",
      path: "/finance/reports",
      icon: FileBarChart,
    },
    {
      title: "Bank Reconciliation",
      description: "Match bank statement transactions and reconcile balances.",
      path: "/finance/bank-reconciliation",
      icon: Scale,
    },
    {
      title: "Customer Invoices",
      description: "Manage customers, invoices and receipts.",
      path: "/finance/invoices",
      icon: ArrowUpFromLine,
    },
    {
      title: "Supplier Bills",
      description: "Manage suppliers, bills and supplier payments.",
      path: "/finance/supplier-bills",
      icon: ArrowDownToLine,
    },
  ];

  return (
    <main className="finance-dashboard">
      <header className="finance-dashboard-header">
        <div>
          <span className="finance-eyebrow">WBMS / FINANCE</span>
          <h1>Finance Dashboard</h1>
          <p>Financial position and accounting activity overview.</p>
        </div>

        <button
          type="button"
          className="finance-refresh-button"
          onClick={loadDashboard}
          disabled={loading}
        >
          <RefreshCw size={17} className={loading ? "finance-spinning" : ""} />
          Refresh
        </button>
      </header>

      <section className="finance-dashboard-filters">
        <label>
          Balance sheet and trial balance date
          <input
            type="date"
            value={asOf}
            onChange={(event) => setAsOf(event.target.value)}
          />
        </label>

        <label>
          Income and expense start date
          <input
            type="date"
            value={startDate}
            onChange={(event) => setStartDate(event.target.value)}
          />
        </label>

        <label>
          Income and expense end date
          <input
            type="date"
            value={endDate}
            onChange={(event) => setEndDate(event.target.value)}
          />
        </label>

        <button type="button" onClick={loadDashboard} disabled={loading}>
          Apply dates
        </button>
      </section>

      {error && <div className="finance-dashboard-error">{error}</div>}

      {loading && !data && (
        <div className="finance-dashboard-loading">
          <RefreshCw className="finance-spinning" size={22} />
          Loading financial figures...
        </div>
      )}

      {data && (
        <>
          <section className="finance-metrics-grid">
            {cards.map((card) => {
              const Icon = card.icon;

              return (
                <article
                  className={`finance-metric-card ${card.className}`}
                  key={card.label}
                >
                  <div className="finance-metric-icon">
                    <Icon size={20} />
                  </div>
                  <span>{card.label}</span>
                  <strong>{card.value}</strong>
                </article>
              );
            })}
          </section>

          <section className="finance-integrity-grid">
            <article>
              <span>Trial Balance</span>
              <strong
                className={
                  data.trialBalance.is_balanced ? "status-good" : "status-bad"
                }
              >
                {data.trialBalance.is_balanced
                  ? "Balanced"
                  : "Needs review"}
              </strong>
              <small>
                Debits:{" "}
                {amount(
                  firstValue(data.trialBalance, [
                    "total_debit",
                    "total_debits",
                  ])
                )}
              </small>
              <small>
                Credits:{" "}
                {amount(
                  firstValue(data.trialBalance, [
                    "total_credit",
                    "total_credits",
                  ])
                )}
              </small>
            </article>

            <article>
              <span>Balance Sheet</span>
              <strong
                className={
                  data.balanceSheet.is_balanced
                    ? "status-good"
                    : "status-bad"
                }
              >
                {data.balanceSheet.is_balanced
                  ? "Balanced"
                  : "Needs review"}
              </strong>
              <small>
                Difference:{" "}
                {amount(data.balanceSheet.difference)}
              </small>
            </article>
          </section>
        </>
      )}

      <section className="finance-shortcuts-section">
        <div className="finance-section-heading">
          <div>
            <h2>Finance operations</h2>
            <p>Open a finance workspace.</p>
          </div>
        </div>

        <div className="finance-shortcuts-grid">
          {shortcuts.map((item) => {
            const Icon = item.icon;

            return (
              <Link
                to={item.path}
                className="finance-shortcut-card"
                key={item.path}
              >
                <div className="finance-shortcut-icon">
                  <Icon size={21} />
                </div>
                <div>
                  <h3>{item.title}</h3>
                  <p>{item.description}</p>
                </div>
              </Link>
            );
          })}
        </div>
      </section>

      <div className="finance-dashboard-footer">
        <span>
          Reporting period: {startDate} to {endDate}
        </span>
        <span>Position date: {asOf}</span>
      </div>
    </main>
  );
}
