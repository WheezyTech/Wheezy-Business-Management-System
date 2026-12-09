
import { useCallback, useEffect, useState } from "react";
import type { FormEvent } from "react";
import {
  Building2,
  Edit,
  Plus,
  RefreshCw,
  Search,
  X,
} from "lucide-react";

import {
  createBankAccount,
  getBankAccounts,
  getFinanceLedgerAccounts,
  updateBankAccount,
  type BankAccountPayload,
  type BankAccountRecord,
  type FinanceLedgerAccount,
} from "../../services/bankingApi";

import "./BankAccountsPage.css";

interface Props {
  companyId: string;
}

const EMPTY_FORM: BankAccountPayload = {
  company: "",
  name: "",
  bank_name: "",
  branch_name: "",
  account_name: "",
  account_number_last4: "",
  account_reference: "",
  currency_code: "KES",
  ledger_account: "",
  opening_balance: "0.00",
  notes: "",
  is_active: true,
};

function money(value: unknown, currency = "KES") {
  const number = Number(value ?? 0);

  return `${currency} ${number.toLocaleString("en-KE", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  })}`;
}

function getErrorMessage(error: any): string {
  const data = error?.response?.data;

  if (typeof data?.detail === "string") return data.detail;
  if (typeof data?.error === "string") return data.error;

  if (data && typeof data === "object") {
    return Object.entries(data)
      .map(([field, messages]) => {
        const message = Array.isArray(messages)
          ? messages.join(", ")
          : String(messages);
        return `${field}: ${message}`;
      })
      .join(" | ");
  }

  return "The request could not be completed.";
}

