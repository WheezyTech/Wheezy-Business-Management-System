
import api from "./api";

const BASE = "/crm";

export interface CRMAccount {
  id: string;
  company: string;
  name: string;
  account_type: "PROSPECT" | "CUSTOMER" | "PARTNER" | "SUPPLIER";
  industry: string;
  website: string;
  email: string;
  phone: string;
  country: string;
  status: "ACTIVE" | "INACTIVE" | "ON_HOLD";
  owner: string | null;
  owner_name?: string;
  created_at: string;
}

export interface CRMLead {
  id: string;
  company: string;
  first_name: string;
  last_name: string;
  full_name: string;
  job_title: string;
  organization_name: string;
  email: string;
  phone: string;
  source: string;
  status: string;
  rating: "HOT" | "WARM" | "COLD";
  estimated_value: string;
  currency_code: string;
  assigned_to: string | null;
  assigned_to_name?: string;
  next_follow_up: string | null;
  converted_account: string | null;
  converted_account_name?: string;
  converted_at: string | null;
  created_at: string;
}

export interface CRMContact {
  id: string;
  company: string;
  account: string | null;
  lead: string | null;
  first_name: string;
  last_name: string;
  full_name: string;
  job_title: string;
  email: string;
  phone: string;
  is_primary: boolean;
  account_name?: string;
  lead_name?: string;
}

export interface CRMOpportunity {
  id: string;
  company: string;
  account: string;
  account_name: string;
  primary_contact: string | null;
  contact_name?: string;
  title: string;
  description: string;
  stage: string;
  amount: string;
  currency_code: string;
  probability: number;
  expected_close_date: string | null;
  actual_close_date: string | null;
  assigned_to: string | null;
  assigned_to_name?: string;
  lost_reason: string;
  created_at: string;
}

export interface CRMActivity {
  id: string;
  company: string;
  lead: string | null;
  account: string | null;
  contact: string | null;
  opportunity: string | null;
  activity_type: string;
  subject: string;
  description: string;
  activity_date: string;
  created_by: string | null;
  created_by_name?: string;
  lead_name?: string;
  account_name?: string;
  opportunity_title?: string;
}

export interface CRMFollowUp {
  id: string;
  company: string;
  lead: string | null;
  account: string | null;
  opportunity: string | null;
  title: string;
  description: string;
  due_at: string;
  status: "PENDING" | "COMPLETED" | "CANCELLED";
  assigned_to: string | null;
  assigned_to_name?: string;
  completed_at: string | null;
}

export interface ListResponse<T> {
  count?: number;
  results?: T[];
}

function normalizeList<T>(data: T[] | ListResponse<T>): T[] {
  if (Array.isArray(data)) return data;
  return data.results ?? [];
}

async function getList<T>(
  endpoint: string,
  companyId: string,
): Promise<T[]> {
  const response = await api.get(`${BASE}/${endpoint}/`, {
    params: { company_id: companyId },
  });
  return normalizeList<T>(response.data);
}

export async function getCRMAccounts(companyId: string) {
  return getList<CRMAccount>("accounts", companyId);
}

export async function getCRMLeads(companyId: string) {
  return getList<CRMLead>("leads", companyId);
}

export async function getCRMContacts(companyId: string) {
  return getList<CRMContact>("contacts", companyId);
}

export async function getCRMOpportunities(companyId: string) {
  return getList<CRMOpportunity>("opportunities", companyId);
}

export async function getCRMActivities(companyId: string) {
  return getList<CRMActivity>("activities", companyId);
}

export async function getCRMFollowUps(companyId: string) {
  return getList<CRMFollowUp>("follow-ups", companyId);
}

export async function createCRMLead(
  companyId: string,
  payload: Partial<CRMLead>,
) {
  const response = await api.post(`${BASE}/leads/`, {
    ...payload,
    company_id: companyId,
  });
  return response.data as CRMLead;
}

export async function changeCRMLeadStatus(
  leadId: string,
  status: string,
) {
  const response = await api.post(
    `${BASE}/leads/${leadId}/change-status/`,
    { status },
  );
  return response.data as CRMLead;
}

export async function convertCRMLead(
  leadId: string,
  accountType: CRMAccount["account_type"] = "CUSTOMER",
) {
  const response = await api.post(`${BASE}/leads/${leadId}/convert/`, {
    account_type: accountType,
  });
  return response.data as CRMAccount;
}

export async function createCRMAccount(
  companyId: string,
  payload: Partial<CRMAccount>,
) {
  const response = await api.post(`${BASE}/accounts/`, {
    ...payload,
    company_id: companyId,
  });
  return response.data as CRMAccount;
}

export async function createCRMOpportunity(
  companyId: string,
  payload: Partial<CRMOpportunity>,
) {
  const response = await api.post(`${BASE}/opportunities/`, {
    ...payload,
    company_id: companyId,
  });
  return response.data as CRMOpportunity;
}

export async function changeCRMOpportunityStage(
  opportunityId: string,
  stage: string,
  lostReason = "",
) {
  const response = await api.post(
    `${BASE}/opportunities/${opportunityId}/change-stage/`,
    { stage, lost_reason: lostReason },
  );
  return response.data as CRMOpportunity;
}

export async function createCRMFollowUp(
  companyId: string,
  payload: Partial<CRMFollowUp>,
) {
  const response = await api.post(`${BASE}/follow-ups/`, {
    ...payload,
    company_id: companyId,
  });
  return response.data as CRMFollowUp;
}

export async function completeCRMFollowUp(id: string) {
  const response = await api.post(`${BASE}/follow-ups/${id}/complete/`);
  return response.data as CRMFollowUp;
}

export async function cancelCRMFollowUp(id: string) {
  const response = await api.post(`${BASE}/follow-ups/${id}/cancel/`);
  return response.data as CRMFollowUp;
}

export async function createCRMActivity(
  companyId: string,
  payload: Partial<CRMActivity>,
) {
  const response = await api.post(`${BASE}/activities/`, {
    ...payload,
    company_id: companyId,
  });
  return response.data as CRMActivity;
}


export async function createCRMContact(
  companyId: string,
  payload: Partial<CRMContact>,
) {
  const response = await api.post(`${BASE}/contacts/`, {
    ...payload,
    company_id: companyId,
  });
  return response.data as CRMContact;
}
