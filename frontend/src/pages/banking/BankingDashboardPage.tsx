
import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Banknote,
  Building2,
  BarChart3,
  FileSpreadsheet,
  RefreshCw,
  Scale,
} from "lucide-react";

import {
  getBankingDashboardAccounts,
  getBankingDashboardStatements,
  getBankingDashboardReconciliations,
} from "../../services/bankingApi";

import "./BankingDashboardPage.css";

interface Props {
  companyId: string;
}

interface BankAccount {
  id: string;
  name?: string;
  bank_name?: string;
  account_name?: string;
  currency_code?: string;
  is_active?: boolean;
  opening_balance?: string | number;
}

interface BankStatement {
  id: string;
  statement_reference?: string;
  status?: string;
  bank_account?: string | { name?: string; bank_name?: string };
  start_date?: string;
  end_date?: string;
  closing_balance?: string | number;
}

interface Reconciliation {
  id: string;
  status?: string;
  difference?: string | number;
  statement?: string | { statement_reference?: string };
  completed_at?: string;
}

function listData<T>(data: any): T[] {
  if (Array.isArray(data)) return data;
  if (Array.isArray(data?.results)) return data.results;
  return [];
}

function money(value: unknown, currency = "KES") {
  const number = Number(value ?? 0);

  return `${currency} ${number.toLocaleString("en-KE", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  })}`;
}

function statusText(value?: string) {
  return (value || "UNKNOWN").replace(/_/g, " ");
}

export default function BankingDashboardPage({ companyId }: Props) {
  const [accounts, setAccounts] = useState<BankAccount[]>([]);
  const [statements, setStatements] = useState<BankStatement[]>([]);
  const [reconciliations, setReconciliations] = useState<Reconciliation[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const loadDashboard = useCallback(async () => {
    if (!companyId) {
      setError("Select a company to view its banking dashboard.");
      return;
    }

    setLoading(true);
    setError("");

    try {
      const [accountData, statementData, reconciliationData] =
        await Promise.all([
          getBankingDashboardAccounts(companyId),
          getBankingDashboardStatements(companyId),
          getBankingDashboardReconciliations(companyId),
        ]);

      setAccounts(listData<BankAccount>(accountData));
      setStatements(listData<BankStatement>(statementData));
      setReconciliations(listData<Reconciliation>(reconciliationData));
    } catch (err: any) {
      setError(
        err?.response?.data?.detail ||
          err?.response?.data?.error ||
          "Unable to load banking information."
      );
    } finally {
      setLoading(false);
    }
  }, [companyId]);

  useEffect(() => {
    loadDashboard();
  }, [loadDashboard]);

  const activeAccounts = accounts.filter(
    (account) => account.is_active !== false
  );

  const draftStatements = statements.filter(
    (statement) => statement.status === "DRAFT"
  );

  const completedReconciliations = reconciliations.filter(
    (item) => item.status === "COMPLETED"
  );

  const pendingReconciliations = reconciliations.filter(
    (item) => item.status === "DRAFT"
  );

  const shortcuts = [
    {
      title: "Bank Accounts",
      description: "Manage registered company bank accounts.",
      path: "/banking/accounts",
      icon: Building2,
    },
    {
      title: "Bank Statements",
      description: "Create statements and import CSV transactions.",
      path: "/banking/statements",
      icon: FileSpreadsheet,
    },
    {
      title: "Reconciliation",
      description: "Match statement transactions against ledger entries.",
      path: "/finance/bank-reconciliation",
      icon: Scale,
    },
    {
      title: "Financial Reports",
      description: "View financial statements and accounting reports.",
      path: "/finance/reports",
      icon: BarChart3,
    },
  ];

  return (
    <main className="banking-dashboard">
      <header className="banking-dashboard-header">
        <div>
          <span className="banking-eyebrow">WBMS / BANKING</span>
          <h1>Banking Dashboard</h1>
          <p>Bank accounts, statements and reconciliation overview.</p>
        </div>

        <button
          type="button"
          onClick={loadDashboard}
          disabled={loading}
          className="banking-refresh-button"
        >
          <RefreshCw
            size={17}
            className={loading ? "banking-spin" : ""}
          />
          Refresh
        </button>
      </header>

      {error && <div className="banking-error">{error}</div>}

      <section className="banking-summary-grid">
        <article className="banking-summary-card">
          <div className="banking-summary-icon">
            <Building2 size={21} />
          </div>
          <span>Active Bank Accounts</span>
          <strong>{activeAccounts.length}</strong>
          <small>{accounts.length} total accounts</small>
        </article>

        <article className="banking-summary-card">
          <div className="banking-summary-icon">
            <FileSpreadsheet size={21} />
          </div>
          <span>Bank Statements</span>
          <strong>{statements.length}</strong>
          <small>{draftStatements.length} draft statements</small>
        </article>

        <article className="banking-summary-card">
          <div className="banking-summary-icon">
            <Scale size={21} />
          </div>
          <span>Pending Reconciliations</span>
          <strong>{pendingReconciliations.length}</strong>
          <small>Awaiting completion</small>
        </article>

        <article className="banking-summary-card">
          <div className="banking-summary-icon">
            <Banknote size={21} />
          </div>
          <span>Completed Reconciliations</span>
          <strong>{completedReconciliations.length}</strong>
          <small>Completed records</small>
        </article>
      </section>

      <section className="banking-workspace">
        <div className="banking-section-heading">
          <div>
            <h2>Banking operations</h2>
            <p>Open a workspace to manage banking activities.</p>
          </div>
        </div>

        <div className="banking-shortcuts-grid">
          {shortcuts.map((item) => {
            const Icon = item.icon;

            return (
              <Link
                to={item.path}
                className="banking-shortcut-card"
                key={item.title}
              >
                <div className="banking-shortcut-icon">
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

      <section className="banking-recent-section">
        <div className="banking-section-heading">
          <div>
            <h2>Recent bank statements</h2>
            <p>Latest statements recorded in this company.</p>
          </div>
          <Link to="/banking/statements">View all</Link>
        </div>

        {loading ? (
          <div className="banking-empty">
            <RefreshCw size={19} className="banking-spin" />
            Loading statements...
          </div>
        ) : statements.length === 0 ? (
          <div className="banking-empty">
            No bank statements have been recorded yet.
          </div>
        ) : (
          <div className="banking-table-wrapper">
            <table className="banking-table">
              <thead>
                <tr>
                  <th>Reference</th>
                  <th>Bank account</th>
                  <th>Period ending</th>
                  <th>Closing balance</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {statements.slice(0, 8).map((statement) => {
                  const bankAccount = statement.bank_account;
                  const accountName =
                    typeof bankAccount === "object"
                      ? bankAccount?.name || bankAccount?.bank_name || "Bank account"
                      : bankAccount || "—";

                  return (
                    <tr key={statement.id}>
                      <td>{statement.statement_reference || "—"}</td>
                      <td>{accountName}</td>
                      <td>{statement.end_date || "—"}</td>
                      <td>{money(statement.closing_balance)}</td>
                      <td>
                        <span
                          className={`banking-status status-${(
                            statement.status || "unknown"
                          ).toLowerCase()}`}
                        >
                          {statusText(statement.status)}
                        </span>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <footer className="banking-dashboard-footer">
        <span>Banking information is restricted by company permissions.</span>
        <span>WBMS Banking</span>
      </footer>
    </main>
  );
}
