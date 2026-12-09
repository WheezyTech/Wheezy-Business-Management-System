
import { useCallback, useEffect, useState, type FormEvent } from "react";
import {
  FileSpreadsheet,
  Upload,
  Plus,
  Search,
  RefreshCw,
  Trash2,
  Pencil,
  X,
  Landmark,
  CalendarDays,
  CheckCircle2,
  AlertCircle,
} from "lucide-react";

import {
  getBankStatements,
  createBankStatement,
  updateBankStatement,
  deleteBankStatement,
  importBankStatementCSV,
  type BankStatement,
  type BankStatementPayload,
} from "../../services/bankingApi";

import { getBankAccounts } from "../../services/bankingApi";
import BankStatementLinesViewer from "./BankStatementLinesViewer";
import "./BankStatementsPage.css";

interface BankAccountOption {
  id: string;
  name: string;
  bank_name?: string;
  is_active?: boolean;
}

interface Props {
  companyId: string;
}

interface StatementForm {
  bank_account_id: string;
  statement_reference: string;
  start_date: string;
  end_date: string;
  opening_balance: string;
  closing_balance: string;
}

const emptyForm: StatementForm = {
  bank_account_id: "",
  statement_reference: "",
  start_date: "",
  end_date: "",
  opening_balance: "",
  closing_balance: "",
};

function unwrapList<T>(data: unknown): T[] {
  if (Array.isArray(data)) return data as T[];

  if (
    data &&
    typeof data === "object" &&
    "results" in data &&
    Array.isArray((data as { results: unknown }).results)
  ) {
    return (data as { results: T[] }).results;
  }

  return [];
}

function getErrorMessage(error: unknown): string {
  const err = error as {
    response?: {
      data?: {
        detail?: string;
        error?: string;
        [key: string]: unknown;
      };
    };
    message?: string;
  };

  const data = err.response?.data;

  if (data?.detail) return data.detail;
  if (data?.error) return data.error;

  if (data) {
    return Object.entries(data)
      .map(([key, value]) => {
        const message = Array.isArray(value)
          ? value.join(", ")
          : String(value);
        return `${key}: ${message}`;
      })
      .join(" | ");
  }

  return err.message || "An unexpected error occurred.";
}

function accountId(statement: BankStatement): string {
  return typeof statement.bank_account === "string"
    ? statement.bank_account
    : statement.bank_account?.id || statement.bank_account_id || "";
}

function accountName(
  statement: BankStatement,
  accounts: BankAccountOption[]
): string {
  if (typeof statement.bank_account === "object") {
    return [
      statement.bank_account.bank_name,
      statement.bank_account.name,
    ]
      .filter(Boolean)
      .join(" - ");
  }

  const account = accounts.find(
    (item) => item.id === accountId(statement)
  );

  return account
    ? [account.bank_name, account.name].filter(Boolean).join(" - ")
    : "Bank account";
}

function money(value: string | number): string {
  return Number(value || 0).toLocaleString("en-KE", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  });
}

