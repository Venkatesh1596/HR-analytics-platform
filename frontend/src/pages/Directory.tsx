import React, { useState, useEffect, useRef } from "react";
import { AgGridReact } from "ag-grid-react";
import { ModuleRegistry, AllCommunityModule } from "ag-grid-community";
import type { ColDef } from "ag-grid-community";
import { 
  Search, Plus, Filter, Trash2, Edit2, ShieldAlert,
  ChevronLeft, ChevronRight, X, AlertTriangle 
} from "lucide-react";
import { motion, AnimatePresence } from "framer-motion";
import { API_BASE_URL } from "../config";

import "ag-grid-community/styles/ag-grid.css";
import "ag-grid-community/styles/ag-theme-alpine.css";

ModuleRegistry.registerModules([AllCommunityModule]);

interface EmployeeRecord {
  id: number;
  employee_code: string;
  first_name: string;
  last_name: string;
  email: string;
  phone: string;
  gender: string;
  age: number;
  hire_date: string;
  salary: number;
  status: string;
  overtime: string;
  attrition: string;
  department: string;
  job_role: string;
  performance_rating?: number;
  engagement_score?: number;
}

export default function Directory() {
  const [employees, setEmployees] = useState<EmployeeRecord[]>([]);
  const [loading, setLoading] = useState(true);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  const [deptFilter, setDeptFilter] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  
  const [departments, setDepartments] = useState<{ id: number; name: string }[]>([]);
  const [designations, setDesignations] = useState<{ id: number; title: string; department_id: number }[]>([]);

  // Modals state
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [editingEmp, setEditingEmp] = useState<EmployeeRecord | null>(null);
  
  // Form fields
  const [code, setCode] = useState("");
  const [first, setFirst] = useState("");
  const [last, setLast] = useState("");
  const [email, setEmail] = useState("");
  const [phone, setPhone] = useState("");
  const [gender, setGender] = useState("Male");
  const [age, setAge] = useState(30);
  const [salary, setSalary] = useState(60000);
  const [deptId, setDeptId] = useState<number | "">("");
  const [desgId, setDesgId] = useState<number | "">("");
  const [overtime, setOvertime] = useState("No");
  const [statusVal, setStatusVal] = useState("Active");
  const [attritionVal, setAttritionVal] = useState("No");

  const token = localStorage.getItem("token");
  const userStr = localStorage.getItem("user");
  const user = userStr ? JSON.parse(userStr) : null;
  const isSuperAdmin = user?.role === "Super Admin";
  const canModify = ["Super Admin", "HR Manager"].includes(user?.role || "");

  const gridRef = useRef<AgGridReact>(null);

  const fetchFilters = async () => {
    try {
      const dResponse = await fetch(`${API_BASE_URL}/api/departments`);
      const dgResponse = await fetch(`${API_BASE_URL}/api/designations`);
      if (dResponse.ok) setDepartments(await dResponse.json());
      if (dgResponse.ok) setDesignations(await dgResponse.json());
    } catch (e) {
      console.error(e);
    }
  };

  const fetchEmployees = async () => {
    setLoading(true);
    try {
      let url = `${API_BASE_URL}/api/employees?page=${page}&limit=25&sort_by=employee_code`;
      if (search) url += `&search=${encodeURIComponent(search)}`;
      if (deptFilter) url += `&department_id=${deptFilter}`;
      if (statusFilter) url += `&status=${statusFilter}`;
      
      const response = await fetch(url, {
        headers: {
          Authorization: `Bearer ${token}`
        }
      });
      if (response.ok) {
        const json = await response.json();
        setEmployees(json.items);
        setTotal(json.total);
      } else if (response.status === 401) {
        localStorage.removeItem("token");
        localStorage.removeItem("refresh_token");
        localStorage.removeItem("user");
        window.location.href = "/login";
      }
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchFilters();
  }, []);

  useEffect(() => {
    fetchEmployees();
  }, [page, search, deptFilter, statusFilter]);

  const handleDelete = async (id: number) => {
    if (!window.confirm("Are you sure you want to delete this employee? This action is permanent.")) return;
    try {
      const response = await fetch(`${API_BASE_URL}/api/employees/${id}`, {
        method: "DELETE",
        headers: {
          Authorization: `Bearer ${token}`
        }
      });
      if (response.ok) {
        fetchEmployees();
      } else {
        const err = await response.json();
        alert(err.detail || "Deletion failed");
      }
    } catch (e) {
      console.error(e);
    }
  };

  const handleEditOpen = (emp: EmployeeRecord) => {
    setEditingEmp(emp);
    setCode(emp.employee_code);
    setFirst(emp.first_name);
    setLast(emp.last_name);
    setEmail(emp.email);
    setPhone(emp.phone || "");
    setGender(emp.gender || "Male");
    setAge(emp.age || 30);
    setSalary(emp.salary || 60000);
    setOvertime(emp.overtime || "No");
    setStatusVal(emp.status || "Active");
    setAttritionVal(emp.attrition || "No");
    
    // Find department/designation match IDs
    const matchedDept = departments.find(d => d.name === emp.department);
    const matchedDesg = designations.find(
      dg => dg.title === emp.job_role && (!matchedDept || dg.department_id === matchedDept.id)
    );
    setDeptId(matchedDept ? matchedDept.id : "");
    setDesgId(matchedDesg ? matchedDesg.id : "");
    
    setIsModalOpen(true);
  };

  const handleCreateOpen = () => {
    setEditingEmp(null);
    setCode("");
    setFirst("");
    setLast("");
    setEmail("");
    setPhone("");
    setGender("Male");
    setAge(30);
    setSalary(60000);
    setDeptId("");
    setDesgId("");
    setOvertime("No");
    setStatusVal("Active");
    setAttritionVal("No");
    setIsModalOpen(true);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const payload = {
      employee_code: code,
      first_name: first,
      last_name: last,
      email,
      phone,
      gender,
      age: Number(age),
      hire_date: editingEmp ? editingEmp.hire_date : new Date().toISOString().split("T")[0],
      department_id: deptId ? Number(deptId) : null,
      designation_id: desgId ? Number(desgId) : null,
      salary: Number(salary),
      overtime,
      status: statusVal,
      attrition: attritionVal
    };

    try {
      let response;
      if (editingEmp) {
        response = await fetch(`${API_BASE_URL}/api/employees/${editingEmp.id}`, {
          method: "PUT",
          headers: {
            "Content-Type": "application/json",
            Authorization: `Bearer ${token}`
          },
          body: JSON.stringify(payload)
        });
      } else {
        response = await fetch(`${API_BASE_URL}/api/employees`, {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            Authorization: `Bearer ${token}`
          },
          body: JSON.stringify(payload)
        });
      }

      if (response.ok) {
        setIsModalOpen(false);
        fetchEmployees();
      } else {
        const err = await response.json();
        alert(err.detail || "Submission failed");
      }
    } catch (err) {
      console.error(err);
    }
  };

  // Define AG Grid Column structure
  const columnDefs: ColDef[] = [
    { field: "employee_code", headerName: "ID", width: 110, sortable: true },
    { 
      headerName: "Full Name", 
      valueGetter: (params) => `${params.data.first_name} ${params.data.last_name}`,
      width: 180,
      sortable: true
    },
    { field: "email", headerName: "Email Address", width: 220 },
    { field: "department", headerName: "Department", width: 140, sortable: true },
    { field: "job_role", headerName: "Designation", width: 150, sortable: true },
    { 
      field: "salary", 
      headerName: "Salary ($)", 
      valueFormatter: (params) => params.value ? `$${Math.round(params.value).toLocaleString()}` : "N/A",
      width: 130, 
      sortable: true 
    },
    { 
      field: "engagement_score", 
      headerName: "Engagement", 
      valueFormatter: (params) => params.value ? `${params.value}%` : "N/A",
      width: 120, 
      sortable: true 
    },
    {
      field: "status",
      headerName: "Status",
      cellRenderer: (params: any) => (
        <span className={`px-2.5 py-1 rounded-full text-[10px] font-bold tracking-wide uppercase ${
          params.value === "Active" ? "bg-emerald-500/10 text-emerald-500" : "bg-slate-500/10 text-slate-500"
        }`}>
          {params.value}
        </span>
      ),
      width: 110
    },
    {
      headerName: "Actions",
      cellRenderer: (params: any) => (
        <div className="flex items-center gap-2 mt-1">
          <button 
            disabled={!canModify}
            onClick={() => handleEditOpen(params.data)}
            className="p-1 text-slate-400 hover:text-primary transition disabled:opacity-50"
          >
            <Edit2 className="w-4 h-4" />
          </button>
          <button 
            disabled={!isSuperAdmin}
            onClick={() => handleDelete(params.data.id)}
            className="p-1 text-slate-400 hover:text-red-500 transition disabled:opacity-50"
          >
            <Trash2 className="w-4 h-4" />
          </button>
        </div>
      ),
      width: 110
    }
  ];

  return (
    <div className="space-y-6">
      
      {/* Header Panel */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold tracking-tight">Employee Directory</h2>
          <p className="text-sm text-slate-400">View and administer records of organizational headcount</p>
        </div>
        
        {canModify && (
          <button 
            onClick={handleCreateOpen}
            className="px-4 py-2.5 rounded-xl bg-primary text-primary-foreground font-semibold hover:brightness-110 shadow-lg shadow-primary/20 hover-scale text-xs flex items-center gap-2"
          >
            <Plus className="w-4 h-4" />
            Add Employee
          </button>
        )}
      </div>

      {/* Filters Area */}
      <div className="glass-card p-4 flex flex-wrap items-center justify-between gap-4">
        <div className="flex flex-wrap items-center gap-3 flex-1">
          {/* Search bar */}
          <div className="relative w-64">
            <Search className="absolute left-3 top-2.5 w-4 h-4 text-slate-400" />
            <input 
              type="text"
              placeholder="Search ID, name, or email..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="w-full bg-slate-100 dark:bg-slate-900 border border-slate-200/50 dark:border-slate-800/50 rounded-xl py-2 pl-9 pr-4 text-xs outline-none focus:border-primary transition"
            />
          </div>

          <div className="h-6 w-px bg-slate-200 dark:bg-slate-800 hidden sm:block" />

          {/* Department Filter */}
          <div className="flex items-center gap-2">
            <Filter className="w-3.5 h-3.5 text-slate-400" />
            <select
              value={deptFilter}
              onChange={(e) => setDeptFilter(e.target.value)}
              className="bg-slate-100 dark:bg-slate-900 border border-slate-200/50 dark:border-slate-800/50 rounded-xl py-2 px-3 text-xs outline-none focus:border-primary"
            >
              <option value="">All Departments</option>
              {departments.map(d => (
                <option key={d.id} value={d.id}>{d.name}</option>
              ))}
            </select>
          </div>

          {/* Status Filter */}
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="bg-slate-100 dark:bg-slate-900 border border-slate-200/50 dark:border-slate-800/50 rounded-xl py-2 px-3 text-xs outline-none focus:border-primary"
          >
            <option value="">All Statuses</option>
            <option value="Active">Active</option>
            <option value="Inactive">Inactive</option>
          </select>
        </div>

        <div className="text-xs font-semibold text-slate-400">
          Showing {employees.length} of {total} employees
        </div>
      </div>

      {/* Grid container with glassmorphism */}
      <div className="glass-card p-4 overflow-hidden">
        <div className="ag-theme-alpine-dark w-full h-[580px]">
          <AgGridReact
            ref={gridRef}
            theme="legacy"
            rowData={employees}
            columnDefs={columnDefs}
            rowHeight={48}
            headerHeight={48}
            animateRows={true}
          />
        </div>

        {/* Custom Pagination */}
        <div className="flex items-center justify-between mt-4 px-2">
          <button
            disabled={page === 1}
            onClick={() => setPage(p => Math.max(1, p - 1))}
            className="px-3.5 py-2 rounded-xl border border-slate-200 dark:border-slate-800 hover:bg-slate-100 dark:hover:bg-slate-900 transition disabled:opacity-40 text-xs font-semibold flex items-center gap-1.5"
          >
            <ChevronLeft className="w-4 h-4" />
            Previous
          </button>

          <span className="text-xs font-semibold text-slate-400">
            Page {page} of {Math.max(1, Math.ceil(total / 25))}
          </span>

          <button
            disabled={page >= Math.ceil(total / 25)}
            onClick={() => setPage(p => p + 1)}
            className="px-3.5 py-2 rounded-xl border border-slate-200 dark:border-slate-800 hover:bg-slate-100 dark:hover:bg-slate-900 transition disabled:opacity-40 text-xs font-semibold flex items-center gap-1.5"
          >
            Next
            <ChevronRight className="w-4 h-4" />
          </button>
        </div>
      </div>

      {/* Create / Edit Modal */}
      <AnimatePresence>
        {isModalOpen && (
          <div className="fixed inset-0 bg-black/60 backdrop-blur-sm z-50 flex items-center justify-center p-4">
            <motion.div
              initial={{ scale: 0.95, opacity: 0 }}
              animate={{ scale: 1, opacity: 1 }}
              exit={{ scale: 0.95, opacity: 0 }}
              className="bg-slate-950 border border-slate-800 rounded-3xl w-full max-w-2xl overflow-hidden shadow-2xl"
            >
              <div className="p-6 border-b border-slate-800/80 flex items-center justify-between">
                <h3 className="text-lg font-bold text-white">
                  {editingEmp ? `Edit Employee ${editingEmp.employee_code}` : "Add New Employee"}
                </h3>
                <button 
                  onClick={() => setIsModalOpen(false)}
                  className="text-slate-400 hover:text-white"
                >
                  <X className="w-5 h-5" />
                </button>
              </div>

              <form onSubmit={handleSubmit} className="p-6 space-y-6">
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="block text-xs font-semibold text-slate-400 uppercase tracking-wider mb-2">Employee ID/Code</label>
                    <input 
                      type="text" 
                      required 
                      disabled={editingEmp !== null}
                      placeholder="e.g. EMP5001"
                      value={code} 
                      onChange={e => setCode(e.target.value)}
                      className="w-full bg-slate-900 border border-slate-800 rounded-xl py-2 px-3 text-sm focus:border-primary outline-none"
                    />
                  </div>

                  <div>
                    <label className="block text-xs font-semibold text-slate-400 uppercase tracking-wider mb-2">Email Address</label>
                    <input 
                      type="email" 
                      required 
                      placeholder="name@company.com"
                      value={email} 
                      onChange={e => setEmail(e.target.value)}
                      className="w-full bg-slate-900 border border-slate-800 rounded-xl py-2 px-3 text-sm focus:border-primary outline-none"
                    />
                  </div>

                  <div>
                    <label className="block text-xs font-semibold text-slate-400 uppercase tracking-wider mb-2">First Name</label>
                    <input 
                      type="text" 
                      required 
                      value={first} 
                      onChange={e => setFirst(e.target.value)}
                      className="w-full bg-slate-900 border border-slate-800 rounded-xl py-2 px-3 text-sm focus:border-primary outline-none"
                    />
                  </div>

                  <div>
                    <label className="block text-xs font-semibold text-slate-400 uppercase tracking-wider mb-2">Last Name</label>
                    <input 
                      type="text" 
                      required 
                      value={last} 
                      onChange={e => setLast(e.target.value)}
                      className="w-full bg-slate-900 border border-slate-800 rounded-xl py-2 px-3 text-sm focus:border-primary outline-none"
                    />
                  </div>

                  <div>
                    <label className="block text-xs font-semibold text-slate-400 uppercase tracking-wider mb-2">Department</label>
                    <select
                      value={deptId}
                      required
                      onChange={e => setDeptId(e.target.value ? Number(e.target.value) : "")}
                      className="w-full bg-slate-900 border border-slate-800 rounded-xl py-2 px-3 text-sm focus:border-primary outline-none"
                    >
                      <option value="">Select Department</option>
                      {departments.map(d => (
                        <option key={d.id} value={d.id}>{d.name}</option>
                      ))}
                    </select>
                  </div>

                  <div>
                    <label className="block text-xs font-semibold text-slate-400 uppercase tracking-wider mb-2">Designation</label>
                    <select
                      value={desgId}
                      required
                      onChange={e => setDesgId(e.target.value ? Number(e.target.value) : "")}
                      className="w-full bg-slate-900 border border-slate-800 rounded-xl py-2 px-3 text-sm focus:border-primary outline-none"
                    >
                      <option value="">Select Designation</option>
                      {designations
                        .filter(dg => !deptId || dg.department_id === deptId)
                        .map(dg => (
                          <option key={dg.id} value={dg.id}>{dg.title}</option>
                        ))}
                    </select>
                  </div>

                  <div>
                    <label className="block text-xs font-semibold text-slate-400 uppercase tracking-wider mb-2">Salary ($)</label>
                    <input 
                      type="number" 
                      required 
                      value={salary} 
                      onChange={e => setSalary(Number(e.target.value))}
                      className="w-full bg-slate-900 border border-slate-800 rounded-xl py-2 px-3 text-sm focus:border-primary outline-none"
                    />
                  </div>

                  <div>
                    <label className="block text-xs font-semibold text-slate-400 uppercase tracking-wider mb-2">Age</label>
                    <input 
                      type="number" 
                      min={18}
                      max={75}
                      required 
                      value={age} 
                      onChange={e => setAge(Number(e.target.value))}
                      className="w-full bg-slate-900 border border-slate-800 rounded-xl py-2 px-3 text-sm focus:border-primary outline-none"
                    />
                  </div>

                  <div>
                    <label className="block text-xs font-semibold text-slate-400 uppercase tracking-wider mb-2">Gender</label>
                    <select
                      value={gender}
                      onChange={e => setGender(e.target.value)}
                      className="w-full bg-slate-900 border border-slate-800 rounded-xl py-2 px-3 text-sm focus:border-primary outline-none"
                    >
                      <option value="Male">Male</option>
                      <option value="Female">Female</option>
                      <option value="Other">Other</option>
                    </select>
                  </div>

                  {editingEmp && (
                    <>
                      <div>
                        <label className="block text-xs font-semibold text-slate-400 uppercase tracking-wider mb-2">Status</label>
                        <select
                          value={statusVal}
                          onChange={e => setStatusVal(e.target.value)}
                          className="w-full bg-slate-900 border border-slate-800 rounded-xl py-2 px-3 text-sm focus:border-primary outline-none"
                        >
                          <option value="Active">Active</option>
                          <option value="Inactive">Inactive</option>
                        </select>
                      </div>

                      <div>
                        <label className="block text-xs font-semibold text-slate-400 uppercase tracking-wider mb-2">Has Attrited?</label>
                        <select
                          value={attritionVal}
                          onChange={e => setAttritionVal(e.target.value)}
                          className="w-full bg-slate-900 border border-slate-800 rounded-xl py-2 px-3 text-sm focus:border-primary outline-none"
                        >
                          <option value="Yes">Yes</option>
                          <option value="No">No</option>
                        </select>
                      </div>
                    </>
                  )}
                </div>

                <div className="flex items-center justify-end gap-3 pt-4 border-t border-slate-800/80">
                  <button 
                    type="button"
                    onClick={() => setIsModalOpen(false)}
                    className="px-4 py-2.5 rounded-xl border border-slate-800 text-slate-400 hover:text-white text-xs font-semibold"
                  >
                    Cancel
                  </button>
                  <button 
                    type="submit"
                    className="px-4 py-2.5 rounded-xl bg-primary text-primary-foreground font-semibold hover:brightness-110 shadow-lg shadow-primary/20 text-xs"
                  >
                    {editingEmp ? "Save Changes" : "Create Employee"}
                  </button>
                </div>
              </form>
            </motion.div>
          </div>
        )}
      </AnimatePresence>
    </div>
  );
}
