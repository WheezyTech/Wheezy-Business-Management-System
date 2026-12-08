
import { useCallback, useEffect, useState } from "react";
import {
  Plus,
  Search,
  Pencil,
  RefreshCw,
  X,
  BookOpen,
} from "lucide-react";

import {
  getAccounts,
  createAccount,
  updateAccount,
} from "../../services/finance/financeApi";

import type { FinanceAccount } from "../../services/finance/financeApi";

interface Props {
  companyId: string;
}

type AccountType =
  | "ASSET"
  | "LIABILITY"
  | "EQUITY"
  | "INCOME"
  | "EXPENSE";

interface AccountForm {
  code: string;
  name: string;
  type: AccountType;
  description: string;
  parent: string;
  is_control_account: boolean;
  allow_manual_entries: boolean;
  is_active: boolean;
}

const initialForm: AccountForm = {
  code: "",
  name: "",
  type: "ASSET",
  description: "",
  parent: "",
  is_control_account: false,
  allow_manual_entries: true,
  is_active: true,
};

const accountTypes: AccountType[] = [
  "ASSET",
  "LIABILITY",
  "EQUITY",
  "INCOME",
  "EXPENSE",
];

function getErrorMessage(error: any): string {
  const data = error?.response?.data;

  if (typeof data?.detail === "string") return data.detail;
  if (typeof data === "string") return data;

  if (data && typeof data === "object") {
    return Object.entries(data)
      .map(([key, value]) => {
        const message = Array.isArray(value)
          ? value.join(", ")
          : String(value);
        return `${key}: ${message}`;
      })
      .join(" | ");
  }

  return error?.message || "Something went wrong.";
}

