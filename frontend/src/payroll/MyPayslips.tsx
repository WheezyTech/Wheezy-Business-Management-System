
import { useEffect, useMemo, useState } from "react";
import {
  FileText,
  Printer,
  RefreshCw,
  Search,
  Wallet,
} from "lucide-react";
import api from "../lib/api";

interface PayslipLine {
  id: string;
  line_type: string;
  code: string;
  description: string;
  amount: string;
  taxable: boolean;
}

interface Payslip {
  id: string;
  payslip_number: string;
  employee_name: string;
  employee_number: string;
  period_name: string;
  currency: string;
  basic_salary: string;
  gross_pay: string;
  taxable_pay: string;
  statutory_deductions: string;
  other_deductions: string;
  total_deductions: string;
  net_pay: string;
  status: string;
  issued_at: string;
  lines: PayslipLine[];
}

export default function MyPayslips() {
  const [payslips, setPayslips] = useState<Payslip[]>([]);
  const [selected, setSelected] = useState<Payslip | null>(null);
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  async function loadPayslips() {
    setLoading(true);
    setError("");

    try {
      const response = await api.get("/payroll/payslips/");
      const data = response.data;

      setPayslips(
        Array.isArray(data) ? data : data.results || []
      );
    } catch (err: any) {
      setError(
        err.response?.data?.detail ||
        "Unable to load your payslips."
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadPayslips();
  }, []);

  const filteredPayslips = useMemo(() => {
    const term = search.toLowerCase();

    return payslips.filter((payslip) =>
      `${payslip.period_name} ${payslip.payslip_number}`
        .toLowerCase()
        .includes(term)
    );
  }, [payslips, search]);

  function money(value: string, currency: string) {
    return new Intl.NumberFormat("en-KE", {
      style: "currency",
      currency: currency || "KES",
      minimumFractionDigits: 2,
    }).format(Number(value || 0));
  }

  function printPayslip() {
    if (!selected) return;

    window.print();
  }

  if (loading) {
    return <div className="p-6">Loading your payslips...</div>;
  }

  return (
    <div className="space-y-6 p-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">My Payslips</h1>
          <p className="text-gray-500">
            View your salary history and download printable copies.
          </p>
        </div>

        <button
          onClick={loadPayslips}
          className="flex items-center gap-2 rounded-lg border px-4 py-2"
        >
          <RefreshCw size={16} />
          Refresh
        </button>
      </div>

      {error && (
        <div className="rounded-lg bg-red-100 p-3 text-red-700">
          {error}
        </div>
      )}

      <div className="relative max-w-md">
        <Search
          size={18}
          className="absolute left-3 top-3 text-gray-400"
        />
        <input
          value={search}
          onChange={(event) => setSearch(event.target.value)}
          placeholder="Search by period or payslip number"
          className="w-full rounded-lg border py-2.5 pl-10 pr-3"
        />
      </div>

      {!selected ? (
        <section className="overflow-hidden rounded-xl border bg-white">
          <div className="border-b p-5">
            <h2 className="font-semibold">Salary history</h2>
          </div>

          {filteredPayslips.length === 0 ? (
            <div className="p-10 text-center text-gray-500">
              <FileText size={36} className="mx-auto mb-3" />
              No payslips found.
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="bg-gray-50">
                  <tr>
                    <th className="p-4">Payroll period</th>
                    <th className="p-4">Payslip number</th>
                    <th className="p-4">Gross pay</th>
                    <th className="p-4">Net pay</th>
                    <th className="p-4">Status</th>
                    <th className="p-4">Action</th>
                  </tr>
                </thead>

                <tbody>
                  {filteredPayslips.map((payslip) => (
                    <tr key={payslip.id} className="border-t">
                      <td className="p-4 font-medium">
                        {payslip.period_name}
                      </td>
                      <td className="p-4">
                        {payslip.payslip_number}
                      </td>
                      <td className="p-4">
                        {money(payslip.gross_pay, payslip.currency)}
                      </td>
                      <td className="p-4 font-semibold">
                        {money(payslip.net_pay, payslip.currency)}
                      </td>
                      <td className="p-4">
                        {payslip.status}
                      </td>
                      <td className="p-4">
                        <button
                          onClick={() => setSelected(payslip)}
                          className="rounded-lg bg-blue-600 px-3 py-2 text-white"
                        >
                          View payslip
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      ) : (
        <section className="rounded-xl border bg-white p-6">
          <div className="mb-6 flex flex-wrap items-center justify-between gap-3 print:hidden">
            <button
              onClick={() => setSelected(null)}
              className="rounded-lg border px-4 py-2"
            >
              Back to payslips
            </button>

            <button
              onClick={printPayslip}
              className="flex items-center gap-2 rounded-lg bg-blue-600 px-4 py-2 text-white"
            >
              <Printer size={17} />
              Print / Save PDF
            </button>
          </div>

          <div id="payslip-print-area" className="mx-auto max-w-3xl">
            <div className="mb-6 border-b pb-5 text-center">
              <h2 className="text-2xl font-bold">
                WHEEZY SYSTEMS AND INNOVATIONS
              </h2>
              <p className="mt-2 text-gray-500">
                EMPLOYEE PAYSLIP
              </p>
              <p className="mt-3 font-semibold">
                {selected.period_name}
              </p>
            </div>

            <div className="mb-6 grid gap-4 sm:grid-cols-2">
              <div>
                <p className="text-sm text-gray-500">Employee</p>
                <p className="font-semibold">
                  {selected.employee_name}
                </p>
              </div>

              <div>
                <p className="text-sm text-gray-500">
                  Employee number
                </p>
                <p className="font-semibold">
                  {selected.employee_number}
                </p>
              </div>

              <div>
                <p className="text-sm text-gray-500">
                  Payslip number
                </p>
                <p className="font-semibold">
                  {selected.payslip_number}
                </p>
              </div>

              <div>
                <p className="text-sm text-gray-500">
                  Issue date
                </p>
                <p className="font-semibold">
                  {selected.issued_at
                    ? new Date(selected.issued_at).toLocaleDateString()
                    : "Not issued"}
                </p>
              </div>
            </div>

            <h3 className="mb-3 font-semibold">
              Earnings and deductions
            </h3>

            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="bg-gray-50">
                  <tr>
                    <th className="p-3">Description</th>
                    <th className="p-3">Type</th>
                    <th className="p-3 text-right">Amount</th>
                  </tr>
                </thead>

                <tbody>
                  <tr className="border-t">
                    <td className="p-3">Basic salary</td>
                    <td className="p-3">Earning</td>
                    <td className="p-3 text-right">
                      {money(selected.basic_salary, selected.currency)}
                    </td>
                  </tr>

                  {selected.lines.map((line) => (
                    <tr key={line.id} className="border-t">
                      <td className="p-3">
                        {line.description}
                      </td>
                      <td className="p-3">
                        {line.line_type.replaceAll("_", " ")}
                      </td>
                      <td className="p-3 text-right">
                        {money(line.amount, selected.currency)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div className="mt-6 space-y-3 border-t pt-5">
              <AmountRow
                label="Gross pay"
                amount={money(selected.gross_pay, selected.currency)}
              />
              <AmountRow
                label="Taxable pay"
                amount={money(selected.taxable_pay, selected.currency)}
              />
              <AmountRow
                label="Statutory deductions"
                amount={money(
                  selected.statutory_deductions,
                  selected.currency
                )}
              />
              <AmountRow
                label="Other deductions"
                amount={money(
                  selected.other_deductions,
                  selected.currency
                )}
              />
              <AmountRow
                label="Total deductions"
                amount={money(
                  selected.total_deductions,
                  selected.currency
                )}
              />

              <div className="flex items-center justify-between border-t pt-4 text-lg font-bold">
                <span>NET PAY</span>
                <span className="text-green-700">
                  {money(selected.net_pay, selected.currency)}
                </span>
              </div>
            </div>

            <div className="mt-8 border-t pt-4 text-center text-xs text-gray-500">
              <Wallet size={18} className="mx-auto mb-2" />
              This is a confidential employee payroll document.
            </div>
          </div>
        </section>
      )}
    </div>
  );
}

function AmountRow({
  label,
  amount,
}: {
  label: string;
  amount: string;
}) {
  return (
    <div className="flex justify-between gap-4">
      <span className="text-gray-600">{label}</span>
      <span className="font-medium">{amount}</span>
    </div>
  );
}
