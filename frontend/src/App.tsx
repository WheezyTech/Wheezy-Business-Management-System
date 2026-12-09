
import {
  BrowserRouter,
  Routes,
  Route,
  Navigate,
  useOutletContext,
} from "react-router-dom";
import { lazy, Suspense } from "react";
import BankReconciliationPage from "./pages/finance/BankReconciliationPage";
import { AuthProvider } from "./auth/AuthContext";
import ProtectedRoute from "./components/ProtectedRoute";
import LoginPage from "./pages/LoginPage";
import EmployeeDashboard from "./pages/EmployeeDashboard";
import EmployeeManagementPage from "./pages/EmployeeManagementPage";
import PayrollDashboard from "./payroll/PayrollDashboard";
import PayrollPeriods from "./payroll/PayrollPeriods";
import PayrollRuns from "./payroll/PayrollRuns";
import MyPayslips from "./payroll/MyPayslips";
import PayrollPayments from "./payroll/PayrollPayments";
import PayrollReconciliation from "./payroll/PayrollReconciliation";
import BankAccountsPage from "./pages/banking/BankAccountsPage";
import BankingDashboardPage from "./pages/banking/BankingDashboardPage";
import BankStatementsPage from "./pages/banking/BankStatementsPage";
import ChartOfAccounts from "./pages/finance/ChartOfAccounts";
import FinanceCompanyRoute from "./pages/finance/FinanceCompanyRoute";
import FinanceDashboardPage from "./pages/finance/FinanceDashboardPage";
import FinanceLayout from "./layouts/FinanceLayout";
import FinancePageRoute from "./pages/finance/FinancePageRoute";
import FinanceReportsPage from "./pages/finance/FinanceReportsPage";
import FiscalPeriods from "./pages/finance/FiscalPeriods";
import JournalManagement from "./pages/finance/JournalManagement";
import CRMDashboardPage from "./pages/crm/CRMDashboardPage";
import CRMWorkspacePage from "./pages/crm/CRMWorkspacePage";

const RoleDashboardPage = lazy(() => import("./pages/RoleDashboardPage"));
const RecruitmentJobsPage = lazy(
  () => import("./pages/recruitment/RecruitmentJobsPage")
);
const RecruitmentApplicationsPage = lazy(
  () => import("./pages/recruitment/RecruitmentApplicationsPage")
);
const InterviewManagementPage = lazy(
  () => import("./pages/recruitment/InterviewManagementPage")
);
const JobOffersPage = lazy(
  () => import("./pages/recruitment/JobOffersPage")
);
const RecruitmentOnboardingPage = lazy(
  () => import("./pages/recruitment/RecruitmentOnboardingPage")
);

function RecruitmentJobsRoute() {
  const companyId = useOutletContext<string>();
  return <RecruitmentJobsPage companyId={companyId} />;
}

function RecruitmentApplicationsRoute() {
  const companyId = useOutletContext<string>();
  return <RecruitmentApplicationsPage companyId={companyId} />;
}

function InterviewManagementRoute() {
  const companyId = useOutletContext<string>();
  return <InterviewManagementPage companyId={companyId} />;
}

function JobOffersRoute() {
  const companyId = useOutletContext<string>();
  return <JobOffersPage companyId={companyId} />;
}

function RecruitmentOnboardingRoute() {
  const companyId = useOutletContext<string>();
  return <RecruitmentOnboardingPage companyId={companyId} />;
}

function AppRoutes() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />

      <Route element={<ProtectedRoute />}>
        <Route
          path="/dashboard"
          element={
            <Suspense fallback={<div className="loading-screen">Loading dashboard...</div>}>
              <RoleDashboardPage />
            </Suspense>
          }
        />
        <Route path="/employee" element={<EmployeeDashboard />} />
        <Route
          path="/admin-dashboard"
          element={<Navigate to="/dashboard" replace />}
        />
        <Route path="/hr" element={<EmployeeManagementPage />} />
        <Route path="/payroll" element={<PayrollDashboard />} />
        <Route path="/payroll/periods" element={<PayrollPeriods />} />
        <Route path="/payroll/runs" element={<PayrollRuns />} />
        <Route path="/payroll/my-payslips" element={<MyPayslips />} />
        <Route path="/payroll/payments" element={<PayrollPayments />} />
        <Route
          path="/payroll/reconciliation"
          element={<PayrollReconciliation />}
        />
        <Route element={<FinanceCompanyRoute />}>
          <Route path="/finance" element={<FinanceLayout />}>
            <Route
              index
              element={<FinancePageRoute page={FinanceDashboardPage} />}
            />
            <Route
              path="accounts"
              element={<FinancePageRoute page={ChartOfAccounts} />}
            />
            <Route
              path="fiscal-years"
              element={<FinancePageRoute page={FiscalPeriods} />}
            />
            <Route
              path="periods"
              element={<FinancePageRoute page={FiscalPeriods} />}
            />
            <Route
              path="journals"
              element={<FinancePageRoute page={JournalManagement} />}
            />
            <Route
              path="reports"
              element={<FinancePageRoute page={FinanceReportsPage} />}
            />
            <Route
              path="bank-reconciliation"
              element={<FinancePageRoute page={BankReconciliationPage} />}
            />
          </Route>
          <Route
            path="/banking"
            element={<FinancePageRoute page={BankingDashboardPage} />}
          />
          <Route
            path="/banking/accounts"
            element={<FinancePageRoute page={BankAccountsPage} />}
          />
          <Route
            path="/banking/statements"
            element={<FinancePageRoute page={BankStatementsPage} />}
          />
          <Route
            path="/crm"
            element={<FinancePageRoute page={CRMDashboardPage} />}
          />
          <Route
            path="/crm/manage"
            element={<FinancePageRoute page={CRMWorkspacePage} />}
          />
          <Route
            path="/recruitment/jobs"
            element={
              <Suspense
                fallback={
                  <div className="loading-screen">
                    Loading vacancy management...
                  </div>
                }
              >
                <RecruitmentJobsRoute />
              </Suspense>
            }
          />
          <Route
            path="/recruitment/applications"
            element={
              <Suspense
                fallback={
                  <div className="loading-screen">
                    Loading recruitment applications...
                  </div>
                }
              >
                <RecruitmentApplicationsRoute />
              </Suspense>
            }
          />
          <Route
            path="/recruitment/interviews"
            element={
              <Suspense
                fallback={
                  <div className="loading-screen">
                    Loading interview management...
                  </div>
                }
              >
                <InterviewManagementRoute />
              </Suspense>
            }
          />
          <Route
            path="/recruitment/offers"
            element={
              <Suspense
                fallback={
                  <div className="loading-screen">Loading job offers...</div>
                }
              >
                <JobOffersRoute />
              </Suspense>
            }
          />
          <Route
            path="/recruitment/onboarding"
            element={
              <Suspense
                fallback={
                  <div className="loading-screen">
                    Loading recruitment onboarding...
                  </div>
                }
              >
                <RecruitmentOnboardingRoute />
              </Suspense>
            }
          />
        </Route>
        <Route
          path="/"
          element={
            <Navigate
              to="/dashboard"
              replace
            />
          }
        />
      </Route>

      <Route path="*" element={<Navigate to="/dashboard" replace />} />
    </Routes>
  );
}

function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <AppRoutes />
      </AuthProvider>
    </BrowserRouter>
  );
}

export default App;
