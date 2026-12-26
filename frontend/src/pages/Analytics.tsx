import React, { useState, useEffect } from "react";
import { 
  BarChart, LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, 
  Legend, ResponsiveContainer, Bar, ScatterChart, Scatter, ZAxis, 
  Cell, AreaChart, Area 
} from "recharts";
import { 
  BarChart3, Brain, AlertOctagon, TrendingUp, Calendar, 
  Play, RefreshCw, AlertTriangle, ShieldCheck 
} from "lucide-react";
import { motion } from "framer-motion";
import { API_BASE_URL } from "../config";

interface ClusterProfile {
  cluster_id: number;
  name: string;
  count: number;
  percentage: number;
  avg_age: number;
  avg_salary: number;
  avg_engagement: number;
  avg_satisfaction: number;
  avg_tenure: number;
  attrition_rate: number;
}

interface AnomalyRecord {
  id: number;
  employee_code: string;
  metric_name: string;
  value: number;
  method_used: string;
  score?: number;
  description: string;
  status: string;
  detected_at: string;
}

export default function Analytics() {
  const [activeTab, setActiveTab] = useState<"eda" | "segmentation" | "anomalies" | "forecasting" | "retention">("eda");
  const [loading, setLoading] = useState(true);
  const token = localStorage.getItem("token");

  // State caches
  const [edaData, setEdaData] = useState<any>(null);
  const [segData, setSegData] = useState<any>(null);
  const [anoms, setAnoms] = useState<AnomalyRecord[]>([]);
  const [forecast, setForecast] = useState<any>(null);
  const [retention, setRetention] = useState<any>(null);
  const [detectLoading, setDetectLoading] = useState(false);

  const fetchTabDetails = async () => {
    setLoading(true);
    try {
      const headers = { Authorization: `Bearer ${token}` };
      
      if (activeTab === "eda") {
        const res = await fetch(`${API_BASE_URL}/api/analytics/eda`, { headers });
        if (res.ok) setEdaData(await res.json());
      } else if (activeTab === "segmentation") {
        const res = await fetch(`${API_BASE_URL}/api/analytics/segmentation`, { headers });
        if (res.ok) setSegData(await res.json());
      } else if (activeTab === "anomalies") {
        const res = await fetch(`${API_BASE_URL}/api/analytics/anomalies`, { headers });
        if (res.ok) setAnoms(await res.json());
      } else if (activeTab === "forecasting") {
        const res = await fetch(`${API_BASE_URL}/api/analytics/forecasting`, { headers });
        if (res.ok) setForecast(await res.json());
      } else if (activeTab === "retention") {
        const res = await fetch(`${API_BASE_URL}/api/analytics/retention`, { headers });
        if (res.ok) setRetention(await res.json());
      }
    } catch (e) {
      console.error("Error loading analytics data:", e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchTabDetails();
  }, [activeTab]);

  const triggerDetection = async () => {
    setDetectLoading(true);
    try {
      const response = await fetch(`${API_BASE_URL}/api/analytics/anomalies/detect`, {
        method: "POST",
        headers: { Authorization: `Bearer ${token}` }
      });
      if (response.ok) {
        const result = await response.json();
        alert(result.message || "Isolation Forest anomaly scan complete.");
        setActiveTab("anomalies");
        fetchTabDetails();
      } else {
        const err = await response.json().catch(() => ({}));
        alert(err.detail || "Unable to run anomaly detection.");
      }
    } catch (e) {
      console.error(e);
    } finally {
      setDetectLoading(false);
    }
  };

  const getHeatmapColor = (value: number) => {
    // Return green/yellow/red gradient colors based on cohort retention percentage
    if (value >= 90) return "bg-emerald-500/80 text-white";
    if (value >= 75) return "bg-teal-500/70 text-white";
    if (value >= 60) return "bg-amber-500/60 text-slate-800";
    if (value >= 40) return "bg-orange-500/50 text-slate-800";
    return "bg-rose-500/50 text-slate-900";
  };

  const tabs = [
    { id: "eda", label: "EDA & Distributions", icon: BarChart3 },
    { id: "segmentation", label: "Employee Clusters", icon: Brain },
    { id: "anomalies", label: "Anomaly Registry", icon: AlertOctagon },
    { id: "forecasting", label: "Trend Forecasting", icon: TrendingUp },
    { id: "retention", label: "Cohort Retention", icon: Calendar },
  ];

  return (
    <div className="space-y-6">
      
      {/* Navigation Tabs Header */}
      <div className="flex flex-wrap items-center gap-2 border-b border-slate-200/50 dark:border-slate-800/50 pb-2">
        {tabs.map(t => {
          const Icon = t.icon;
          const isActive = activeTab === t.id;
          return (
            <button
              key={t.id}
              onClick={() => setActiveTab(t.id as any)}
              className={`flex items-center gap-2 px-4 py-2.5 rounded-xl text-xs font-bold transition-all ${
                isActive 
                  ? "bg-primary text-primary-foreground shadow"
                  : "text-slate-500 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-900 hover:text-slate-800 dark:hover:text-slate-200"
              }`}
            >
              <Icon className="w-4 h-4" />
              {t.label}
            </button>
          );
        })}
      </div>

      {/* Loading State */}
      {loading ? (
        <div className="h-[50vh] flex flex-col items-center justify-center gap-4">
          <RefreshCw className="w-8 h-8 text-primary animate-spin" />
          <p className="text-sm text-slate-400">Performing engine computations...</p>
        </div>
      ) : (
        <div className="space-y-6">
          
          {/* 1. EDA TAB */}
          {activeTab === "eda" && edaData?.salary_distribution && edaData?.correlation && (
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
              {/* Salary Brackets */}
              <div className="glass-card p-6">
                <h3 className="text-sm font-bold uppercase tracking-wider text-slate-400 mb-4">Salary Bracket Distribution</h3>
                <div className="h-72 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={Object.entries(edaData.salary_distribution).map(([name, val]) => ({ name, count: val }))}>
                      <CartesianGrid strokeDasharray="3 3" vertical={false} opacity={0.3} />
                      <XAxis dataKey="name" stroke="#A0AEC0" fontSize={11} tickLine={false} />
                      <YAxis stroke="#A0AEC0" fontSize={11} tickLine={false} />
                      <Tooltip contentStyle={{ backgroundColor: "rgba(15, 23, 42, 0.9)", border: "none", color: "#FFF" }} />
                      <Bar dataKey="count" fill="#4299e1" radius={[8, 8, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>

              {/* Age Distribution */}
              <div className="glass-card p-6">
                <h3 className="text-sm font-bold uppercase tracking-wider text-slate-400 mb-4">Age Profile Distribution</h3>
                <div className="h-72 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={Object.entries(edaData.age_distribution).map(([name, val]) => ({ name, count: val }))}>
                      <CartesianGrid strokeDasharray="3 3" vertical={false} opacity={0.3} />
                      <XAxis dataKey="name" stroke="#A0AEC0" fontSize={11} tickLine={false} />
                      <YAxis stroke="#A0AEC0" fontSize={11} tickLine={false} />
                      <Tooltip contentStyle={{ backgroundColor: "rgba(15, 23, 42, 0.9)", border: "none", color: "#FFF" }} />
                      <Bar dataKey="count" fill="#319795" radius={[8, 8, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>

              {/* Correlation Grid */}
              <div className="glass-card p-6 lg:col-span-2 overflow-x-auto">
                <h3 className="text-sm font-bold uppercase tracking-wider text-slate-400 mb-4">Metric Correlation Heatmap</h3>
                {(() => {
                  const labels = Array.from(new Set(edaData.correlation.map((c: any) => c.x))) as string[];
                  return (
                    <div className="grid gap-2 text-center text-[10px] font-semibold font-mono min-w-[640px]" style={{ gridTemplateColumns: `repeat(${labels.length + 1}, minmax(0, 1fr))` }}>
                      <div className="p-2" />
                      {labels.map((header) => (
                        <div key={header} className="p-2 border border-slate-200 dark:border-slate-800 bg-slate-100 dark:bg-slate-900 rounded-lg truncate text-[9px] uppercase">
                          {header}
                        </div>
                      ))}
                      {labels.map((rowLabel) => (
                        <React.Fragment key={rowLabel}>
                          <div className="p-2 border border-slate-200 dark:border-slate-800 bg-slate-100 dark:bg-slate-900 rounded-lg flex items-center justify-center text-[9px] uppercase truncate">
                            {rowLabel}
                          </div>
                          {labels.map((colLabel) => {
                            const cell = edaData.correlation.find((c: any) => c.x === rowLabel && c.y === colLabel);
                            const value = cell ? cell.value : 0;
                            let color = "bg-slate-100 dark:bg-slate-900 text-slate-500";
                            if (value > 0.3) color = "bg-blue-500/20 text-blue-500 border border-blue-500/30";
                            if (value < -0.3) color = "bg-rose-500/20 text-rose-500 border border-rose-500/30";
                            if (value === 1.0) color = "bg-primary text-primary-foreground";
                            return (
                              <div key={`${rowLabel}-${colLabel}`} className={`p-3 rounded-lg flex flex-col justify-center items-center h-14 ${color}`}>
                                <span className="text-xs font-bold">{value}</span>
                              </div>
                            );
                          })}
                        </React.Fragment>
                      ))}
                    </div>
                  );
                })()}
              </div>
            </div>
          )}

          {/* 2. SEGMENTATION TAB */}
          {activeTab === "segmentation" && segData?.profiles && (
            <div className="space-y-6">
              
              {/* Cluster Profiles Grid */}
              <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-6">
                {segData.profiles.map((p: ClusterProfile) => (
                  <div key={p.cluster_id} className="glass-card p-6 flex flex-col justify-between hover-scale">
                    <div>
                      <div className="flex items-center justify-between mb-4">
                        <span className="text-[10px] font-bold uppercase px-2 py-0.5 rounded bg-blue-500/10 text-blue-500">
                          Cluster #{p.cluster_id}
                        </span>
                        <span className="text-xs font-semibold text-slate-400">{p.percentage.toFixed(1)}% of staff</span>
                      </div>
                      <h4 className="font-extrabold text-sm text-slate-800 dark:text-slate-100 mb-4 truncate" title={p.name}>{p.name}</h4>
                      
                      <div className="space-y-2 text-xs text-slate-400">
                        <div className="flex justify-between">
                          <span>Average Salary:</span>
                          <span className="font-bold text-slate-700 dark:text-slate-300">${Math.round(p.avg_salary).toLocaleString()}</span>
                        </div>
                        <div className="flex justify-between">
                          <span>Engagement Score:</span>
                          <span className="font-bold text-slate-700 dark:text-slate-300">{p.avg_engagement.toFixed(1)}%</span>
                        </div>
                        <div className="flex justify-between">
                          <span>Job Satisfaction:</span>
                          <span className="font-bold text-slate-700 dark:text-slate-300">{p.avg_satisfaction.toFixed(1)} / 5.0</span>
                        </div>
                        <div className="flex justify-between">
                          <span>Avg Tenure:</span>
                          <span className="font-bold text-slate-700 dark:text-slate-300">{p.avg_tenure.toFixed(1)} yrs</span>
                        </div>
                      </div>
                    </div>

                    <div className="pt-4 border-t border-slate-200/50 dark:border-slate-800/50 mt-4 flex items-center justify-between text-xs">
                      <span>Attrition Rate:</span>
                      <span className={`font-bold ${p.attrition_rate > 20 ? "text-rose-500" : "text-emerald-500"}`}>
                        {p.attrition_rate.toFixed(1)}%
                      </span>
                    </div>
                  </div>
                ))}
              </div>

              {/* 2D Clustering Scatter Chart */}
              <div className="glass-card p-6">
                <div className="flex flex-wrap items-center justify-between gap-2 mb-4">
                  <h3 className="text-sm font-bold uppercase tracking-wider text-slate-400">Cluster Scatter Plot (Salary vs Engagement)</h3>
                  {segData.outliers_excluded_from_plot > 0 && (
                    <span className="text-[11px] text-amber-500">
                      {segData.outliers_excluded_from_plot} extreme salary outlier(s) excluded from plot scale (see Anomaly Registry)
                    </span>
                  )}
                </div>
                <div className="h-96 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <ScatterChart margin={{ top: 20, right: 20, bottom: 20, left: 20 }}>
                      <CartesianGrid strokeDasharray="3 3" opacity={0.3} />
                      <XAxis type="number" dataKey="salary" name="Salary" unit="$" stroke="#A0AEC0" tickFormatter={(v) => `${Math.round(v / 1000)}k`} />
                      <YAxis type="number" dataKey="engagement_score" name="Engagement" unit="%" stroke="#A0AEC0" />
                      <ZAxis type="number" range={[40, 40]} />
                      <Tooltip cursor={{ strokeDasharray: '3 3' }} />
                      <Legend />
                      {segData.profiles.map((p: ClusterProfile) => {
                        const colors = ["#4299e1", "#e53e3e", "#319795", "#d69e2e"];
                        const clusterPoints = segData.plot_data.filter((d: any) => d.cluster === p.cluster_id);
                        if (clusterPoints.length === 0) return null;
                        return (
                          <Scatter
                            key={p.cluster_id}
                            name={p.name}
                            data={clusterPoints}
                            fill={colors[p.cluster_id % colors.length]}
                          />
                        );
                      })}
                    </ScatterChart>
                  </ResponsiveContainer>
                </div>
              </div>
            </div>
          )}

          {/* 3. ANOMALY CENTER TAB */}
          {activeTab === "anomalies" && (
            <div className="space-y-6">
              
              <div className="flex items-center justify-between">
                <div>
                  <h3 className="text-base font-bold text-slate-800 dark:text-slate-100">Anomaly Audit Logs</h3>
                  <p className="text-xs text-slate-400">Suspicious records flagged by IQR, Z-Score, and Isolation Forest models</p>
                </div>
                
                <button
                  onClick={triggerDetection}
                  disabled={detectLoading}
                  className="px-4 py-2 rounded-xl bg-amber-500 text-white font-bold hover:brightness-110 shadow-lg shadow-amber-500/20 text-xs flex items-center gap-2"
                >
                  <Play className="w-4 h-4" />
                  {detectLoading ? "Running Models..." : "Run Anomaly Scanner"}
                </button>
              </div>

              {anoms.length === 0 ? (
                <div className="glass-card p-12 text-center flex flex-col items-center justify-center gap-4">
                  <ShieldCheck className="w-12 h-12 text-emerald-500" />
                  <h4 className="font-bold text-slate-700 dark:text-slate-300">Clean Health Registry</h4>
                  <p className="text-xs text-slate-400 max-w-sm">No suspicious outliers or burnout metrics are currently logged in the anomaly database.</p>
                </div>
              ) : (
                <div className="glass-card p-4 overflow-x-auto">
                  <table className="w-full text-left text-xs border-collapse">
                    <thead>
                      <tr className="border-b border-slate-200/50 dark:border-slate-800/50 text-slate-400 uppercase tracking-wider">
                        <th className="p-3">Employee</th>
                        <th className="p-3">Metric</th>
                        <th className="p-3">Method</th>
                        <th className="p-3">Description</th>
                        <th className="p-3">Date Flagged</th>
                        <th className="p-3">Severity</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-200/30 dark:divide-slate-800/30">
                      {anoms.map(a => (
                        <tr key={a.id} className="hover:bg-slate-100/50 dark:hover:bg-slate-900/50 transition duration-200">
                          <td className="p-3 font-semibold">{a.employee_code}</td>
                          <td className="p-3">{a.metric_name}</td>
                          <td className="p-3 font-mono">{a.method_used}</td>
                          <td className="p-3 text-slate-400 max-w-md">{a.description}</td>
                          <td className="p-3 text-slate-500">{new Date(a.detected_at).toLocaleDateString()}</td>
                          <td className="p-3">
                            <span className={`px-2 py-0.5 rounded text-[9px] font-bold ${
                              a.method_used === "Isolation Forest" 
                                ? "bg-purple-500/10 text-purple-500" 
                                : a.method_used === "Business Rule" 
                                ? "bg-rose-500/10 text-rose-500"
                                : "bg-amber-500/10 text-amber-500"
                            }`}>
                              {a.method_used === "Isolation Forest" ? "CRITICAL" : "ALERT"}
                            </span>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          )}

          {/* 4. FORECASTING TAB */}
          {activeTab === "forecasting" && forecast?.history?.length > 0 && forecast?.forecast?.length > 0 && (
            <div className="space-y-6">
              
              {/* Executive Forecasting KPI */}
              <div className="glass-card p-6">
                <h3 className="text-sm font-bold uppercase tracking-wider text-slate-400 mb-4">90-Day Headcount Forecast Summary</h3>
                <div className="grid grid-cols-1 md:grid-cols-3 gap-6 text-center">
                  <div className="p-4 bg-slate-500/5 dark:bg-slate-400/5 rounded-2xl">
                    <p className="text-xs text-slate-400 font-semibold mb-1">Current Headcount</p>
                    <span className="text-2xl font-black">{forecast.history[forecast.history.length - 1].headcount}</span>
                  </div>
                  <div className="p-4 bg-primary/10 rounded-2xl border border-primary/20">
                    <p className="text-xs text-primary font-bold mb-1">90-Day Predicted Headcount</p>
                    <span className="text-2xl font-black text-primary">{forecast.forecast[forecast.forecast.length - 1].headcount}</span>
                  </div>
                  <div className="p-4 bg-slate-500/5 dark:bg-slate-400/5 rounded-2xl">
                    <p className="text-xs text-slate-400 font-semibold mb-1">Confidence Interval (95%)</p>
                    <span className="text-sm font-bold">
                      [{forecast.forecast[forecast.forecast.length - 1].lower_bound} - {forecast.forecast[forecast.forecast.length - 1].upper_bound}]
                    </span>
                  </div>
                </div>
              </div>

              {/* Forecast Area Chart */}
              <div className="glass-card p-6">
                <h3 className="text-sm font-bold uppercase tracking-wider text-slate-400 mb-4">Headcount Trend & Confidence Bands</h3>
                <div className="h-96 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <AreaChart
                      data={[...forecast.history.map((h: any) => ({ ...h, isForecast: false })), ...forecast.forecast.map((f: any) => ({ ...f, isForecast: true }))] }
                      margin={{ top: 10, right: 30, left: 0, bottom: 0 }}
                    >
                      <CartesianGrid strokeDasharray="3 3" opacity={0.3} />
                      <XAxis dataKey="period" stroke="#A0AEC0" fontSize={11} tickLine={false} />
                      <YAxis stroke="#A0AEC0" fontSize={11} tickLine={false} />
                      <Tooltip contentStyle={{ backgroundColor: "rgba(15, 23, 42, 0.9)", border: "none", color: "#FFF" }} />
                      <Legend />
                      <Area type="monotone" dataKey="headcount" name="Headcount" stroke="#3182ce" fill="#3182ce" fillOpacity={0.1} strokeWidth={2.5} />
                      <Area type="monotone" dataKey="upper_bound" name="Confidence Upper" stroke="transparent" fill="#4299e1" fillOpacity={0.05} />
                      <Area type="monotone" dataKey="lower_bound" name="Confidence Lower" stroke="transparent" fill="#4299e1" fillOpacity={0.05} />
                    </AreaChart>
                  </ResponsiveContainer>
                </div>
              </div>
            </div>
          )}

          {/* 5. RETENTION HEATMAP TAB */}
          {activeTab === "retention" && retention?.quarters && retention?.matrix && (
            <div className="glass-card p-6 space-y-4">
              <div>
                <h3 className="text-base font-bold text-slate-800 dark:text-slate-100">Cohort Retention Heatmap</h3>
                <p className="text-xs text-slate-400">Quarterly survival rates showing the percentage of employees remaining active over time</p>
              </div>

              <div className="overflow-x-auto pt-4">
                <table className="w-full border-collapse text-xs text-center">
                  <thead>
                    <tr className="border-b border-slate-200/50 dark:border-slate-800/50 text-slate-400 font-semibold uppercase tracking-wider">
                      <th className="p-3 text-left">Cohort</th>
                      <th className="p-3">Size</th>
                      {retention.quarters.map((q: string) => (
                        <th key={q} className="p-3">{q}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {retention.matrix.map((row: any) => (
                      <tr key={row.cohort} className="border-b border-slate-200/20 dark:border-slate-800/20">
                        <td className="p-3 text-left font-bold">{row.cohort}</td>
                        <td className="p-3 text-slate-500 font-semibold">{row.size}</td>
                        {retention.quarters.map((q: string) => {
                          const val = row.rates[q];
                          return (
                            <td key={q} className="p-0">
                              <div className={`p-3 m-0.5 rounded-lg font-bold transition duration-300 hover:brightness-110 ${getHeatmapColor(val)}`}>
                                {val}%
                              </div>
                            </td>
                          );
                        })}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

        </div>
      )}
    </div>
  );
}
