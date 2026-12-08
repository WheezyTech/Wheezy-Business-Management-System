
import { useEffect, useState } from "react";
import {
  Users,
  Search,
  Plus,
  RefreshCw,
  X,
} from "lucide-react";
import api from "../lib/api";

interface Company {
  id: string;
  name: string;
}

interface Department {
  id: string;
  name: string;
}

interface Employee {
  id: string;
  employee_number: string;
  first_name: string;
  last_name: string;
  email: string;
  phone?: string;
  department?: string;
  department_name?: string;
  position?: string;
  position_title?: string;
  employment_status: string;
  date_hired: string;
}

export default function EmployeeManagementPage() {
  const [employees, setEmployees] = useState<Employee[]>([]);
  const [companies, setCompanies] = useState<Company[]>([]);
  const [departments, setDepartments] = useState<Department[]>([]);
  const [search, setSearch] = useState("");
  const [companyFilter, setCompanyFilter] = useState("");
  const [departmentFilter, setDepartmentFilter] = useState("");
  const [loading, setLoading] = useState(true);
  const [showForm, setShowForm] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  const [form, setForm] = useState({
    company: "",
    employee_number: "",
    first_name: "",
    last_name: "",
    email: "",
    phone: "",
    department: "",
    position: "",
    employment_type: "FULL_TIME",
    employment_status: "ACTIVE",
    date_hired: new Date().toISOString().slice(0, 10),
  });

  async function loadData() {
    setLoading(true);
    setError("");

    try {
      const [employeeResponse, companyResponse, departmentResponse] =
        await Promise.all([
          api.get("/hr/employees/"),
          api.get("/organizations/companies/"),
          api.get("/organizations/departments/"),
        ]);

      setEmployees(
        Array.isArray(employeeResponse.data)
          ? employeeResponse.data
          : employeeResponse.data.results || []
      );

      setCompanies(
        Array.isArray(companyResponse.data)
          ? companyResponse.data
          : companyResponse.data.results || []
      );

      setDepartments(
        Array.isArray(departmentResponse.data)
          ? departmentResponse.data
          : departmentResponse.data.results || []
      );
    } catch (err: any) {
      setError(
        err.response?.data?.detail ||
          "Unable to load employee records. Check your API connection and permissions."
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadData();
  }, []);

  function updateForm(
    event: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>
  ) {
    const { name, value } = event.target;
    setForm((previous) => ({ ...previous, [name]: value }));
  }

  async function createEmployee(event: React.FormEvent) {
    event.preventDefault();
    setSaving(true);
    setError("");

    try {
      await api.post("/hr/employees/", {
        ...form,
        department: form.department || null,
        position: form.position || null,
      });

      setShowForm(false);
      setForm({
        company: "",
        employee_number: "",
        first_name: "",
        last_name: "",
        email: "",
        phone: "",
        department: "",
        position: "",
        employment_type: "FULL_TIME",
        employment_status: "ACTIVE",
        date_hired: new Date().toISOString().slice(0, 10),
      });

      await loadData();
    } catch (err: any) {
      const data = err.response?.data;
      setError(
        typeof data === "object"
          ? Object.entries(data)
              .map(([key, value]) => `${key}: ${JSON.stringify(value)}`)
              .join(" | ")
          : "Unable to register employee."
      );
    } finally {
      setSaving(false);
    }
  }

  const filteredEmployees = employees.filter((employee) => {
    const fullName =
      `${employee.first_name} ${employee.last_name}`.toLowerCase();

    const matchesSearch =
      fullName.includes(search.toLowerCase()) ||
      employee.employee_number.toLowerCase().includes(search.toLowerCase()) ||
      employee.email.toLowerCase().includes(search.toLowerCase());

    const matchesDepartment =
      !departmentFilter ||
      employee.department === departmentFilter;

    return matchesSearch && matchesDepartment;
  });

  return (
    <div className="hr-page">
      <header className="hr-header">
        <div>
          <h1>Employee Management</h1>
          <p>Register and manage your company's employees.</p>
        </div>

        <button className="hr-primary-button" onClick={() => setShowForm(true)}>
          <Plus size={18} /> Register Employee
        </button>
      </header>

      {error && <div className="hr-error">{error}</div>}

      <section className="hr-summary">
        <div className="hr-summary-icon">
          <Users size={25} />
        </div>
        <div>
          <span>Total employee records</span>
          <strong>{employees.length}</strong>
        </div>
      </section>

      <section className="hr-toolbar">
        <div className="hr-search">
          <Search size={18} />
          <input
            placeholder="Search name, employee number or email..."
            value={search}
            onChange={(event) => setSearch(event.target.value)}
          />
        </div>

        <select
          value={departmentFilter}
          onChange={(event) => setDepartmentFilter(event.target.value)}
        >
          <option value="">All departments</option>
          {departments.map((department) => (
            <option key={department.id} value={department.id}>
              {department.name}
            </option>
          ))}
        </select>

        <button className="hr-refresh-button" onClick={loadData}>
          <RefreshCw size={17} /> Refresh
        </button>
      </section>

      <section className="hr-table-container">
        {loading ? (
          <p className="hr-empty">Loading employee records...</p>
        ) : filteredEmployees.length === 0 ? (
          <p className="hr-empty">No employee records found.</p>
        ) : (
          <div className="hr-table-scroll">
            <table className="hr-table">
              <thead>
                <tr>
                  <th>Employee No.</th>
                  <th>Employee Name</th>
                  <th>Email</th>
                  <th>Department</th>
                  <th>Position</th>
                  <th>Status</th>
                  <th>Date Hired</th>
                </tr>
              </thead>

              <tbody>
                {filteredEmployees.map((employee) => (
                  <tr key={employee.id}>
                    <td>{employee.employee_number}</td>
                    <td>
                      <strong>
                        {employee.first_name} {employee.last_name}
                      </strong>
                    </td>
                    <td>{employee.email}</td>
                    <td>{employee.department_name || "Not assigned"}</td>
                    <td>{employee.position_title || "Not assigned"}</td>
                    <td>
                      <span className="hr-status">
                        {employee.employment_status}
                      </span>
                    </td>
                    <td>{employee.date_hired}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {showForm && (
        <div className="hr-modal-overlay">
          <div className="hr-modal">
            <div className="hr-modal-heading">
              <div>
                <h2>Register New Employee</h2>
                <p>Enter the employee's basic employment details.</p>
              </div>
              <button onClick={() => setShowForm(false)}>
                <X />
              </button>
            </div>

            <form onSubmit={createEmployee}>
              <label>Company *</label>
              <select
                name="company"
                value={form.company}
                onChange={updateForm}
                required
              >
                <option value="">Select company</option>
                {companies.map((company) => (
                  <option key={company.id} value={company.id}>
                    {company.name}
                  </option>
                ))}
              </select>

              <label>Employee Number *</label>
              <input
                name="employee_number"
                value={form.employee_number}
                onChange={updateForm}
                placeholder="WSI-0002"
                required
              />

              <div className="hr-form-row">
                <div>
                  <label>First Name *</label>
                  <input
                    name="first_name"
                    value={form.first_name}
                    onChange={updateForm}
                    required
                  />
                </div>
                <div>
                  <label>Last Name *</label>
                  <input
                    name="last_name"
                    value={form.last_name}
                    onChange={updateForm}
                    required
                  />
                </div>
              </div>

              <label>Email *</label>
              <input
                type="email"
                name="email"
                value={form.email}
                onChange={updateForm}
                required
              />

              <label>Phone</label>
              <input
                name="phone"
                value={form.phone}
                onChange={updateForm}
              />

              <label>Department</label>
              <select
                name="department"
                value={form.department}
                onChange={updateForm}
              >
                <option value="">Select department</option>
                {departments
                  .filter((item: any) => !form.company || item.company === form.company)
                  .map((department) => (
                    <option key={department.id} value={department.id}>
                      {department.name}
                    </option>
                  ))}
              </select>

              <label>Position ID</label>
              <input
                name="position"
                value={form.position}
                onChange={updateForm}
                placeholder="Select a position ID from the API for now"
              />

              <label>Employment Type</label>
              <select
                name="employment_type"
                value={form.employment_type}
                onChange={updateForm}
              >
                <option value="FULL_TIME">Full time</option>
                <option value="PART_TIME">Part time</option>
                <option value="CONTRACT">Contract</option>
                <option value="CASUAL">Casual</option>
                <option value="INTERN">Intern</option>
              </select>

              <label>Employment Status</label>
              <select
                name="employment_status"
                value={form.employment_status}
                onChange={updateForm}
              >
                <option value="ACTIVE">Active</option>
                <option value="ON_LEAVE">On leave</option>
                <option value="SUSPENDED">Suspended</option>
                <option value="TERMINATED">Terminated</option>
              </select>

              <label>Date Hired *</label>
              <input
                type="date"
                name="date_hired"
                value={form.date_hired}
                onChange={updateForm}
                required
              />

              <div className="hr-form-actions">
                <button
                  type="button"
                  className="hr-cancel-button"
                  onClick={() => setShowForm(false)}
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="hr-primary-button"
                  disabled={saving}
                >
                  {saving ? "Saving..." : "Register Employee"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
