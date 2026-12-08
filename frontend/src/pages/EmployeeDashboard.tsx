
import { useCallback, useEffect, useState } from "react";
import {
  Clock3,
  CalendarDays,
  LogIn,
  LogOut,
  Timer,
  LogOut as SignOut,
  RefreshCw,
  UserRound,
  FileText,
} from "lucide-react";
import { Link } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";
import api from "../lib/api";

interface Attendance {
  id: string;
  attendance_date: string;
  clock_in: string | null;
  clock_out: string | null;
  status: string;
  late_minutes: number;
  worked_minutes: number;
  overtime_minutes: number;
}

function formatTime(value: string | null) {
  if (!value) return "--:--";

  return new Intl.DateTimeFormat("en-KE", {
    hour: "2-digit",
    minute: "2-digit",
    hour12: true,
    timeZone: "Africa/Nairobi",
  }).format(new Date(value));
}

function formatMinutes(minutes: number) {
  const hours = Math.floor(minutes / 60);
  const remaining = minutes % 60;
  return `${hours}h ${remaining}m`;
}

export default function EmployeeDashboard() {
  const { user, logout } = useAuth();

  const [records, setRecords] = useState<Attendance[]>([]);
  const [loading, setLoading] = useState(true);
  const [actionLoading, setActionLoading] = useState(false);
  const [error, setError] = useState("");

  const today = new Intl.DateTimeFormat("en-CA", {
    timeZone: "Africa/Nairobi",
  }).format(new Date());

  const todayRecord = records.find(
    (record) => record.attendance_date === today
  );

  const loadAttendance = useCallback(async () => {
    try {
      setError("");

      const response = await api.get("/hr/my-attendance/");
      setRecords(response.data);
    } catch (err: any) {
      setError(
        err.response?.data?.detail ||
        "Unable to load your attendance records."
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadAttendance();
  }, [loadAttendance]);

  async function clockIn() {
    setActionLoading(true);
    setError("");

    try {
      await api.post("/hr/my-attendance/clock-in/");
      await loadAttendance();
    } catch (err: any) {
      setError(
        err.response?.data?.detail || "Clock-in failed."
      );
    } finally {
      setActionLoading(false);
    }
  }

  async function clockOut() {
    setActionLoading(true);
    setError("");

    try {
      await api.post("/hr/my-attendance/clock-out/");
      await loadAttendance();
    } catch (err: any) {
      setError(
        err.response?.data?.detail || "Clock-out failed."
      );
    } finally {
      setActionLoading(false);
    }
  }

  const employeeName =
    user?.full_name ||
    `${user?.first_name || ""} ${user?.last_name || ""}`.trim() ||
    user?.email ||
    "Employee";

  return (
    <main className="dashboard-page">
      <header className="topbar">
        <div className="brand">
          <div className="small-brand-mark">
            <UserRound size={20} />
          </div>
          <div>
            <strong>WBMS</strong>
            <span>Employee Portal</span>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <Link
            to="/payroll/my-payslips"
            className="icon-button"
          >
            <FileText size={17} />
            My Payslips
          </Link>
          <button className="logout-button" onClick={logout}>
            <SignOut size={17} />
            Sign out
          </button>
        </div>
      </header>

      <div className="dashboard-content">
        <section className="welcome-section">
          <div>
            <p className="eyebrow">EMPLOYEE SELF-SERVICE</p>
            <h1>Welcome, {employeeName}</h1>
            <p>Manage your daily attendance and working hours.</p>
          </div>

          <div className="date-display">
            <CalendarDays size={18} />
            {new Intl.DateTimeFormat("en-KE", {
              dateStyle: "full",
              timeZone: "Africa/Nairobi",
            }).format(new Date())}
          </div>
        </section>

        {error && <div className="error-message">{error}</div>}

        <section className="attendance-panel">
          <div className="panel-heading">
            <div>
              <h2>Today's attendance</h2>
              <p>Your attendance activity for today.</p>
            </div>

            <button
              className="icon-button"
              onClick={loadAttendance}
              title="Refresh attendance"
            >
              <RefreshCw size={18} />
            </button>
          </div>

          {loading ? (
            <p className="muted">Loading attendance...</p>
          ) : (
            <>
              <div className="status-row">
                <span className="muted">Attendance status</span>
                <span className={`status-badge ${
                  todayRecord?.status?.toLowerCase() || "pending"
                }`}>
                  {todayRecord?.status || "Not clocked in"}
                </span>
              </div>

              <div className="metrics-grid">
                <div className="metric-card">
                  <LogIn />
                  <span>Clock in</span>
                  <strong>{formatTime(todayRecord?.clock_in || null)}</strong>
                </div>

                <div className="metric-card">
                  <LogOut />
                  <span>Clock out</span>
                  <strong>{formatTime(todayRecord?.clock_out || null)}</strong>
                </div>

                <div className="metric-card">
                  <Clock3 />
                  <span>Working time</span>
                  <strong>
                    {formatMinutes(todayRecord?.worked_minutes || 0)}
                  </strong>
                </div>

                <div className="metric-card">
                  <Timer />
                  <span>Overtime</span>
                  <strong>
                    {formatMinutes(todayRecord?.overtime_minutes || 0)}
                  </strong>
                </div>
              </div>

              <div className="attendance-actions">
                <button
                  className="primary-button"
                  onClick={clockIn}
                  disabled={
                    actionLoading ||
                    !!todayRecord?.clock_in
                  }
                >
                  <LogIn size={18} />
                  {actionLoading ? "Processing..." : "Clock in"}
                </button>

                <button
                  className="secondary-button"
                  onClick={clockOut}
                  disabled={
                    actionLoading ||
                    !todayRecord?.clock_in ||
                    !!todayRecord?.clock_out
                  }
                >
                  <LogOut size={18} />
                  Clock out
                </button>
              </div>

              <p className="muted small-note">
                Late minutes today: {todayRecord?.late_minutes || 0}
              </p>
            </>
          )}
        </section>

        <section className="history-panel">
          <div className="panel-heading">
            <div>
              <h2>Attendance history</h2>
              <p>Your recent attendance records.</p>
            </div>
          </div>

          {loading ? (
            <p className="muted">Loading records...</p>
          ) : records.length === 0 ? (
            <p className="empty-state">
              No attendance records are available yet.
            </p>
          ) : (
            <div className="table-wrapper">
              <table>
                <thead>
                  <tr>
                    <th>Date</th>
                    <th>Clock in</th>
                    <th>Clock out</th>
                    <th>Status</th>
                    <th>Worked</th>
                    <th>Overtime</th>
                  </tr>
                </thead>
                <tbody>
                  {records.map((record) => (
                    <tr key={record.id}>
                      <td>{record.attendance_date}</td>
                      <td>{formatTime(record.clock_in)}</td>
                      <td>{formatTime(record.clock_out)}</td>
                      <td>
                        <span className={`status-badge ${record.status.toLowerCase()}`}>
                          {record.status}
                        </span>
                      </td>
                      <td>{formatMinutes(record.worked_minutes)}</td>
                      <td>{formatMinutes(record.overtime_minutes)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      </div>
    </main>
  );
}
