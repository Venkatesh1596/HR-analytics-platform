import React, { useState, useEffect } from "react";
import { 
  Users, UserCheck, TrendingDown, DollarSign, Award, Smile, 
  BarChart, FileSpreadsheet, Download, Filter, RefreshCw, Upload 
} from "lucide-react";
import { ResponsiveContainer, BarChart as RechartsBarChart, Bar, XAxis, YAxis, Tooltip, CartesianGrid } from "recharts";
import { motion } from "framer-motion";
import { API_BASE_URL } from "../config";

interface SummaryData {
  total_employees: number;
  active_employees: number;
  attrition_rate: number;
  average_salary: number;
  average_performance: number;
  average_engagement: number;
  average_satisfaction: number;
  departments: Record<string, number>;
  department_attrition: Record<string, number>;
}

export default function Dashboard() {
  const [data, setData] = useState<SummaryData | null>(null);
  const [loading, setLoading] = useState(true);
  const [exportLoading, setExportLoading] = useState<string | null>(null);
  const [uploading, setUploading] = useState(false);
  
  const token = localStorage.getItem("token");

  const handleUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    const formData = new FormData();
    formData.append("file", file);

    setUploading(true);
    try {
      const response = await fetch(`${API_BASE_URL}/api/analytics/upload`, {
        method: "POST",
        headers: {
          Authorization: `Bearer ${token}`
        },
        body: formData
      });

      if (response.ok) {
        const result = await response.json();
        alert(`Success! Imported ${result.records_imported} rows into database.`);
        fetchData();
      } else {
        const err = await response.json();
        alert(err.detail || "Failed to process the dataset.");
      }
    } catch (err) {
      console.error(err);
      alert("Error uploading dataset.");
    } finally {
      setUploading(false);
      e.target.value = "";
    }
  };

  const fetchData = async () => {
    setLoading(true);
    try {
      const response = await fetch(`${API_BASE_URL}/api/analytics/summary`, {
        headers: {
          Authorization: `Bearer ${token}`
        }
      });
      if (response.ok) {
        const json = await response.json();
        setData(json && json.departments ? json : null);
      }
    } catch (e) {
      console.error("Failed fetching dashboard summary:", e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, []);

  const handleExport = async (format: "csv" | "excel" | "pdf") => {
    setExportLoading(format);
    try {
      const response = await fetch(`${API_BASE_URL}/api/reports/export?format=${format}`, {
        headers: {
          Authorization: `Bearer ${token}`
        }
      });
      if (response.ok) {
        const blob = await response.blob();
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = url;
        a.download = `hr_executive_report.${format === "excel" ? "xlsx" : format}`;
        document.body.appendChild(a);
        a.click();
        a.remove();
      }
    } catch (e) {
      console.error(`Failed exporting ${format}:`, e);
    } finally {
      setExportLoading(null);
    }
  };

  if (loading) {
    return (
      <div className="h-[70vh] flex flex-col items-center justify-center gap-4">
        <RefreshCw className="w-8 h-8 text-primary animate-spin" />
        <p className="text-sm text-slate-400">Loading Executive metrics...</p>
      </div>
    );
  }

  if (!data) {
    return (
      <div className="h-[70vh] flex flex-col items-center justify-center gap-4 text-center">
        <p className="text-sm text-slate-400">No dataset available yet. Upload an Excel (.xlsx) file or check backend connectivity.</p>
        <button
          onClick={fetchData}
          className="px-4 py-2 rounded-xl bg-primary text-primary-foreground text-xs font-semibold flex items-center gap-2"
        >
          <RefreshCw className="w-4 h-4" />
          Retry
        </button>
      </div>
    );
  }

  // Prep department chart data
  const deptChartData = Object.entries(data.departments).map(([name, count]) => ({
    name,
    Count: count,
    "Attrition Rate (%)": data.department_attrition[name] || 0
  }));

  const cardVariants = {
    hidden: { opacity: 0, y: 15 },
    visible: { opacity: 1, y: 0, transition: { duration: 0.3 } }
  };

  const kpis = [
    { title: "Total Headcount", value: data.total_employees, icon: Users, color: "text-blue-500", bg: "bg-blue-500/10" },
    { title: "Active Staff", value: data.active_employees, icon: UserCheck, color: "text-teal-500", bg: "bg-teal-500/10" },
    { title: "Attrition Rate", value: `${data.attrition_rate}%`, icon: TrendingDown, color: "text-rose-500", bg: "bg-rose-500/10" },
    { title: "Average Salary", value: `$${Math.round(data.average_salary).toLocaleString()}`, icon: DollarSign, color: "text-emerald-500", bg: "bg-emerald-500/10" },
    { title: "Avg Performance", value: `${data.average_performance.toFixed(2)} / 5`, icon: Award, color: "text-amber-500", bg: "bg-amber-500/10" },
    { title: "Engagement Score", value: `${data.average_engagement.toFixed(1)}%`, icon: Smile, color: "text-indigo-500", bg: "bg-indigo-500/10" },
  ];

  return (
    <div className="space-y-8">
      
      {/* Header section with exporting */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold tracking-tight">Executive Summary</h2>
          <p className="text-sm text-slate-400">Real-time organizational health KPIs and diagnostics</p>
        </div>
        
        <div className="flex flex-wrap items-center gap-3">
          <label className="p-2.5 rounded-xl border border-blue-500/20 bg-blue-500/5 text-blue-600 dark:text-blue-400 hover:bg-blue-500/10 transition cursor-pointer text-xs font-semibold flex items-center gap-2">
            <Upload className="w-4 h-4" />
            {uploading ? "Uploading..." : "Upload Dataset"}
            <input 
              type="file" 
              accept=".xlsx" 
              className="hidden" 
              onChange={handleUpload}
              disabled={uploading}
            />
          </label>

          <button 
            onClick={fetchData}
            className="p-2.5 rounded-xl border border-slate-200 dark:border-slate-800 hover:bg-slate-100 dark:hover:bg-slate-900 transition flex items-center gap-2 text-xs font-semibold"
          >
            <RefreshCw className="w-4 h-4" />
            Refresh
          </button>
          
          <div className="h-6 w-px bg-slate-200 dark:bg-slate-800" />
          
          <button 
            onClick={() => handleExport("pdf")}
            disabled={exportLoading !== null}
            className="px-4 py-2.5 rounded-xl bg-primary text-primary-foreground font-semibold hover:brightness-110 shadow-lg shadow-primary/20 hover-scale text-xs flex items-center gap-2"
          >
            <Download className="w-4 h-4" />
            {exportLoading === "pdf" ? "Exporting..." : "PDF Summary"}
          </button>
          
          <button 
            onClick={() => handleExport("excel")}
            disabled={exportLoading !== null}
            className="px-4 py-2.5 rounded-xl border border-teal-500/20 bg-teal-500/5 text-teal-600 dark:text-teal-400 font-semibold hover:bg-teal-500/10 hover-scale text-xs flex items-center gap-2"
          >
            <FileSpreadsheet className="w-4 h-4" />
            {exportLoading === "excel" ? "Exporting..." : "Excel Report"}
          </button>

          <button 
            onClick={() => handleExport("csv")}
            disabled={exportLoading !== null}
            className="px-4 py-2.5 rounded-xl border border-slate-200 dark:border-slate-800 hover:bg-slate-100 dark:hover:bg-slate-900 transition text-xs font-semibold flex items-center gap-2"
          >
            <BarChart className="w-4 h-4" />
            {exportLoading === "csv" ? "Exporting..." : "CSV Raw"}
          </button>
        </div>
      </div>

      {/* KPI Cards Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6 gap-6">
        {kpis.map((kpi, index) => {
          const Icon = kpi.icon;
          return (
            <motion.div
              key={kpi.title}
              variants={cardVariants}
              initial="hidden"
              animate="visible"
              className="glass-card p-6 flex flex-col justify-between hover-scale"
            >
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider">{kpi.title}</span>
                <div className={`p-2.5 rounded-xl ${kpi.bg} ${kpi.color}`}>
                  <Icon className="w-5 h-5" />
                </div>
              </div>
              <div className="mt-4">
                <span className="text-2xl font-extrabold tracking-tight">{kpi.value}</span>
              </div>
            </motion.div>
          );
        })}
      </div>

      {/* Charts section */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
        
        {/* Headcount by Department */}
        <motion.div 
          className="glass-card p-6 flex flex-col justify-between"
          initial={{ opacity: 0, y: 15 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.3, delay: 0.1 }}
        >
          <div>
            <h3 className="text-base font-bold text-slate-800 dark:text-slate-100">Headcount by Department</h3>
            <p className="text-xs text-slate-400">Distribution of active and attrited staff across departments</p>
          </div>
          
          <div className="h-80 w-full mt-6">
            <ResponsiveContainer width="100%" height="100%">
              <RechartsBarChart data={deptChartData} margin={{ top: 20, right: 30, left: 0, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} opacity={0.3} />
                <XAxis dataKey="name" stroke="#A0AEC0" fontSize={11} tickLine={false} />
                <YAxis stroke="#A0AEC0" fontSize={11} tickLine={false} />
                <Tooltip 
                  contentStyle={{ backgroundColor: "rgba(15, 23, 42, 0.9)", border: "none", borderRadius: "12px", color: "#F8FAFC" }}
                />
                <Bar dataKey="Count" fill="#3182ce" radius={[8, 8, 0, 0]} />
              </RechartsBarChart>
            </ResponsiveContainer>
          </div>
        </motion.div>

        {/* Attrition Rate by Department */}
        <motion.div 
          className="glass-card p-6 flex flex-col justify-between"
          initial={{ opacity: 0, y: 15 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.3, delay: 0.2 }}
        >
          <div>
            <h3 className="text-base font-bold text-slate-800 dark:text-slate-100">Turnover Rate by Department</h3>
            <p className="text-xs text-slate-400">Calculated percentage of historical attrition by business unit</p>
          </div>
          
          <div className="h-80 w-full mt-6">
            <ResponsiveContainer width="100%" height="100%">
              <RechartsBarChart data={deptChartData} margin={{ top: 20, right: 30, left: 0, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} opacity={0.3} />
                <XAxis dataKey="name" stroke="#A0AEC0" fontSize={11} tickLine={false} />
                <YAxis stroke="#A0AEC0" fontSize={11} tickLine={false} />
                <Tooltip 
                  contentStyle={{ backgroundColor: "rgba(15, 23, 42, 0.9)", border: "none", borderRadius: "12px", color: "#F8FAFC" }}
                />
                <Bar dataKey="Attrition Rate (%)" fill="#e53e3e" radius={[8, 8, 0, 0]} />
              </RechartsBarChart>
            </ResponsiveContainer>
          </div>
        </motion.div>

      </div>
    </div>
  );
}
