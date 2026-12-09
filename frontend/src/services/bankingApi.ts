
import api from "../lib/api";

export interface BankStatement {
  id: string;
  bank_account: string | {
    id: string;
    name: string;
    bank_name?: string;
  };
  bank_account_id?: string;
  statement_reference: string;
  start_date: string;
  end_date: string;
  opening_balance: string | number;
  closing_balance: string | number;
  import_source?: string;
  source_file_name?: string;
  status: "DRAFT" | "RECONCILED" | "VOID";
  created_at?: string;
}

export interface BankStatementPayload {
  bank_account_id: string;
  statement_reference: string;
  start_date: string;
  end_date: string;
  opening_balance: number;
  closing_balance: number;
}

export interface ReconciliationAdjustment {
  id: string;
  adjustment_type: string;
  adjustment_type_display?: string;
  description: string;
  amount: string;
  journal_entry_number?: string | null;
  journal_line_description?: string | null;
  counter_account?: string | null;
}

export interface BankReconciliation {
  id: string;
  statement?: string;
  statement_reference?: string;
  statement_balance: string;
  book_balance: string;
  adjusted_statement_balance: string;
  adjusted_book_balance: string;
  difference: string;
  status: "DRAFT" | "COMPLETED";
}

export interface BankStatementLine {
  id: string;
  line_number: number;
  transaction_date: string;
  value_date?: string | null;
  description: string;
  reference?: string;
  transaction_type: "CREDIT" | "DEBIT";
  amount: string | number;
  running_balance?: string | number | null;
  is_matched: boolean;
}

export interface BankMatchingCandidate {
  id: string;
  entry_number: string;
  entry_date: string;
  reference: string | null;
  description: string;
  debit: string;
  credit: string;
}

export interface BankAccountPayload {
  company: string;
  name: string;
  bank_name: string;
  branch_name: string;
  account_name: string;
  account_number_last4: string;
  account_reference: string;
  currency_code: string;
  ledger_account: string;
  opening_balance: string;
  notes?: string;
  is_active: boolean;
}

export interface BankAccountRecord {
  id: string;
  company: string;
  name: string;
  bank_name: string;
  branch_name?: string;
  account_name?: string;
  account_number_last4?: string;
  account_reference: string;
  currency_code?: string;
  ledger_account?: string;
  ledger_account_code?: string;
  ledger_account_name?: string;
  opening_balance?: string | number;
  notes?: string;
  is_active: boolean;
}

export interface FinanceLedgerAccount {
  id: string;
  code: string;
  name: string;
  account_type: string;
  is_active?: boolean;
}

function extractResults<T>(data: any): T[] {
  if (Array.isArray(data)) return data;
  if (Array.isArray(data?.results)) return data.results;
  return [];
}

export const getBankStatementLines = async (statementId: string) => {
  const response = await api.get(
    `/banking/statements/${statementId}/lines/`
  );
  return response.data;
};

export const bankingApi = {
  async getStatements(): Promise<BankStatement[]> {
    const response = await api.get("/banking/statements/");
    return extractResults<BankStatement>(response.data);
  },

  async getStatementLines(
    statementId: string
  ): Promise<BankStatementLine[]> {
    const data = await getBankStatementLines(statementId);
    return extractResults<BankStatementLine>(data);
  },

  async getMatchingCandidates(
    statementLineId: string
  ): Promise<BankMatchingCandidate[]> {
    const response = await api.get(
      `/banking/lines/${statementLineId}/candidates/`
    );
    return extractResults<BankMatchingCandidate>(response.data);
  },

  async matchStatementLine(
    statementLineId: string,
    journalLineId: string
  ) {
    const response = await api.post(
      `/banking/lines/${statementLineId}/match/`,
      { journal_line_id: journalLineId }
    );
    return response.data;
  },

  async unmatchStatementLine(statementLineId: string) {
    const response = await api.post(
      `/banking/lines/${statementLineId}/unmatch/`
    );
    return response.data;
  },

  async getReconciliations(): Promise<BankReconciliation[]> {
    const response = await api.get("/banking/reconciliations/");
    return extractResults<BankReconciliation>(response.data);
  },

  async createReconciliation(statementId: string) {
    const response = await api.post(
      `/banking/statements/${statementId}/reconcile/`
    );
    return response.data;
  },

  async getAdjustments(reconciliationId: string) {
    const response = await api.get(
      `/banking/reconciliations/${reconciliationId}/adjustments/`
    );
    return extractResults<ReconciliationAdjustment>(response.data);
  },

  async createAdjustment(
    reconciliationId: string,
    payload: {
      adjustment_type: string;
      description: string;
      amount: string;
      journal_line_id?: string;
      counter_account_id?: string;
    }
  ) {
    const response = await api.post(
      `/banking/reconciliations/${reconciliationId}/adjustments/`,
      payload
    );
    return response.data;
  },

  async deleteAdjustment(adjustmentId: string) {
    await api.delete(`/banking/adjustments/${adjustmentId}/`);
  },

  async recalculate(reconciliationId: string) {
    const response = await api.post(
      `/banking/reconciliations/${reconciliationId}/recalculate/`
    );
    return response.data;
  },

  async complete(reconciliationId: string) {
    const response = await api.post(
      `/banking/reconciliations/${reconciliationId}/complete/`
    );
    return response.data;
  },
};

