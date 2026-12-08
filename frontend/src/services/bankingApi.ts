
import api from "./api";

export interface BankStatement {
  id: string;
  statement_reference: string;
  start_date: string;
  end_date: string;
  status: string;
  bank_account?: string | {
    id: string;
    name: string;
    bank_name?: string;
  };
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
  description: string;
  reference: string;
  transaction_type: "CREDIT" | "DEBIT";
  amount: string;
  running_balance: string | null;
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

function extractResults<T>(data: any): T[] {
  if (Array.isArray(data)) return data;
  if (Array.isArray(data?.results)) return data.results;
  return [];
}

export const bankingApi = {
  async getStatements(): Promise<BankStatement[]> {
    const response = await api.get("/banking/statements/");
    return extractResults<BankStatement>(response.data);
  },

  async getStatementLines(
    statementId: string
  ): Promise<BankStatementLine[]> {
    const response = await api.get(
      `/banking/statements/${statementId}/lines/`
    );
    return extractResults<BankStatementLine>(response.data);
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


// Add these methods to your existing bankingApi.ts.
// Keep the existing imports and methods.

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