export default function BankAccountsPage({ companyId }: Props) {
  const [accounts, setAccounts] = useState<BankAccountRecord[]>([]);
  const [ledgerAccounts, setLedgerAccounts] =
    useState<FinanceLedgerAccount[]>([]);
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [search, setSearch] = useState("");

  const [modalOpen, setModalOpen] = useState(false);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [form, setForm] = useState<BankAccountPayload>({ ...EMPTY_FORM });

  const loadData = useCallback(async () => {
    if (!companyId) {
      setError("Select a company before managing bank accounts.");
      return;
    }

    setLoading(true);
    setError("");

    try {
      const [bankData, ledgerData] = await Promise.all([
        getBankAccounts(companyId),
        getFinanceLedgerAccounts(companyId),
      ]);

      setAccounts(bankData);
      setLedgerAccounts(
        ledgerData.filter(
          (item) =>
            item.account_type === "ASSET" && item.is_active !== false
        )
      );
    } catch (err: any) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [companyId]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  function openCreateModal() {
    setEditingId(null);
    setForm({ ...EMPTY_FORM });
    setError("");
    setSuccess("");
    setModalOpen(true);
  }

  function openEditModal(account: BankAccountRecord) {
    const ledgerId = account.ledger_account || "";

    setEditingId(account.id);
    setForm({
      company: companyId,
      name: account.name || "",
      bank_name: account.bank_name || "",
      branch_name: account.branch_name || "",
      account_name: account.account_name || "",
      account_number_last4: account.account_number_last4 || "",
      account_reference: account.account_reference || "",
      currency_code: account.currency_code || "KES",
      ledger_account: ledgerId,
      opening_balance: String(account.opening_balance ?? "0.00"),
      notes: account.notes || "",
      is_active: account.is_active,
    });
    setError("");
    setSuccess("");
    setModalOpen(true);
  }

  function changeField<K extends keyof BankAccountPayload>(
    key: K,
    value: BankAccountPayload[K]
  ) {
    setForm((current) => ({ ...current, [key]: value }));
  }

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    setError("");
    setSuccess("");

    if (!companyId) {
      setError("A company must be selected.");
      return;
    }

    if (!/^\d{4}$/.test(form.account_number_last4)) {
      setError("Enter exactly the last four digits of the bank account.");
      return;
    }

    if (!form.ledger_account) {
      setError("Select the Finance ledger account for this bank account.");
      return;
    }

    if (!Number.isFinite(Number(form.opening_balance)) ||
        Number(form.opening_balance) < 0) {
      setError("Opening balance must be a valid non-negative amount.");
      return;
    }

    setSaving(true);

    try {
      const payload = {
        ...form,
        company: companyId,
        opening_balance: Number(form.opening_balance).toFixed(2),
      };

      if (editingId) {
        await updateBankAccount(editingId, payload);
        setSuccess("Bank account updated successfully.");
      } else {
        await createBankAccount(payload);
        setSuccess("Bank account created successfully.");
      }

      setModalOpen(false);
      await loadData();
    } catch (err: any) {
      setError(getErrorMessage(err));
    } finally {
      setSaving(false);
    }
  }

  const filteredAccounts = accounts.filter((account) => {
    const query = search.toLowerCase();

    return [
      account.name,
      account.bank_name,
      account.branch_name,
      account.account_reference,
      account.account_number_last4,
    ]
      .filter(Boolean)
      .some((value) => String(value).toLowerCase().includes(query));
  });

  return (
    <main className="bank-accounts-page">
      <header className="bank-accounts-header">
        <div>
          <span className="banking-eyebrow">WBMS / BANKING</span>
          <h1>Bank Accounts</h1>
          <p>Manage bank accounts and their Finance ledger connections.</p>
        </div>

        <button
          type="button"
          className="bank-primary-button"
          onClick={openCreateModal}
        >
          <Plus size={18} />
          Add bank account
        </button>
      </header>

      {error && <div className="bank-alert bank-alert-error">{error}</div>}
      {success && <div className="bank-alert bank-alert-success">{success}</div>}

      <section className="bank-accounts-toolbar">
        <div className="bank-search-box">
          <Search size={17} />
          <input
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            placeholder="Search bank, branch or reference..."
          />
        </div>

        <button
          type="button"
          className="bank-secondary-button"
          onClick={loadData}
          disabled={loading}
        >
          <RefreshCw size={16} />
          Refresh
        </button>
      </section>

      <section className="bank-accounts-list-card">
        <div className="bank-accounts-list-heading">
          <div>
            <h2>Registered bank accounts</h2>
            <p>{filteredAccounts.length} account(s) displayed</p>
          </div>
        </div>

        {loading ? (
          <div className="bank-empty-state">
            <RefreshCw size={20} className="banking-spin" />
            Loading bank accounts...
          </div>
        ) : filteredAccounts.length === 0 ? (
          <div className="bank-empty-state">
            <Building2 size={30} />
            <strong>No bank accounts found</strong>
            <span>Add a bank account to begin managing statements.</span>
          </div>
        ) : (
          <div className="bank-accounts-table-wrap">
            <table className="bank-accounts-table">
              <thead>
                <tr>
                  <th>Account</th>
                  <th>Bank</th>
                  <th>Account number</th>
                  <th>Ledger account</th>
                  <th>Opening balance</th>
                  <th>Status</th>
                  <th>Action</th>
                </tr>
              </thead>

              <tbody>
                {filteredAccounts.map((account) => {
                  const ledger = ledgerAccounts.find(
                    (item) => item.id === account.ledger_account
                  );

                  return (
                    <tr key={account.id}>
                      <td>
                        <strong>{account.name}</strong>
                        <small>{account.account_reference}</small>
                      </td>
                      <td>
                        {account.bank_name}
                        <small>{account.branch_name || "—"}</small>
                      </td>
                      <td>•••• {account.account_number_last4 || "----"}</td>
                      <td>
                        {ledger
                          ? `${ledger.code || ""} ${ledger.name || ""}`
                          : "Ledger account"}
                      </td>
                      <td>
                        {money(
                          account.opening_balance,
                          account.currency_code || "KES"
                        )}
                      </td>
                      <td>
                        <span
                          className={`bank-account-status ${
                            account.is_active ? "active" : "inactive"
                          }`}
                        >
                          {account.is_active ? "Active" : "Inactive"}
                        </span>
                      </td>
                      <td>
                        <button
                          type="button"
                          className="bank-icon-button"
                          onClick={() => openEditModal(account)}
                          title="Edit bank account"
                        >
                          <Edit size={16} />
                        </button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {modalOpen && (
        <div className="bank-modal-backdrop">
          <section
            className="bank-account-modal"
            role="dialog"
            aria-modal="true"
            aria-labelledby="bank-account-modal-title"
          >
            <header className="bank-modal-header">
              <div>
                <span className="banking-eyebrow">BANK ACCOUNT SETUP</span>
                <h2 id="bank-account-modal-title">
                  {editingId ? "Edit bank account" : "Add bank account"}
                </h2>
              </div>

              <button
                type="button"
                className="bank-icon-button"
                onClick={() => setModalOpen(false)}
                aria-label="Close"
              >
                <X size={19} />
              </button>
            </header>

            <form onSubmit={handleSubmit}>
              <div className="bank-account-form-grid">
                <label>
                  Account display name *
                  <input
                    value={form.name}
                    onChange={(event) => changeField("name", event.target.value)}
                    required
                    maxLength={150}
                    placeholder="e.g. Main Operating Account"
                  />
                </label>

                <label>
                  Bank name *
                  <input
                    value={form.bank_name}
                    onChange={(event) =>
                      changeField("bank_name", event.target.value)
                    }
                    required
                    maxLength={150}
                    placeholder="Bank name"
                  />
                </label>

                <label>
                  Branch
                  <input
                    value={form.branch_name}
                    onChange={(event) =>
                      changeField("branch_name", event.target.value)
                    }
                    maxLength={150}
                    placeholder="Branch name"
                  />
                </label>

                <label>
                  Account holder name
                  <input
                    value={form.account_name}
                    onChange={(event) =>
                      changeField("account_name", event.target.value)
                    }
                    maxLength={150}
                  />
                </label>

                <label>
                  Last four account digits *
                  <input
                    value={form.account_number_last4}
                    onChange={(event) =>
                      changeField(
                        "account_number_last4",
                        event.target.value.replace(/\D/g, "").slice(0, 4)
                      )
                    }
                    inputMode="numeric"
                    pattern="\d{4}"
                    minLength={4}
                    maxLength={4}
                    placeholder="1234"
                    required
                  />
                </label>

                <label>
                  Internal account reference *
                  <input
                    value={form.account_reference}
                    onChange={(event) =>
                      changeField("account_reference", event.target.value)
                    }
                    required
                    maxLength={100}
                    placeholder="e.g. MAIN-BANK-001"
                  />
                </label>

                <label>
                  Currency *
                  <select
                    value={form.currency_code}
                    onChange={(event) =>
                      changeField("currency_code", event.target.value)
                    }
                    required
                  >
                    <option value="KES">KES — Kenyan Shilling</option>
                    <option value="USD">USD — US Dollar</option>
                    <option value="CAD">CAD — Canadian Dollar</option>
                    <option value="EUR">EUR — Euro</option>
                    <option value="GBP">GBP — British Pound</option>
                  </select>
                </label>

                <label>
                  Opening balance *
                  <input
                    type="number"
                    min="0"
                    step="0.01"
                    value={form.opening_balance}
                    onChange={(event) =>
                      changeField("opening_balance", event.target.value)
                    }
                    required
                  />
                </label>

                <label className="bank-form-full">
                  Finance ledger asset account *
                  <select
                    value={form.ledger_account}
                    onChange={(event) =>
                      changeField("ledger_account", event.target.value)
                    }
                    required
                  >
                    <option value="">Select an asset account</option>
                    {ledgerAccounts.map((account) => (
                      <option key={account.id} value={account.id}>
                        {account.code} — {account.name}
                      </option>
                    ))}
                  </select>
                  <small>
                    Choose the ledger account representing this bank account.
                  </small>
                </label>

                <label className="bank-form-full">
                  Notes
                  <textarea
                    rows={3}
                    value={form.notes || ""}
                    onChange={(event) =>
                      changeField("notes", event.target.value)
                    }
                    maxLength={1000}
                  />
                </label>

                <label className="bank-active-toggle">
                  <input
                    type="checkbox"
                    checked={form.is_active}
                    onChange={(event) =>
                      changeField("is_active", event.target.checked)
                    }
                  />
                  Account is active
                </label>
              </div>

              {error && (
                <div className="bank-alert bank-alert-error">{error}</div>
              )}

              <footer className="bank-modal-actions">
                <button
                  type="button"
                  className="bank-secondary-button"
                  onClick={() => setModalOpen(false)}
                  disabled={saving}
                >
                  Cancel
                </button>

                <button
                  type="submit"
                  className="bank-primary-button"
                  disabled={saving}
                >
                  {saving ? "Saving..." : editingId ? "Save changes" : "Create account"}
                </button>
              </footer>
            </form>
          </section>
        </div>
      )}
    </main>
  );
}
