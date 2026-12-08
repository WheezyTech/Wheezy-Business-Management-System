
import type { FormEvent } from "react";
import { useEffect, useState } from "react";
import {
  RefreshCw,
  Plus,
  Trash2,
  CheckCircle,
  AlertCircle,
  Landmark,
} from "lucide-react";
import BankTransactionMatching from "./BankTransactionMatching";

import {
  bankingApi,
  type BankStatement,
  type BankReconciliation,
  type ReconciliationAdjustment,
} from "../../services/bankingApi";

import "./BankReconciliationPage.css";

type AdjustmentType =
  | "DEPOSIT_IN_TRANSIT"
  | "OUTSTANDING_PAYMENT"
  | "BANK_CHARGE"
  | "BANK_INTEREST";

export default function BankReconciliationPage() {
  const [statements, setStatements] = useState<BankStatement[]>([]);
  const [reconciliations, setReconciliations] = useState<BankReconciliation[]>([]);
  const [selectedId, setSelectedId] = useState("");
  const [adjustments, setAdjustments] = useState<ReconciliationAdjustment[]>([]);

  const [adjustmentType, setAdjustmentType] =
    useState<AdjustmentType>("DEPOSIT_IN_TRANSIT");
  const [description, setDescription] = useState("");
  const [amount, setAmount] = useState("");
  const [journalLineId, setJournalLineId] = useState("");
  const [counterAccountId, setCounterAccountId] = useState("");

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  const selected = reconciliations.find((item) => item.id === selectedId);

  const money = (value: string | number) =>
    new Intl.NumberFormat("en-KE", {
      style: "currency",
      currency: "KES",
    }).format(Number(value || 0));

  const loadData = async () => {
    setLoading(true);
    setError("");

    try {
      const [statementData, reconciliationData] = await Promise.all([
        bankingApi.getStatements(),
        bankingApi.getReconciliations(),
      ]);

      setStatements(statementData);
      setReconciliations(reconciliationData);

      if (
        selectedId &&
        !reconciliationData.some((item) => item.id === selectedId)
      ) {
        setSelectedId("");
        setAdjustments([]);
      }
    } catch (err: any) {
      setError(
        err.response?.data?.detail ||
        "Unable to load banking reconciliation data."
      );
    } finally {
      setLoading(false);
    }
  };

  const loadAdjustments = async (id: string) => {
    try {
      const data = await bankingApi.getAdjustments(id);
      setAdjustments(data);
    } catch (err: any) {
      setError(
        err.response?.data?.detail ||
        "Unable to load reconciliation adjustments."
      );
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  useEffect(() => {
    if (selectedId) {
      loadAdjustments(selectedId);
    } else {
      setAdjustments([]);
    }
  }, [selectedId]);

  const createReconciliation = async (statementId: string) => {
    setSaving(true);
    setError("");
    setMessage("");

    try {
      const result = await bankingApi.createReconciliation(statementId);
      await loadData();

      if (result?.id) {
        setSelectedId(result.id);
      }

      setMessage("Reconciliation created.");
    } catch (err: any) {
      setError(
        err.response?.data?.detail ||
        "Could not create reconciliation."
      );
    } finally {
      setSaving(false);
    }
  };

  const addAdjustment = async (event: FormEvent) => {
    event.preventDefault();

    if (!selected) return;

    setSaving(true);
    setError("");
    setMessage("");

    try {
      const payload: {
        adjustment_type: string;
        description: string;
        amount: string;
        journal_line_id?: string;
        counter_account_id?: string;
      } = {
        adjustment_type: adjustmentType,
        description,
        amount,
      };

      if (
        adjustmentType === "DEPOSIT_IN_TRANSIT" ||
        adjustmentType === "OUTSTANDING_PAYMENT"
      ) {
        payload.journal_line_id = journalLineId;
      } else {
        payload.counter_account_id = counterAccountId;
      }

      await bankingApi.createAdjustment(selected.id, payload);

      setDescription("");
      setAmount("");
      setJournalLineId("");
      setCounterAccountId("");

      await loadAdjustments(selected.id);
      await loadData();

      setMessage("Adjustment recorded successfully.");
    } catch (err: any) {
      const data = err.response?.data;
      setError(
        typeof data === "string"
          ? data
          : data?.detail ||
            JSON.stringify(data) ||
            "Could not record adjustment."
      );
    } finally {
      setSaving(false);
    }
  };

  const removeAdjustment = async (id: string) => {
    if (!window.confirm("Remove this adjustment?")) return;

    setSaving(true);
    setError("");

    try {
      await bankingApi.deleteAdjustment(id);
      await loadAdjustments(selectedId);
      await loadData();
      setMessage("Adjustment removed.");
    } catch (err: any) {
      setError(
        err.response?.data?.detail ||
        "Unable to remove this adjustment."
      );
    } finally {
      setSaving(false);
    }
  };

  const recalculate = async () => {
    if (!selected) return;

    setSaving(true);
    setError("");

    try {
      await bankingApi.recalculate(selected.id);
      await loadData();
      setMessage("Balances recalculated.");
    } catch (err: any) {
      setError(
        err.response?.data?.detail ||
        "Unable to recalculate balances."
      );
    } finally {
      setSaving(false);
    }
  };

  const completeReconciliation = async () => {
    if (!selected) return;

    if (
      !window.confirm(
        "Complete this reconciliation? Completed reconciliations should not be edited."
      )
    ) {
      return;
    }

    setSaving(true);
    setError("");

    try {
      await bankingApi.complete(selected.id);
      await loadData();
      setMessage("Reconciliation completed.");
    } catch (err: any) {
      setError(
        err.response?.data?.detail ||
        "Reconciliation could not be completed. Check unmatched transactions and the difference."
      );
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return <div className="banking-loading">Loading banking data...</div>;
  }

  return (
    <div className="bank-reconciliation-page">
      <header className="banking-page-header">
        <div>
          <h1>Bank Reconciliation</h1>
          <p>Compare bank statements with your accounting ledger.</p>
        </div>

        <button className="banking-button secondary" onClick={loadData}>
          <RefreshCw size={16} /> Refresh
        </button>
      </header>

      {error && (
        <div className="banking-alert error">
          <AlertCircle size={18} /> {error}
        </div>
      )}

      {message && (
        <div className="banking-alert success">
          <CheckCircle size={18} /> {message}
        </div>
      )}

      <section className="banking-panel">
        <h2><Landmark size={19} /> Available bank statements</h2>

        {statements.length === 0 ? (
          <p>No bank statements are available.</p>
        ) : (
          <div className="banking-table-wrap">
            <table className="banking-table">
              <thead>
                <tr>
                  <th>Statement reference</th>
                  <th>Start date</th>
                  <th>End date</th>
                  <th>Status</th>
                  <th>Action</th>
                </tr>
              </thead>

              <tbody>
                {statements.map((statement) => (
                  <tr key={statement.id}>
                    <td>{statement.statement_reference}</td>
                    <td>{statement.start_date}</td>
                    <td>{statement.end_date}</td>
                    <td>{statement.status}</td>
                    <td>
                      <button
                        className="banking-button primary"
                        disabled={
                          saving ||
                          statement.status !== "DRAFT" ||
                          reconciliations.some(
                            (item) =>
                              item.statement === statement.id ||
                              item.statement_reference ===
                                statement.statement_reference
                          )
                        }
                        onClick={() =>
                          createReconciliation(statement.id)
                        }
                      >
                        Create reconciliation
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <section className="banking-panel">
        <h2>Existing reconciliations</h2>

        <select
          className="banking-input"
          value={selectedId}
          onChange={(event) => setSelectedId(event.target.value)}
        >
          <option value="">Select a reconciliation</option>
          {reconciliations.map((item) => (
            <option key={item.id} value={item.id}>
              {item.statement_reference || item.statement || item.id}
              {" — "}
              {item.status}
            </option>
          ))}
        </select>
      </section>

      {selected && (
        <>
          <section className="banking-panel">
            <div className="banking-section-heading">
              <h2>Balance comparison</h2>
              <span className={`banking-status ${selected.status.toLowerCase()}`}>
                {selected.status}
              </span>
            </div>

            <div className="banking-balance-grid">
              <div className="banking-balance-card">
                <span>Original statement balance</span>
                <strong>{money(selected.statement_balance)}</strong>
              </div>

              <div className="banking-balance-card">
                <span>Book balance</span>
                <strong>{money(selected.book_balance)}</strong>
              </div>

              <div className="banking-balance-card">
                <span>Adjusted statement balance</span>
                <strong>{money(selected.adjusted_statement_balance)}</strong>
              </div>

              <div className="banking-balance-card">
                <span>Adjusted book balance</span>
                <strong>{money(selected.adjusted_book_balance)}</strong>
              </div>

              <div className="banking-balance-card difference">
                <span>Remaining difference</span>
                <strong>{money(selected.difference)}</strong>
              </div>
            </div>

            <div className="banking-actions">
              <button
                className="banking-button secondary"
                disabled={saving || selected.status !== "DRAFT"}
                onClick={recalculate}
              >
                <RefreshCw size={16} /> Recalculate
              </button>

              <button
                className="banking-button primary"
                disabled={
                  saving ||
                  selected.status !== "DRAFT" ||
                  Number(selected.difference) !== 0
                }
                onClick={completeReconciliation}
              >
                <CheckCircle size={16} /> Complete reconciliation
              </button>
            </div>
          </section>

          {selected.statement && (
            <BankTransactionMatching
              statementId={selected.statement}
              readOnly={selected.status !== "DRAFT"}
            />
          )}

          <section className="banking-panel">
            <h2>Reconciliation adjustments</h2>

            {adjustments.length === 0 ? (
              <p>No adjustments have been recorded.</p>
            ) : (
              <div className="banking-table-wrap">
                <table className="banking-table">
                  <thead>
                    <tr>
                      <th>Type</th>
                      <th>Description</th>
                      <th>Amount</th>
                      <th>Journal reference</th>
                      <th>Action</th>
                    </tr>
                  </thead>
                  <tbody>
                    {adjustments.map((item) => (
                      <tr key={item.id}>
                        <td>{item.adjustment_type_display || item.adjustment_type}</td>
                        <td>{item.description}</td>
                        <td>{money(item.amount)}</td>
                        <td>
                          {item.journal_entry_number ||
                            item.journal_line_description ||
                            "—"}
                        </td>
                        <td>
                          {selected.status === "DRAFT" && (
                            <button
                              className="banking-icon-button"
                              title="Remove adjustment"
                              onClick={() => removeAdjustment(item.id)}
                              disabled={saving}
                            >
                              <Trash2 size={16} />
                            </button>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>

          {selected.status === "DRAFT" && (
            <section className="banking-panel">
              <h2>Add adjustment</h2>

              <form className="banking-form" onSubmit={addAdjustment}>
                <label>
                  Adjustment type
                  <select
                    className="banking-input"
                    value={adjustmentType}
                    onChange={(event) =>
                      setAdjustmentType(event.target.value as AdjustmentType)
                    }
                  >
                    <option value="DEPOSIT_IN_TRANSIT">Deposit in transit</option>
                    <option value="OUTSTANDING_PAYMENT">Outstanding payment</option>
                    <option value="BANK_CHARGE">Bank charge</option>
                    <option value="BANK_INTEREST">Bank interest</option>
                  </select>
                </label>

                <label>
                  Description
                  <input
                    className="banking-input"
                    value={description}
                    onChange={(event) => setDescription(event.target.value)}
                    required
                    maxLength={255}
                  />
                </label>

                <label>
                  Amount (KES)
                  <input
                    className="banking-input"
                    type="number"
                    min="0.01"
                    step="0.01"
                    value={amount}
                    onChange={(event) => setAmount(event.target.value)}
                    required
                  />
                </label>

                {(
                  adjustmentType === "DEPOSIT_IN_TRANSIT" ||
                  adjustmentType === "OUTSTANDING_PAYMENT"
                ) ? (
                  <label>
                    Posted bank ledger journal-line UUID
                    <input
                      className="banking-input"
                      value={journalLineId}
                      onChange={(event) =>
                        setJournalLineId(event.target.value)
                      }
                      placeholder="Enter the journal line UUID"
                      required
                    />
                  </label>
                ) : (
                  <label>
                    {adjustmentType === "BANK_CHARGE"
                      ? "Expense account UUID"
                      : "Income account UUID"}
                    <input
                      className="banking-input"
                      value={counterAccountId}
                      onChange={(event) =>
                        setCounterAccountId(event.target.value)
                      }
                      placeholder="Enter the account UUID"
                      required
                    />
                  </label>
                )}

                <button
                  className="banking-button primary"
                  type="submit"
                  disabled={saving}
                >
                  <Plus size={16} />
                  {saving ? "Saving..." : "Add adjustment"}
                </button>
              </form>
            </section>
          )}
        </>
      )}
    </div>
  );
}
