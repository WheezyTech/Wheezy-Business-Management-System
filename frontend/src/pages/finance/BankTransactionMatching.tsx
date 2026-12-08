
import { useEffect, useState } from "react";
import {
  RefreshCw,
  Link2,
  Unlink,
  Search,
  CheckCircle,
} from "lucide-react";

import {
  bankingApi,
  type BankStatementLine,
  type BankMatchingCandidate,
} from "../../services/bankingApi";

interface Props {
  statementId: string;
  readOnly?: boolean;
}

export default function BankTransactionMatching({
  statementId,
  readOnly = false,
}: Props) {
  const [lines, setLines] = useState<BankStatementLine[]>([]);
  const [selectedLine, setSelectedLine] = useState<BankStatementLine | null>(null);
  const [candidates, setCandidates] = useState<BankMatchingCandidate[]>([]);
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  const money = (value: string | number) =>
    new Intl.NumberFormat("en-KE", {
      style: "currency",
      currency: "KES",
    }).format(Number(value || 0));

  const loadLines = async () => {
    setLoading(true);
    setError("");

    try {
      const result = await bankingApi.getStatementLines(statementId);
      setLines(result);

      if (selectedLine) {
        const updated = result.find((line) => line.id === selectedLine.id);
        setSelectedLine(updated || null);
      }
    } catch (err: any) {
      setError(
        err.response?.data?.detail ||
        "Unable to load bank statement transactions."
      );
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    setSelectedLine(null);
    setCandidates([]);
    loadLines();
  }, [statementId]);

  const selectLine = async (line: BankStatementLine) => {
    setSelectedLine(line);
    setCandidates([]);
    setSearch("");
    setError("");
    setMessage("");

    if (line.is_matched) return;

    setLoading(true);

    try {
      const result = await bankingApi.getMatchingCandidates(line.id);
      setCandidates(result);
    } catch (err: any) {
      setError(
        err.response?.data?.detail ||
        "Unable to load matching ledger transactions."
      );
    } finally {
      setLoading(false);
    }
  };

  const match = async (candidate: BankMatchingCandidate) => {
    if (!selectedLine) return;

    setSaving(true);
    setError("");
    setMessage("");

    try {
      await bankingApi.matchStatementLine(
        selectedLine.id,
        candidate.id
      );

      setMessage("Bank transaction matched successfully.");
      setSelectedLine(null);
      setCandidates([]);
      await loadLines();
    } catch (err: any) {
      setError(
        err.response?.data?.detail ||
        "Unable to match this transaction."
      );
    } finally {
      setSaving(false);
    }
  };

  const unmatch = async (line: BankStatementLine) => {
    if (
      !window.confirm(
        "Remove this transaction match? The accounting journal will remain posted."
      )
    ) {
      return;
    }

    setSaving(true);
    setError("");

    try {
      await bankingApi.unmatchStatementLine(line.id);
      setMessage("Transaction unmatched.");
      setSelectedLine(null);
      setCandidates([]);
      await loadLines();
    } catch (err: any) {
      setError(
        err.response?.data?.detail ||
        "Unable to unmatch this transaction."
      );
    } finally {
      setSaving(false);
    }
  };

  const filteredCandidates = candidates.filter((candidate) => {
    const value = [
      candidate.entry_number,
      candidate.reference || "",
      candidate.description,
      candidate.entry_date,
    ].join(" ").toLowerCase();

    return value.includes(search.toLowerCase());
  });

  const matchedCount = lines.filter((line) => line.is_matched).length;
  const unmatchedCount = lines.length - matchedCount;

  return (
    <section className="banking-panel">
      <div className="banking-section-heading">
        <div>
          <h2>Transaction matching</h2>
          <p>Match statement transactions against posted bank ledger entries.</p>
        </div>

        <button
          className="banking-button secondary"
          onClick={loadLines}
          disabled={loading || saving}
        >
          <RefreshCw size={16} /> Refresh
        </button>
      </div>

      {error && <div className="banking-alert error">{error}</div>}
      {message && <div className="banking-alert success">{message}</div>}

      <div className="banking-balance-grid">
        <div className="banking-balance-card">
          <span>Total statement transactions</span>
          <strong>{lines.length}</strong>
        </div>
        <div className="banking-balance-card">
          <span>Matched</span>
          <strong>{matchedCount}</strong>
        </div>
        <div className="banking-balance-card">
          <span>Unmatched</span>
          <strong>{unmatchedCount}</strong>
        </div>
      </div>

      <div className="banking-matching-layout">
        <div>
          <h3>Bank statement transactions</h3>

          {loading && lines.length === 0 ? (
            <p>Loading transactions...</p>
          ) : (
            <div className="banking-table-wrap">
              <table className="banking-table">
                <thead>
                  <tr>
                    <th>Date</th>
                    <th>Description</th>
                    <th>Type</th>
                    <th>Amount</th>
                    <th>Status</th>
                    <th>Action</th>
                  </tr>
                </thead>
                <tbody>
                  {lines.map((line) => (
                    <tr
                      key={line.id}
                      className={
                        selectedLine?.id === line.id
                          ? "banking-selected-row"
                          : ""
                      }
                    >
                      <td>{line.transaction_date}</td>
                      <td>{line.description}</td>
                      <td>{line.transaction_type}</td>
                      <td>{money(line.amount)}</td>
                      <td>
                        {line.is_matched ? (
                          <span className="banking-match-status matched">
                            Matched
                          </span>
                        ) : (
                          <span className="banking-match-status unmatched">
                            Unmatched
                          </span>
                        )}
                      </td>
                      <td>
                        {line.is_matched ? (
                          !readOnly && (
                            <button
                              className="banking-button secondary"
                              disabled={saving}
                              onClick={() => unmatch(line)}
                            >
                              <Unlink size={15} /> Unmatch
                            </button>
                          )
                        ) : (
                          <button
                            className="banking-button primary"
                            disabled={saving || readOnly}
                            onClick={() => selectLine(line)}
                          >
                            <Link2 size={15} /> Find match
                          </button>
                        )}
                      </td>
                    </tr>
                  ))}
                  {lines.length === 0 && (
                    <tr>
                      <td colSpan={6}>No statement transactions found.</td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          )}
        </div>

        {selectedLine && !selectedLine.is_matched && (
          <div className="banking-candidate-panel">
            <h3>Matching ledger transactions</h3>

            <p>
              Selected statement transaction:
              <strong> {selectedLine.description}</strong>
            </p>

            <p>
              {selectedLine.transaction_type} · {money(selectedLine.amount)}
            </p>

            <div className="banking-search">
              <Search size={17} />
              <input
                className="banking-input"
                placeholder="Search reference, description or date"
                value={search}
                onChange={(event) => setSearch(event.target.value)}
              />
            </div>

            {loading ? (
              <p>Finding matching entries...</p>
            ) : filteredCandidates.length === 0 ? (
              <p>No eligible matching ledger transactions found.</p>
            ) : (
              <div className="banking-candidate-list">
                {filteredCandidates.map((candidate) => (
                  <div className="banking-candidate" key={candidate.id}>
                    <div>
                      <strong>{candidate.entry_number}</strong>
                      <p>{candidate.description}</p>
                      <small>
                        {candidate.entry_date}
                        {candidate.reference
                          ? ` · ${candidate.reference}`
                          : ""}
                      </small>
                      <p>
                        Debit: {money(candidate.debit)}
                        {" · "}
                        Credit: {money(candidate.credit)}
                      </p>
                    </div>

                    <button
                      className="banking-button primary"
                      disabled={saving || readOnly}
                      onClick={() => match(candidate)}
                    >
                      <CheckCircle size={15} /> Match
                    </button>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </div>
    </section>
  );
}
