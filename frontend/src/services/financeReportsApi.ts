
import api from "../lib/api";

export type FinanceReportType =
  | "trial-balance"
  | "general-ledger"
  | "profit-and-loss"
  | "balance-sheet"
  | "cash-bank-movement";

export interface FinanceAccountOption {
  id: string;
  code: string;
  name: string;
  account_type?: string;
}

export interface ReportFilters {
  company_id: string;
  as_of?: string;
  account_id?: string;
  account_ids?: string[];
  start_date?: string;
  end_date?: string;
}

export async function getFinanceAccounts(companyId: string) {
  const response = await api.get("/finance/accounts/", {
    params: { company: companyId },
  });

  const payload = response.data;
  return Array.isArray(payload) ? payload : payload.results ?? [];
}

export async function getFinanceReport(
  report: FinanceReportType,
  filters: ReportFilters
) {
  const params: Record<string, string> = {
    company_id: filters.company_id,
  };

  if (filters.as_of) params.as_of = filters.as_of;
  if (filters.account_id) params.account_id = filters.account_id;
  if (filters.start_date) params.start_date = filters.start_date;
  if (filters.end_date) params.end_date = filters.end_date;

  if (filters.account_ids?.length) {
    params.account_ids = filters.account_ids.join(",");
  }

  const response = await api.get(`/finance/reports/${report}/`, { params });
  return response.data;
}