export default function BankStatementsPage({ companyId }: Props) {
  const [statements, setStatements] = useState<BankStatement[]>([]);
  const [accounts, setAccounts] = useState<BankAccountOption[]>([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [uploading, setUploading] = useState(false);

  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("ALL");

  const [showForm, setShowForm] = useState(false);
  const [editing, setEditing] = useState<BankStatement | null>(null);
  const [form, setForm] = useState<StatementForm>(emptyForm);

  const [selectedForImport, setSelectedForImport] =
    useState<BankStatement | null>(null);
  const [viewingStatement, setViewingStatement] =
    useState<BankStatement | null>(null);
  const [csvFile, setCsvFile] = useState<File | null>(null);

  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");

  const loadData = useCallback(async () => {
    if (!companyId) return;

    setLoading(true);
    setError("");

    try {
      const [statementData, accountData] = await Promise.all([
        getBankStatements(companyId),
        getBankAccounts(companyId),
      ]);

      setStatements(unwrapList<BankStatement>(statementData));
      setAccounts(unwrapList<BankAccountOption>(accountData));
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [companyId]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const openCreateForm = () => {
    setEditing(null);
    setForm({
      ...emptyForm,
      bank_account_id: accounts[0]?.id || "",
    });
    setShowForm(true);
    setError("");
    setNotice("");
  };

  const openEditForm = (statement: BankStatement) => {
    if (statement.status !== "DRAFT") return;

    setEditing(statement);
    setForm({
      bank_account_id: accountId(statement),
      statement_reference: statement.statement_reference,
      start_date: statement.start_date,
      end_date: statement.end_date,
      opening_balance: String(statement.opening_balance),
      closing_balance: String(statement.closing_balance),
    });
    setShowForm(true);
    setError("");
    setNotice("");
  };

  const handleSave = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setSaving(true);
    setError("");
    setNotice("");

    const payload: BankStatementPayload = {
      bank_account_id: form.bank_account_id,
      statement_reference: form.statement_reference.trim(),
      start_date: form.start_date,
      end_date: form.end_date,
      opening_balance: Number(form.opening_balance),
      closing_balance: Number(form.closing_balance),
    };

    if (
      !payload.bank_account_id ||
      !payload.statement_reference ||
      !payload.start_date ||
      !payload.end_date ||
      !Number.isFinite(payload.opening_balance) ||
      !Number.isFinite(payload.closing_balance)
    ) {
      setError("Please complete all statement fields.");
      setSaving(false);
      return;
    }

    if (payload.end_date < payload.start_date) {
      setError("The statement end date cannot be before its start date.");
      setSaving(false);
      return;
    }

    try {
      if (editing) {
        await updateBankStatement(editing.id, payload);
        setNotice("Bank statement updated.");
      } else {
        await createBankStatement(payload);
        setNotice("Bank statement created.");
      }

      setShowForm(false);
      setEditing(null);
      setForm(emptyForm);
      await loadData();
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async (statement: BankStatement) => {
    if (statement.status !== "DRAFT") return;

    const confirmed = window.confirm(
      `Delete statement ${statement.statement_reference}?`
    );

    if (!confirmed) return;

    setError("");
    setNotice("");

    try {
      await deleteBankStatement(statement.id);
      setNotice("Bank statement deleted.");
      await loadData();
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  const handleImport = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();

    if (!selectedForImport || !csvFile) {
      setError("Select a CSV file before importing.");
      return;
    }

    if (!csvFile.name.toLowerCase().endsWith(".csv")) {
      setError("Please select a .csv file.");
      return;
    }

    setUploading(true);
    setError("");
    setNotice("");

    try {
      const result = await importBankStatementCSV(
        selectedForImport.id,
        csvFile
      );

      const importedCount =
        result?.imported_count ?? result?.created_count;

      setNotice(
        typeof importedCount === "number"
          ? `CSV imported successfully. ${importedCount} transaction lines added.`
          : "CSV imported successfully."
      );

      setSelectedForImport(null);
      setCsvFile(null);
      await loadData();
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setUploading(false);
    }
  };

  const filteredStatements = statements.filter((statement) => {
    const searchText = [
      statement.statement_reference,
      accountName(statement, accounts),
      statement.status,
    ]
      .join(" ")
      .toLowerCase();

    const matchesSearch = searchText.includes(search.toLowerCase());
    const matchesStatus =
      statusFilter === "ALL" || statement.status === statusFilter;

    return matchesSearch && matchesStatus;
  });

  const draftCount = statements.filter(
    (item) => item.status === "DRAFT"
  ).length;

  const reconciledCount = statements.filter(
    (item) => item.status === "RECONCILED"
  ).length;

  return (
    <div className="bank-statements-page">
      <div className="bs-page-header">
        <div>
          <div className="bs-eyebrow">BANKING MANAGEMENT</div>
          <h1>Bank Statements</h1>
          <p>
            Record bank statement periods and import transaction records.
          </p>
        </div>

        <div className="bs-header-actions">
          <button
            className="bs-btn bs-btn-secondary"
            onClick={() => void loadData()}
            disabled={loading}
          >
            <RefreshCw size={17} />
            Refresh
          </button>

          <button
            className="bs-btn bs-btn-primary"
            onClick={openCreateForm}
            disabled={accounts.length === 0}
          >
            <Plus size={18} />
            New Statement
          </button>
        </div>
      </div>

      {error && (
        <div className="bs-alert bs-alert-error">
          <AlertCircle size={18} />
          <span>{error}</span>
          <button onClick={() => setError("")} aria-label="Dismiss error">
            <X size={16} />
          </button>
        </div>
      )}

      {notice && (
        <div className="bs-alert bs-alert-success">
          <CheckCircle2 size={18} />
          <span>{notice}</span>
          <button onClick={() => setNotice("")} aria-label="Dismiss notice">
            <X size={16} />
          </button>
        </div>
      )}

      <div className="bs-summary-grid">
        <div className="bs-summary-card">
          <div className="bs-summary-icon"><FileSpreadsheet /></div>
          <div>
            <span>Total Statements</span>
            <strong>{statements.length}</strong>
          </div>
        </div>

        <div className="bs-summary-card">
          <div className="bs-summary-icon"><CalendarDays /></div>
          <div>
            <span>Draft Statements</span>
            <strong>{draftCount}</strong>
          </div>
        </div>

        <div className="bs-summary-card">
          <div className="bs-summary-icon"><CheckCircle2 /></div>
          <div>
            <span>Reconciled</span>
            <strong>{reconciledCount}</strong>
          </div>
        </div>

        <div className="bs-summary-card">
          <div className="bs-summary-icon"><Landmark /></div>
          <div>
            <span>Active Bank Accounts</span>
            <strong>
              {accounts.filter((item) => item.is_active !== false).length}
            </strong>
          </div>
        </div>
      </div>

      <div className="bs-toolbar">
        <div className="bs-search">
          <Search size={18} />
          <input
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            placeholder="Search reference or bank account..."
          />
        </div>

        <select
          value={statusFilter}
          onChange={(event) => setStatusFilter(event.target.value)}
        >
          <option value="ALL">All statuses</option>
          <option value="DRAFT">Draft</option>
          <option value="RECONCILED">Reconciled</option>
          <option value="VOID">Void</option>
        </select>
      </div>

      <div className="bs-table-card">
        <div className="bs-table-heading">
          <div>
            <h2>Statement Register</h2>
            <p>Bank statements recorded in this company.</p>
          </div>
          <span>{filteredStatements.length} records</span>
        </div>

        {loading ? (
          <div className="bs-empty">Loading bank statements...</div>
        ) : filteredStatements.length === 0 ? (
          <div className="bs-empty">
            <FileSpreadsheet size={34} />
            <strong>No bank statements found</strong>
            <span>Create a statement to get started.</span>
          </div>
        ) : (
          <div className="bs-table-wrap">
            <table className="bs-table">
              <thead>
                <tr>
                  <th>Reference</th>
                  <th>Bank Account</th>
                  <th>Period</th>
                  <th>Opening Balance</th>
                  <th>Closing Balance</th>
                  <th>Status</th>
                  <th>Actions</th>
                </tr>
              </thead>

              <tbody>
                {filteredStatements.map((statement) => (
                  <tr key={statement.id}>
                    <td>
                      <strong>{statement.statement_reference}</strong>
                      {statement.source_file_name && (
                        <small>{statement.source_file_name}</small>
                      )}
                    </td>
                    <td>{accountName(statement, accounts)}</td>
                    <td>
                      {statement.start_date} – {statement.end_date}
                    </td>
                    <td>KSh {money(statement.opening_balance)}</td>
                    <td>KSh {money(statement.closing_balance)}</td>
                    <td>
                      <span
                        className={`bs-status bs-status-${statement.status.toLowerCase()}`}
                      >
                        {statement.status}
                      </span>
                    </td>
                    <td>
                      <div className="bs-row-actions">
                        <button
                          type="button"
                          title="View transactions"
                          onClick={() => setViewingStatement(statement)}
                        >
                          <FileSpreadsheet size={17} />
                        </button>
                        {statement.status === "DRAFT" && (
                          <>
                            <button
                              title="Import CSV"
                              onClick={() => {
                                setSelectedForImport(statement);
                                setCsvFile(null);
                                setError("");
                              }}
                            >
                              <Upload size={17} />
                            </button>
                            <button
                              title="Edit statement"
                              onClick={() => openEditForm(statement)}
                            >
                              <Pencil size={17} />
                            </button>
                            <button
                              title="Delete statement"
                              onClick={() => void handleDelete(statement)}
                              className="bs-delete-action"
                            >
                              <Trash2 size={17} />
                            </button>
                          </>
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

      {accounts.length === 0 && !loading && (
        <div className="bs-alert bs-alert-warning">
          You need to create an active bank account before recording a statement.
        </div>
      )}

      {showForm && (
        <div className="bs-modal-backdrop">
          <div className="bs-modal">
            <div className="bs-modal-header">
              <div>
                <h2>{editing ? "Edit Statement" : "New Bank Statement"}</h2>
                <p>Enter the details shown on the bank statement.</p>
              </div>
              <button onClick={() => setShowForm(false)} aria-label="Close">
                <X />
              </button>
            </div>

            <form onSubmit={handleSave}>
              <label>
                Bank Account
                <select
                  required
                  value={form.bank_account_id}
                  onChange={(event) =>
                    setForm({ ...form, bank_account_id: event.target.value })
                  }
                >
                  <option value="">Select bank account</option>
                  {accounts
                    .filter((item) => item.is_active !== false)
                    .map((account) => (
                      <option key={account.id} value={account.id}>
                        {[account.bank_name, account.name]
                          .filter(Boolean)
                          .join(" - ")}
                      </option>
                    ))}
                </select>
              </label>

              <label>
                Statement Reference
                <input
                  required
                  value={form.statement_reference}
                  onChange={(event) =>
                    setForm({
                      ...form,
                      statement_reference: event.target.value,
                    })
                  }
                  placeholder="e.g. STMT-2026-12"
                />
              </label>

              <div className="bs-form-grid">
                <label>
                  Start Date
                  <input
                    type="date"
                    required
                    value={form.start_date}
                    onChange={(event) =>
                      setForm({ ...form, start_date: event.target.value })
                    }
                  />
                </label>

                <label>
                  End Date
                  <input
                    type="date"
                    required
                    value={form.end_date}
                    min={form.start_date || undefined}
                    onChange={(event) =>
                      setForm({ ...form, end_date: event.target.value })
                    }
                  />
                </label>

                <label>
                  Opening Balance
                  <input
                    type="number"
                    step="0.01"
                    min="0"
                    required
                    value={form.opening_balance}
                    onChange={(event) =>
                      setForm({
                        ...form,
                        opening_balance: event.target.value,
                      })
                    }
                  />
                </label>

                <label>
                  Closing Balance
                  <input
                    type="number"
                    step="0.01"
                    min="0"
                    required
                    value={form.closing_balance}
                    onChange={(event) =>
                      setForm({
                        ...form,
                        closing_balance: event.target.value,
                      })
                    }
                  />
                </label>
              </div>

              <div className="bs-modal-actions">
                <button
                  type="button"
                  className="bs-btn bs-btn-secondary"
                  onClick={() => setShowForm(false)}
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="bs-btn bs-btn-primary"
                  disabled={saving}
                >
                  {saving ? "Saving..." : editing ? "Save Changes" : "Create Statement"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {selectedForImport && (
        <div className="bs-modal-backdrop">
          <div className="bs-modal">
            <div className="bs-modal-header">
              <div>
                <h2>Import Statement CSV</h2>
                <p>{selectedForImport.statement_reference}</p>
              </div>
              <button
                onClick={() => {
                  setSelectedForImport(null);
                  setCsvFile(null);
                }}
                aria-label="Close"
              >
                <X />
              </button>
            </div>

            <div className="bs-import-info">
              <strong>CSV format required</strong>
              <p>
                Your file must contain transaction dates, descriptions,
                references, debit and credit amounts, and running balances.
              </p>
              <code>
                transaction_date,description,reference,debit,credit,running_balance
              </code>
              <small>
                Optional column: value_date. Use one amount per row:
                either debit or credit, not both.
              </small>
            </div>

            <form onSubmit={handleImport}>
              <label className="bs-file-picker">
                <Upload size={25} />
                <strong>
                  {csvFile ? csvFile.name : "Choose CSV file"}
                </strong>
                <span>CSV files only · Maximum 5 MB</span>
                <input
                  type="file"
                  accept=".csv,text/csv"
                  onChange={(event) =>
                    setCsvFile(event.target.files?.[0] || null)
                  }
                />
              </label>

              <div className="bs-modal-actions">
                <button
                  type="button"
                  className="bs-btn bs-btn-secondary"
                  onClick={() => {
                    setSelectedForImport(null);
                    setCsvFile(null);
                  }}
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="bs-btn bs-btn-primary"
                  disabled={uploading || !csvFile}
                >
                  {uploading ? "Importing..." : "Import Transactions"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {viewingStatement && (
        <BankStatementLinesViewer
          statementId={viewingStatement.id}
          statementReference={viewingStatement.statement_reference}
          onClose={() => setViewingStatement(null)}
        />
      )}
    </div>
  );
}
