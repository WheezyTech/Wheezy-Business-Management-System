import { useEffect, useState } from "react";
import { Outlet } from "react-router-dom";
import axios from "axios";
import api from "../../lib/api";

interface Company {
  id: string;
  name: string;
}

export default function FinanceCompanyRoute() {
  const [companies, setCompanies] = useState<Company[]>([]);
  const [activeCompanyId, setActiveCompanyId] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;

    async function loadCompanies() {
      try {
        const response = await api.get("/organizations/companies/");
        const companyData = response.data;

        if (active) {
          setCompanies(
            Array.isArray(companyData)
              ? companyData
              : companyData.results || []
          );
        }
      } catch (err: unknown) {
        if (active) {
          const detail = axios.isAxiosError(err)
            ? err.response?.data?.detail
            : undefined;
          setError(
            typeof detail === "string"
              ? detail
              : "Unable to load companies."
          );
        }
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    }

    loadCompanies();

    return () => {
      active = false;
    };
  }, []);

  if (loading) {
    return <p className="p-6">Loading companies...</p>;
  }

  return (
    <>
      <div className="border-b bg-white px-6 py-4">
        <label className="flex max-w-md items-center gap-3">
          <span className="shrink-0 font-medium">Company</span>
          <select
            value={activeCompanyId}
            onChange={(event) => setActiveCompanyId(event.target.value)}
            className="w-full rounded-lg border p-2"
          >
            <option value="">Select a company</option>
            {companies.map((company) => (
              <option key={company.id} value={company.id}>
                {company.name}
              </option>
            ))}
          </select>
        </label>
        {error && <p className="mt-2 text-sm text-red-700">{error}</p>}
        {!error && companies.length === 0 && (
          <p className="mt-2 text-sm text-slate-600">
            No companies are available for your account.
          </p>
        )}
      </div>

      {activeCompanyId && <Outlet context={activeCompanyId} />}
    </>
  );
}