export default function ChartOfAccounts({ companyId }: Props) {
  const [accounts, setAccounts] = useState<FinanceAccount[]>([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [search, setSearch] = useState("");
  const [typeFilter, setTypeFilter] = useState("ALL");
  const [showForm, setShowForm] = useState(false);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [form, setForm] = useState<AccountForm>(initialForm);

  const loadAccounts = useCallback(async () => {
    if (!companyId) {
      setError("Select a company before managing accounts.");
      setLoading(false);
      return;
    }

    try {
      setLoading(true);
      setError("");

      const response = await getAccounts({
        company: companyId,
      });

      setAccounts(response);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [companyId]);

  useEffect(() => {
    loadAccounts();
  }, [loadAccounts]);

  const openCreateForm = () => {
    setEditingId(null);
    setForm(initialForm);
    setError("");
    setShowForm(true);
  };

  const openEditForm = (account: FinanceAccount) => {
    setEditingId(account.id);

    setForm({
      code: account.code,
      name: account.name,
      type: account.account_type,
      description: account.description || "",
      parent: account.parent || "",
      is_control_account: account.is_control_account,
      allow_manual_entries: account.allow_manual_entries,
      is_active: account.is_active,
    });

    setError("");
    setShowForm(true);
  };

  const handleChange = (
    event: React.ChangeEvent<
      HTMLInputElement | HTMLSelectElement | HTMLTextAreaElement
    >
  ) => {
    const { name, value, type } = event.target;

    const checked =
      event.target instanceof HTMLInputElement
        ? event.target.checked
        : false;

    setForm((previous) => ({
      ...previous,
      [name]: type === "checkbox" ? checked : value,
    }));
  };

  const handleSubmit = async (event: React.FormEvent) => {
    event.preventDefault();

    try {
      setSaving(true);
      setError("");

      const { type, ...formFields } = form;
      const payload = {
        ...formFields,
        account_type: type,
        parent: form.parent || null,
      };

      if (editingId) {
        // Company ownership is deliberately not changed during an edit.
        const { parent, ...editableFields } = payload;

        await updateAccount(editingId, {
          ...editableFields,
          parent,
        });
      } else {
        await createAccount({
          ...payload,
          company: companyId,
        });
      }

      setShowForm(false);
      setEditingId(null);
      setForm(initialForm);

      await loadAccounts();
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  const filteredAccounts = accounts.filter((account) => {
    const matchesSearch =
      account.code.toLowerCase().includes(search.toLowerCase()) ||
      account.name.toLowerCase().includes(search.toLowerCase());

    const matchesType =
      typeFilter === "ALL" || account.account_type === typeFilter;

    return matchesSearch && matchesType;
  });

  const activeCount = accounts.filter((account) => account.is_active).length;

  const formatType = (type: string) =>
    type.charAt(0) + type.slice(1).toLowerCase();

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">
            Chart of Accounts
          </h1>
          <p className="mt-1 text-sm text-gray-500">
            Manage your company's financial account structure.
          </p>
        </div>

        <div className="flex gap-2">
          <button
            onClick={loadAccounts}
            className="inline-flex items-center gap-2 rounded-lg border px-4 py-2 text-sm hover:bg-gray-50"
          >
            <RefreshCw size={16} />
            Refresh
          </button>

          <button
            onClick={openCreateForm}
            className="inline-flex items-center gap-2 rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700"
          >
            <Plus size={17} />
            Add Account
          </button>
        </div>
      </div>

      <div className="grid gap-4 sm:grid-cols-3">
        <div className="rounded-xl border bg-white p-5">
          <p className="text-sm text-gray-500">Total accounts</p>
          <p className="mt-2 text-2xl font-bold">{accounts.length}</p>
        </div>

        <div className="rounded-xl border bg-white p-5">
          <p className="text-sm text-gray-500">Active accounts</p>
          <p className="mt-2 text-2xl font-bold text-green-600">
            {activeCount}
          </p>
        </div>

        <div className="rounded-xl border bg-white p-5">
          <p className="text-sm text-gray-500">Inactive accounts</p>
          <p className="mt-2 text-2xl font-bold text-gray-500">
            {accounts.length - activeCount}
          </p>
        </div>
      </div>

      {error && (
        <div className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
          {error}
        </div>
      )}

      <div className="flex flex-col gap-3 sm:flex-row">
        <div className="relative flex-1">
          <Search
            size={17}
            className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400"
          />
          <input
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            placeholder="Search by account name or code..."
            className="w-full rounded-lg border py-2.5 pl-10 pr-3 text-sm outline-none focus:border-blue-500"
          />
        </div>

        <select
          value={typeFilter}
          onChange={(event) => setTypeFilter(event.target.value)}
          className="rounded-lg border px-3 py-2.5 text-sm"
        >
          <option value="ALL">All account types</option>
          {accountTypes.map((type) => (
            <option key={type} value={type}>
              {formatType(type)}
            </option>
          ))}
        </select>
      </div>

      <div className="overflow-hidden rounded-xl border bg-white">
        <div className="border-b px-5 py-4">
          <h2 className="font-semibold text-gray-800">
            Account Register
          </h2>
        </div>

        {loading ? (
          <div className="p-10 text-center text-sm text-gray-500">
            Loading accounts...
          </div>
        ) : filteredAccounts.length === 0 ? (
          <div className="p-10 text-center">
            <BookOpen className="mx-auto mb-3 text-gray-400" size={30} />
            <p className="font-medium text-gray-700">
              No accounts found
            </p>
            <p className="mt-1 text-sm text-gray-500">
              Add an account or adjust your search.
            </p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-gray-50 text-xs uppercase text-gray-500">
                <tr>
                  <th className="px-5 py-3">Code</th>
                  <th className="px-5 py-3">Account name</th>
                  <th className="px-5 py-3">Type</th>
                  <th className="px-5 py-3">Parent</th>
                  <th className="px-5 py-3">Status</th>
                  <th className="px-5 py-3 text-right">Action</th>
                </tr>
              </thead>

              <tbody className="divide-y">
                {filteredAccounts.map((account) => (
                  <tr key={account.id} className="hover:bg-gray-50">
                    <td className="px-5 py-4 font-mono font-medium">
                      {account.code}
                    </td>

                    <td className="px-5 py-4">
                      <div className="font-medium text-gray-900">
                        {account.name}
                      </div>
                      {account.is_control_account && (
                        <span className="text-xs text-blue-600">
                          Control account
                        </span>
                      )}
                    </td>

                    <td className="px-5 py-4">
                      {formatType(account.account_type)}
                    </td>

                    <td className="px-5 py-4 text-gray-500">
                      {account.parent_name || "—"}
                    </td>

                    <td className="px-5 py-4">
                      <span
                        className={`rounded-full px-2.5 py-1 text-xs font-medium ${
                          account.is_active
                            ? "bg-green-100 text-green-700"
                            : "bg-gray-100 text-gray-600"
                        }`}
                      >
                        {account.is_active ? "Active" : "Inactive"}
                      </span>
                    </td>

                    <td className="px-5 py-4 text-right">
                      <button
                        onClick={() => openEditForm(account)}
                        className="inline-flex items-center gap-1 rounded-md border px-3 py-1.5 text-xs hover:bg-gray-100"
                      >
                        <Pencil size={13} />
                        Edit
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {showForm && (
        <div className="fixed inset-0 z-50 flex items-center justify-center overflow-y-auto bg-black/40 p-4">
          <div className="my-8 w-full max-w-2xl rounded-xl bg-white shadow-xl">
            <div className="flex items-center justify-between border-b p-5">
              <div>
                <h2 className="text-lg font-bold">
                  {editingId ? "Edit Account" : "Create Account"}
                </h2>
                <p className="text-sm text-gray-500">
                  Enter the account details below.
                </p>
              </div>

              <button
                onClick={() => setShowForm(false)}
                className="rounded-lg p-2 hover:bg-gray-100"
              >
                <X size={20} />
              </button>
            </div>

            <form onSubmit={handleSubmit} className="space-y-4 p-5">
              <div className="grid gap-4 sm:grid-cols-2">
                <div>
                  <label className="mb-1 block text-sm font-medium">
                    Account code *
                  </label>
                  <input
                    name="code"
                    value={form.code}
                    onChange={handleChange}
                    required
                    className="w-full rounded-lg border px-3 py-2"
                    placeholder="1000"
                  />
                </div>

                <div>
                  <label className="mb-1 block text-sm font-medium">
                    Account type *
                  </label>
                  <select
                    name="type"
                    value={form.type}
                    onChange={handleChange}
                    className="w-full rounded-lg border px-3 py-2"
                  >
                    {accountTypes.map((type) => (
                      <option key={type} value={type}>
                        {formatType(type)}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              <div>
                <label className="mb-1 block text-sm font-medium">
                  Account name *
                </label>
                <input
                  name="name"
                  value={form.name}
                  onChange={handleChange}
                  required
                  className="w-full rounded-lg border px-3 py-2"
                  placeholder="Cash at Bank"
                />
              </div>

              <div>
                <label className="mb-1 block text-sm font-medium">
                  Parent account
                </label>
                <select
                  name="parent"
                  value={form.parent}
                  onChange={handleChange}
                  className="w-full rounded-lg border px-3 py-2"
                >
                  <option value="">No parent account</option>
                  {accounts
                    .filter(
                      (account) =>
                        account.id !== editingId &&
                        account.is_active
                    )
                    .map((account) => (
                      <option key={account.id} value={account.id}>
                        {account.code} - {account.name}
                      </option>
                    ))}
                </select>
              </div>

              <div>
                <label className="mb-1 block text-sm font-medium">
                  Description
                </label>
                <textarea
                  name="description"
                  value={form.description}
                  onChange={handleChange}
                  rows={3}
                  className="w-full rounded-lg border px-3 py-2"
                  placeholder="Describe the purpose of this account..."
                />
              </div>

              <div className="space-y-3 rounded-lg bg-gray-50 p-4">
                <label className="flex items-center gap-2 text-sm">
                  <input
                    type="checkbox"
                    name="is_control_account"
                    checked={form.is_control_account}
                    onChange={handleChange}
                  />
                  Control account
                </label>

                <label className="flex items-center gap-2 text-sm">
                  <input
                    type="checkbox"
                    name="allow_manual_entries"
                    checked={form.allow_manual_entries}
                    onChange={handleChange}
                  />
                  Allow manual journal entries
                </label>

                <label className="flex items-center gap-2 text-sm">
                  <input
                    type="checkbox"
                    name="is_active"
                    checked={form.is_active}
                    onChange={handleChange}
                  />
                  Account is active
                </label>
              </div>

              <div className="flex justify-end gap-3 border-t pt-4">
                <button
                  type="button"
                  onClick={() => setShowForm(false)}
                  className="rounded-lg border px-4 py-2 text-sm"
                >
                  Cancel
                </button>

                <button
                  type="submit"
                  disabled={saving}
                  className="rounded-lg bg-blue-600 px-5 py-2 text-sm font-medium text-white disabled:opacity-50"
                >
                  {saving
                    ? "Saving..."
                    : editingId
                    ? "Save Changes"
                    : "Create Account"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
