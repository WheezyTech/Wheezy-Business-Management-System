import type { WBMSUser } from "./AuthContext";

export const ROLE_DASHBOARD_PRIORITY = [
  "SUPER_ADMIN",
  "CEO",
  "COO",
  "FINANCE_MANAGER",
  "HR_MANAGER",
  "PROJECT_MANAGER",
  "SALES_MANAGER",
  "ACCOUNTANT",
  "HR_OFFICER",
  "CYBERSECURITY_ANALYST",
  "NETWORK_ENGINEER",
  "DATABASE_ADMIN",
  "IT_SUPPORT",
  "SOFTWARE_ENGINEER",
  "SUPPORT_AGENT",
  "CLIENT_ADMIN",
  "CLIENT_USER",
  "EMPLOYEE",
] as const;

export type DashboardRoleCode = (typeof ROLE_DASHBOARD_PRIORITY)[number];

export function getPrimaryDashboardRole(
  user: Pick<WBMSUser, "roles" | "role_assignments"> | null
): DashboardRoleCode | null {
  if (!user) return null;

  const assignedRoles = new Set([
    ...(user.roles ?? []),
    ...(user.role_assignments ?? []).map(
      (assignment) => assignment.role_code
    ),
  ]);

  return (
    ROLE_DASHBOARD_PRIORITY.find((role) => assignedRoles.has(role)) ?? null
  );
}
