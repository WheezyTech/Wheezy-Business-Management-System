
import { useCallback, useEffect, useState } from "react";
import {
  X,
  RefreshCw,
  Search,
  ArrowDownLeft,
  ArrowUpRight,
  CheckCircle2,
  Clock3,
  FileSpreadsheet,
} from "lucide-react";

import {
  getBankStatementLines,
  type BankStatementLine,
} from "../../services/bankingApi";

interface Props {
  statementId: string;
  statementReference: string;
  onClose: () => void;
}

function unwrapLines(data: unknown): BankStatementLine[] {
  if (Array.isArray(data)) return data as BankStatementLine[];

  if (
    data &&
    typeof data === "object" &&
    "results" in data &&
    Array.isArray((data as { results: unknown }).results)
  ) {
    return (data as { results: BankStatementLine[] }).results;
  }

  return [];
}

function amount(value: string | number | null | undefined): number {
  return Number(value || 0);
}

function formatMoney(value: string | number | null | undefined): string {
  return amount(value).toLocaleString("en-KE", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  });
}

function errorMessage(error: unknown): string {
  const err = error as {
    response?: { data?: { detail?: string; [key: string]: unknown } };
    message?: string;
  };

  if (err.response?.data?.detail) {
    return err.response.data.detail;
  }

  if (err.response?.data) {
    return Object.entries(err.response.data)
      .map(([key, value]) => `${key}: ${String(value)}`)
      .join(" | ");
  }

  return err.message || "Unable to load statement transactions.";
}

export default function BankStatementLinesViewer({
  statementId,
  statementReference,
  onClose,
}: Props) {
  const [lines, setLines] = useState<BankStatementLine[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [search, setSearch] = useState("");
  const [matchFilter, setMatchFilter] = useState("ALL");

  const loadLines = useCallback(async () => {
    setLoading(true);
    setError("");

    try {
      const data = await getBankStatementLines(statementId);
      setLines(unwrapLines(data));
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [statementId]);

  useEffect(() => {
    void loadLines();
  }, [loadLines]);

  const filteredLines = lines.filter((line) => {
    const searchValue = [
      line.line_number,
      line.transaction_date,
      line.description,
      line.reference || "",
      line.transaction_type,
    ]
      .join(" ")
      .toLowerCase();

    const matchesSearch = searchValue.includes(search.toLowerCase());

    const matchesStatus =
      matchFilter === "ALL" ||
      (matchFilter === "MATCHED" && line.is_matched) ||
      (matchFilter === "UNMATCHED" && !line.is_matched);

    return matchesSearch && matchesStatus;
  });

  const totalCredits = lines
    .filter((line) => line.transaction_type === "CREDIT")
    .reduce((sum, line) => sum + amount(line.amount), 0);

  const totalDebits = lines
    .filter((line) => line.transaction_type === "DEBIT")
    .reduce((sum, line) => sum + amount(line.amount), 0);

  const matchedCount = lines.filter((line) => line.is_matched).length;
  const unmatchedCount = lines.length - matchedCount;

  return (
    <div className="bs-modal-backdrop" role="presentation">
      <section
        className="bs-lines-modal"
        role="dialog"
        aria-modal="true"
        aria-labelledby="bs-lines-title"
      >
        <header className="bs-lines-header">
          <div>
            <div className="bs-eyebrow">BANK STATEMENT TRANSACTIONS</div>
            <h2 id="bs-lines-title">{statementReference}</h2>
            <p>Imported bank transactions and matching status.</p>
          </div>

          <div className="bs-lines-header-actions">
            <button
              type="button"
              className="bs-btn bs-btn-secondary"
              onClick={() => void loadLines()}
              disabled={loading}
            >
              <RefreshCw size={16} />
              Refresh
            </button>
            <button
              type="button"
              className="bs-lines-close"
              onClick={onClose}
              aria-label="Close transaction viewer"
            >
              <X />
            </button>
          </div>
        </header>

        {error && <div className="bs-alert bs-alert-error">{error}</div>}

        <div className="bs-lines-summary">
          <div>
            <span>Transactions</span>
            <strong>{lines.length}</strong>
          </div>
          <div>
            <span>Total Credits</span>
            <strong>KSh {formatMoney(totalCredits)}</strong>
          </div>
          <div>
            <span>Total Debits</span>
            <strong>KSh {formatMoney(totalDebits)}</strong>
          </div>
          <div>
            <span>Matched</span>
            <strong>{matchedCount}</strong>
          </div>
          <div>
            <span>Unmatched</span>
            <strong>{unmatchedCount}</strong>
          </div>
        </div>

        <div className="bs-lines-toolbar">
          <div className="bs-search">
            <Search size={17} />
            <input
              value={search}
              onChange={(event) => setSearch(event.target.value)}
              placeholder="Search transactions..."
            />
          </div>

          <select
            value={matchFilter}
            onChange={(event) => setMatchFilter(event.target.value)}
          >
            <option value="ALL">All transactions</option>
            <option value="MATCHED">Matched</option>
            <option value="UNMATCHED">Unmatched</option>
          </select>
        </div>

        <div className="bs-lines-table-wrap">
          {loading ? (
            <div className="bs-empty">Loading statement transactions...</div>
          ) : filteredLines.length === 0 ? (
            <div className="bs-empty">
              <FileSpreadsheet size={32} />
              <strong>No transactions found</strong>
              <span>
                {lines.length === 0
                  ? "This statement has no imported transaction lines."
                  : "Try changing your search or filter."}
              </span>
            </div>
          ) : (
            <table className="bs-table bs-lines-table">
              <thead>
                <tr>
                  <th>Line</th>
                  <th>Transaction Date</th>
                  <th>Description</th>
                  <th>Reference</th>
                  <th>Type</th>
                  <th>Amount</th>
                  <th>Running Balance</th>
                  <th>Matching</th>
                </tr>
              </thead>
              <tbody>
                {filteredLines.map((line) => (
                  <tr key={line.id}>
                    <td>{line.line_number}</td>
                    <td>
                      {line.transaction_date}
                      {line.value_date && (
                        <small>Value: {line.value_date}</small>
                      )}
                    </td>
                    <td>{line.description}</td>
                    <td>{line.reference || "—"}</td>
                    <td>
                      <span
                        className={`bs-line-type bs-line-${line.transaction_type.toLowerCase()}`}
                      >
                        {line.transaction_type === "CREDIT" ? (
                          <ArrowDownLeft size={14} />
                        ) : (
                          <ArrowUpRight size={14} />
                        )}
                        {line.transaction_type}
                      </span>
                    </td>
                    <td className="bs-line-amount">
                      KSh {formatMoney(line.amount)}
                    </td>
                    <td>
                      {line.running_balance == null
                        ? "—"
                        : `KSh ${formatMoney(line.running_balance)}`}
                    </td>
                    <td>
                      {line.is_matched ? (
                        <span className="bs-line-matched">
                          <CheckCircle2 size={14} /> Matched
                        </span>
                      ) : (
                        <span className="bs-line-unmatched">
                          <Clock3 size={14} /> Unmatched
                        </span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>

        <footer className="bs-lines-footer">
          Showing {filteredLines.length} of {lines.length} transactions
          <button
            type="button"
            className="bs-btn bs-btn-secondary"
            onClick={onClose}
          >
            Close
          </button>
        </footer>
      </section>
    </div>
  );
}
