
import api from "../../lib/api";

// --------------------------------------------------
// TYPES
// --------------------------------------------------

export interface FinanceAccount {
  id: string;
  company: string;
  company_name?: string;
  code: string;
  name: string;
  account_type: "ASSET" | "LIABILITY" | "EQUITY" | "INCOME" | "EXPENSE";
  description?: string;
  parent?: string | null;
  parent_name?: string | null;
  is_control_account: boolean;
  allow_manual_entries: boolean;
  is_active: boolean;
}

export interface FiscalYear {
  id: string;
  company: string;
  company_name?: string;
  name: string;
  start_date: string;
  end_date: string;
  status: "OPEN" | "CLOSED";
}

export interface AccountingPeriod {
  id: string;
  company: string;
  company_name?: string;
  fiscal_year: string;
  fiscal_year_name?: string;
  name: string;
  start_date: string;
  end_date: string;
  status: "OPEN" | "CLOSED";
}

export interface JournalLine {
  id: string;
  entry: string;
  account: string;
  account_code?: string;
  account_name?: string;
  description: string;
  debit: string;
  credit: string;
}

export interface JournalEntry {
  id: string;
  company: string;
  company_name?: string;
  period: string;
  period_name?: string;
  entry_number: string;
  entry_date: string;
  reference: string;
  description: string;
  status: "DRAFT" | "POSTED" | "REVERSED";
  created_by_name?: string;
  debit_total: string;
  credit_total: string;
  lines?: JournalLine[];
}

export interface FinancialReportParams {
  company: string;
  from_date?: string;
  to_date?: string;
  account?: string;
}

export interface ApiList<T> {
  count?: number;
  next?: string | null;
  previous?: string | null;
  results?: T[];
}

// --------------------------------------------------
// CHART OF ACCOUNTS
// --------------------------------------------------

export const getAccounts = async (
  params?: Record<string, string>
): Promise<FinanceAccount[]> => {
  const response = await api.get("/finance/accounts/", { params });

  return Array.isArray(response.data)
    ? response.data
    : response.data.results ?? [];
};

export const createAccount = async (
  data: Partial<FinanceAccount>
): Promise<FinanceAccount> => {
  const response = await api.post("/finance/accounts/", data);
  return response.data;
};

export const updateAccount = async (
  id: string,
  data: Partial<FinanceAccount>
): Promise<FinanceAccount> => {
  const response = await api.patch(`/finance/accounts/${id}/`, data);
  return response.data;
};

// --------------------------------------------------
// FISCAL YEARS
// --------------------------------------------------

export const getFiscalYears = async (
  params?: Record<string, string>
): Promise<FiscalYear[]> => {
  const response = await api.get("/finance/fiscal-years/", { params });

  return Array.isArray(response.data)
    ? response.data
    : response.data.results ?? [];
};

export const createFiscalYear = async (
  data: Partial<FiscalYear>
): Promise<FiscalYear> => {
  const response = await api.post("/finance/fiscal-years/", data);
  return response.data;
};

export const updateFiscalYear = async (
  id: string,
  data: Partial<FiscalYear>
): Promise<FiscalYear> => {
  const response = await api.patch(`/finance/fiscal-years/${id}/`, data);
  return response.data;
};

// --------------------------------------------------
// ACCOUNTING PERIODS
// --------------------------------------------------

export const getAccountingPeriods = async (
  params?: Record<string, string>
): Promise<AccountingPeriod[]> => {
  const response = await api.get("/finance/periods/", { params });

  return Array.isArray(response.data)
    ? response.data
    : response.data.results ?? [];
};

export const createAccountingPeriod = async (
  data: Partial<AccountingPeriod>
): Promise<AccountingPeriod> => {
  const response = await api.post("/finance/periods/", data);
  return response.data;
};

export const updateAccountingPeriod = async (
  id: string,
  data: Partial<AccountingPeriod>
): Promise<AccountingPeriod> => {
  const response = await api.patch(`/finance/periods/${id}/`, data);
  return response.data;
};

// --------------------------------------------------
// JOURNAL ENTRIES
// --------------------------------------------------

export const getJournalEntries = async (
  params?: Record<string, string>
): Promise<JournalEntry[]> => {
  const response = await api.get("/finance/journals/", { params });

  return Array.isArray(response.data)
    ? response.data
    : response.data.results ?? [];
};

export const getJournals = getJournalEntries;

export const getJournalEntry = async (
  id: string
): Promise<JournalEntry> => {
  const response = await api.get(`/finance/journals/${id}/`);
  return response.data;
};

export const createJournalEntry = async (
  data: Partial<JournalEntry>
): Promise<JournalEntry> => {
  const response = await api.post("/finance/journals/", data);
  return response.data;
};

export const createJournal = createJournalEntry;

export const getJournalLines = async (
  entryId: string
): Promise<JournalLine[]> => {
  const response = await api.get(
    `/finance/journals/${entryId}/lines/`
  );

  return Array.isArray(response.data)
    ? response.data
    : response.data.results ?? [];
};

export const addJournalLine = async (
  entryId: string,
  data: Partial<JournalLine>
): Promise<JournalLine> => {
  const response = await api.post(
    `/finance/journals/${entryId}/lines/`,
    data
  );
  return response.data;
};

export const updateJournalLine = async (
  entryId: string,
  lineId: string,
  data: Partial<JournalLine>
): Promise<JournalLine> => {
  const response = await api.patch(
    `/finance/journals/${entryId}/lines/${lineId}/`,
    data
  );
  return response.data;
};

export const deleteJournalLine = async (
  entryId: string,
  lineId: string
): Promise<void> => {
  await api.delete(
    `/finance/journals/${entryId}/lines/${lineId}/`
  );
};

export const postJournalEntry = async (
  id: string
): Promise<JournalEntry> => {
  const response = await api.post(
    `/finance/journals/${id}/post/`
  );
  return response.data;
};

export const postJournal = postJournalEntry;

export const reverseJournal = async (
  id: string,
  data: {
    period_id: string;
    date: string;
  }
): Promise<JournalEntry> => {
  const response = await api.post(`/finance/journals/${id}/reverse/`, data);
  return response.data;
};

export const reverseJournalEntry = async (
  id: string,
  period: string,
  reversalDate: string
): Promise<JournalEntry> =>
  reverseJournal(id, { period_id: period, date: reversalDate });

// --------------------------------------------------
// FINANCIAL REPORTS
// --------------------------------------------------

export const getGeneralLedger = async (
  params: FinancialReportParams
) => {
  const response = await api.get(
    "/finance/reports/legacy/general-ledger/",
    { params }
  );
  return response.data;
};

export const getTrialBalance = async (
  params: FinancialReportParams
) => {
  const response = await api.get(
    "/finance/reports/legacy/trial-balance/",
    { params }
  );
  return response.data;
};

export const getProfitAndLoss = async (
  params: FinancialReportParams
) => {
  const response = await api.get(
    "/finance/reports/legacy/profit-and-loss/",
    { params }
  );
  return response.data;
};

export const getBalanceSheet = async (
  params: FinancialReportParams
) => {
  const response = await api.get(
    "/finance/reports/legacy/balance-sheet/",
    { params }
  );
  return response.data;
};
