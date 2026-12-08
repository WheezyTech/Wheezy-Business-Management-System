
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import BankReconciliationPage from "./pages/finance/BankReconciliationPage";
import { AuthProvider, useAuth } from "./auth/AuthContext";
import ProtectedRoute from "./components/ProtectedRoute";
import LoginPage from "./pages/LoginPage";
import AdminDashboard from "./pages/AdminDashboard";
import EmployeeDashboard from "./pages/EmployeeDashboard";
import EmployeeManagementPage from "./pages/EmployeeManagementPage";
import PayrollDashboard from "./payroll/PayrollDashboard";
import PayrollPeriods from "./payroll/PayrollPeriods";
import PayrollRuns from "./payroll/PayrollRuns";
import MyPayslips from "./payroll/MyPayslips";
import PayrollPayments from "./payroll/PayrollPayments";
import PayrollReconciliation from "./payroll/PayrollReconciliation";
import BankingDashboardPage from "./pages/banking/BankingDashboardPage";
import ChartOfAccounts from "./pages/finance/ChartOfAccounts";
import FinanceCompanyRoute from "./pages/finance/FinanceCompanyRoute";
import FinanceDashboardPage from "./pages/finance/FinanceDashboardPage";
import FinanceLayout from "./layouts/FinanceLayout";
import FinancePageRoute from "./pages/finance/FinancePageRoute";
import FinanceReportsPage from "./pages/finance/FinanceReportsPage";
import FiscalPeriods from "./pages/finance/FiscalPeriods";
import JournalManagement from "./pages/finance/JournalManagement";

function AppRoutes() {
  const { user } = useAuth();

  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />

      <Route element={<ProtectedRoute />}>
        <Route path="/employee" element={<EmployeeDashboard />} />
        <Route path="/admin-dashboard" element={<AdminDashboard />} />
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
        </Route>
        <Route
          path="/"
          element={
            <Navigate
              to={user?.is_staff ? "/admin-dashboard" : "/employee"}
              replace
            />
          }
        />
      </Route>

      <Route path="*" element={<Navigate to="/employee" replace />} />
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