export async function getBankAccounts(
  companyId: string
): Promise<BankAccountRecord[]> {
  const response = await api.get("/banking/accounts/", {
    params: { company_id: companyId },
  });

  return extractResults<BankAccountRecord>(response.data);
}

export async function createBankAccount(payload: BankAccountPayload) {
  const response = await api.post("/banking/accounts/", payload);
  return response.data;
}

export async function updateBankAccount(
  accountId: string,
  payload: Partial<BankAccountPayload>
) {
  const response = await api.patch(
    `/banking/accounts/${accountId}/`,
    payload
  );
  return response.data;
}

export async function getFinanceLedgerAccounts(
  companyId: string
): Promise<FinanceLedgerAccount[]> {
  const response = await api.get("/finance/accounts/", {
    params: { company: companyId },
  });

  return extractResults<FinanceLedgerAccount>(response.data);
}

function toBankStatementApiPayload(
  payload: Partial<BankStatementPayload>
) {
  const { bank_account_id, ...fields } = payload;
  return {
    ...fields,
    ...(bank_account_id !== undefined
      ? { bank_account: bank_account_id }
      : {}),
  };
}

export const getBankStatements = async (companyId: string) => {
  const response = await api.get("/banking/statements/", {
    params: { company_id: companyId },
  });
  return response.data;
};

export const createBankStatement = async (
  payload: BankStatementPayload
) => {
  const response = await api.post(
    "/banking/statements/",
    toBankStatementApiPayload(payload)
  );
  return response.data;
};

export const updateBankStatement = async (
  statementId: string,
  payload: Partial<BankStatementPayload>
) => {
  const response = await api.patch(
    `/banking/statements/${statementId}/`,
    toBankStatementApiPayload(payload)
  );
  return response.data;
};

export const deleteBankStatement = async (statementId: string) => {
  const response = await api.delete(
    `/banking/statements/${statementId}/`
  );
  return response.data;
};

export const importBankStatementCSV = async (
  statementId: string,
  file: File
) => {
  const formData = new FormData();
  formData.append("file", file);

  const response = await api.post(
    `/banking/statements/${statementId}/import-csv/`,
    formData
  );

  return response.data;
};

export async function getBankingDashboardAccounts(companyId: string) {
  const response = await api.get("/banking/accounts/", {
    params: { company_id: companyId },
  });

  const data = response.data;
  return Array.isArray(data) ? data : data.results ?? [];
}

export async function getBankingDashboardStatements(companyId: string) {
  const response = await api.get("/banking/statements/", {
    params: { company_id: companyId },
  });

  const data = response.data;
  return Array.isArray(data) ? data : data.results ?? [];
}

export async function getBankingDashboardReconciliations(
  companyId: string
) {
  const response = await api.get("/banking/reconciliations/", {
    params: { company_id: companyId },
  });

  const data = response.data;
  return Array.isArray(data) ? data : data.results ?? [];
}
