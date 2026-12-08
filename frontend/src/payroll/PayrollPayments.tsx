
import { useEffect, useState } from "react";
import {
  RefreshCw,
  Plus,
  CheckCircle,
  Clock,
  AlertCircle,
} from "lucide-react";
import api from "../lib/api";

interface Payslip {
  id: string;
  employee: string;
  employee_number: string;
  employee_name: string;
  payslip_number: string;
  period_name: string;
  net_pay: string;
  currency: string;
  payroll_run: string;
  status: string;
}

interface Payment {
  id: string;
  payslip: string;
  payslip_number: string;
  amount: string;
  method: string;
  reference: string;
  transaction_date: string;
  status: string;
}

export default function PayrollPayments() {
  const [payslips, setPayslips] = useState<Payslip[]>([]);
  const [payments, setPayments] = useState<Payment[]>([]);
  const [selectedPayslip, setSelectedPayslip] = useState("");
  const [method, setMethod] = useState("BANK");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  async function loadData() {
    setLoading(true);
    setError("");

    try {
      const [slipResponse, paymentResponse] = await Promise.all([
        api.get("/payroll/payslips/"),
        api.get("/payroll/payments/"),
      ]);

      const slipData = slipResponse.data;
      const paymentData = paymentResponse.data;

      setPayslips(
        Array.isArray(slipData)
          ? slipData
          : slipData.results || []
      );

      setPayments(
        Array.isArray(paymentData)
          ? paymentData
          : paymentData.results || []
      );
    } catch (err: any) {
      setError(
        err.response?.data?.detail ||
        "Unable to load payroll payments."
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadData();
  }, []);

  const paidPayslipIds = new Set(
    payments.map((payment) => payment.payslip)
  );

  const unpaidPayslips = payslips.filter(
    (slip) =>
      ["APPROVED", "PAID"].includes(slip.status) &&
      !paidPayslipIds.has(slip.id)
  );

  const money = (amount: string) =>
    new Intl.NumberFormat("en-KE", {
      style: "currency",
      currency: "KES",
      minimumFractionDigits: 2,
    }).format(Number(amount || 0));

  async function createPayment() {
    const slip = unpaidPayslips.find(
      (item) => item.id === selectedPayslip
    );

    if (!slip) {
      setError("Select an eligible employee payslip.");
      return;
    }

    setSaving(true);
    setError("");
    setSuccess("");

    try {
      await api.post("/payroll/payments/", {
        payslip: slip.id,
        amount: slip.net_pay,
        method,
      });

      setSelectedPayslip("");
      setSuccess("Payment record created as PENDING.");
      await loadData();
    } catch (err: any) {
      const data = err.response?.data;
      setError(
        data?.detail ||
        JSON.stringify(data) ||
        "Unable to create payment record."
      );
    } finally {
      setSaving(false);
    }
  }

  async function updateStatus(
    payment: Payment,
    newStatus: string
  ) {
    let reference = payment.reference || "";

    if (newStatus === "COMPLETED") {
      const entered = window.prompt(
        "Enter the verified bank or M-Pesa transaction reference:"
      );

      if (!entered?.trim()) return;
      reference = entered.trim();
    }

    if (
      !window.confirm(
        `Change payment status to ${newStatus}?`
      )
    ) return;

    setError("");
    setSuccess("");

    try {
      await api.post(
        `/payroll/payments/${payment.id}/status/`,
        {
          status: newStatus,
          reference,
        }
      );

      setSuccess(`Payment updated to ${newStatus}.`);
      await loadData();
    } catch (err: any) {
      setError(
        err.response?.data?.detail ||
        JSON.stringify(err.response?.data) ||
        "Unable to update payment."
      );
    }
  }

  if (loading) {
    return <div className="p-6">Loading payment records...</div>;
  }

  return (
    <div className="space-y-6 p-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">
            Payroll Payments
          </h1>
          <p className="text-gray-500">
            Record and reconcile employee salary payments.
          </p>
        </div>

        <button
          onClick={loadData}
          className="flex items-center gap-2 rounded-lg border px-4 py-2"
        >
          <RefreshCw size={16} /> Refresh
        </button>
      </div>

      {error && (
        <div className="rounded-lg bg-red-100 p-3 text-red-700">
          {error}
        </div>
      )}

      {success && (
        <div className="rounded-lg bg-green-100 p-3 text-green-700">
          {success}
        </div>
      )}

      <section className="space-y-4 rounded-xl border bg-white p-5">
        <h2 className="font-semibold">Create payment record</h2>

        <div className="grid gap-4 md:grid-cols-2">
          <div>
            <label className="mb-2 block text-sm font-medium">
              Approved employee payslip
            </label>

            <select
              value={selectedPayslip}
              onChange={(event) =>
                setSelectedPayslip(event.target.value)
              }
              className="w-full rounded-lg border p-3"
            >
              <option value="">Select payslip</option>

              {unpaidPayslips.map((slip) => (
                <option key={slip.id} value={slip.id}>
                  {slip.employee_name} — {slip.period_name} —{" "}
                  {money(slip.net_pay)}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="mb-2 block text-sm font-medium">
              Payment method
            </label>

            <select
              value={method}
              onChange={(event) => setMethod(event.target.value)}
              className="w-full rounded-lg border p-3"
            >
              <option value="BANK">Bank transfer</option>
              <option value="MPESA">M-Pesa</option>
              <option value="CASH">Cash</option>
              <option value="OTHER">Other</option>
            </select>
          </div>
        </div>

        <button
          onClick={createPayment}
          disabled={saving || !selectedPayslip}
          className="flex items-center gap-2 rounded-lg bg-blue-600 px-5 py-3 text-white disabled:opacity-50"
        >
          <Plus size={17} />
          {saving ? "Creating..." : "Create payment record"}
        </button>

        {unpaidPayslips.length === 0 && (
          <p className="text-sm text-gray-500">
            No eligible unpaid payslips are currently available.
          </p>
        )}
      </section>

      <section className="overflow-hidden rounded-xl border bg-white">
        <div className="border-b p-5">
          <h2 className="font-semibold">Payment history</h2>
        </div>

        {payments.length === 0 ? (
          <p className="p-6 text-gray-500">
            No payment records found.
          </p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-gray-50">
                <tr>
                  <th className="p-4">Payslip</th>
                  <th className="p-4">Amount</th>
                  <th className="p-4">Method</th>
                  <th className="p-4">Reference</th>
                  <th className="p-4">Status</th>
                  <th className="p-4">Action</th>
                </tr>
              </thead>

              <tbody>
                {payments.map((payment) => (
                  <tr key={payment.id} className="border-t">
                    <td className="p-4">
                      {payment.payslip_number}
                    </td>

                    <td className="p-4 font-semibold">
                      {money(payment.amount)}
                    </td>

                    <td className="p-4">{payment.method}</td>

                    <td className="p-4">
                      {payment.reference || "Not recorded"}
                    </td>

                    <td className="p-4">
                      <PaymentStatus status={payment.status} />
                    </td>

                    <td className="p-4">
                      <div className="flex flex-wrap gap-2">
                        {payment.status === "PENDING" && (
                          <button
                            onClick={() =>
                              updateStatus(payment, "PROCESSING")
                            }
                            className="rounded-lg bg-blue-600 px-3 py-2 text-white"
                          >
                            Start
                          </button>
                        )}

                        {payment.status === "PROCESSING" && (
                          <>
                            <button
                              onClick={() =>
                                updateStatus(payment, "COMPLETED")
                              }
                              className="rounded-lg bg-green-600 px-3 py-2 text-white"
                            >
                              Complete
                            </button>

                            <button
                              onClick={() =>
                                updateStatus(payment, "FAILED")
                              }
                              className="rounded-lg bg-red-600 px-3 py-2 text-white"
                            >
                              Failed
                            </button>
                          </>
                        )}

                        {payment.status === "FAILED" && (
                          <button
                            onClick={() =>
                              updateStatus(payment, "PROCESSING")
                            }
                            className="rounded-lg border px-3 py-2"
                          >
                            Retry
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}

function PaymentStatus({ status }: { status: string }) {
  const config: Record<string, { icon: React.ReactNode; style: string }> = {
    PENDING: {
      icon: <Clock size={14} />,
      style: "bg-yellow-100 text-yellow-800",
    },
    PROCESSING: {
      icon: <RefreshCw size={14} />,
      style: "bg-blue-100 text-blue-800",
    },
    COMPLETED: {
      icon: <CheckCircle size={14} />,
      style: "bg-green-100 text-green-800",
    },
    FAILED: {
      icon: <AlertCircle size={14} />,
      style: "bg-red-100 text-red-800",
    },
  };

  const item = config[status] || config.PENDING;

  return (
    <span className={`inline-flex items-center gap-1 rounded-full px-3 py-1 ${item.style}`}>
      {item.icon}
      {status}
    </span>
  );
}
