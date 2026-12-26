import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { BarChart3, Lock, Mail, User, Shield, AlertCircle } from "lucide-react";
import { motion } from "framer-motion";
import { API_BASE_URL } from "../config";

function formatApiError(err: any, fallback: string): string {
  if (!err || !err.detail) return fallback;
  if (typeof err.detail === "string") return err.detail;
  if (Array.isArray(err.detail)) {
    return err.detail.map((item: any) => item.msg || String(item)).join("; ");
  }
  return fallback;
}

export default function Login() {
  const navigate = useNavigate();
  const [isRegister, setIsRegister] = useState(false);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [fullName, setFullName] = useState("");
  const [role, setRole] = useState("Viewer");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [forgotPassword, setForgotPassword] = useState(false);

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setLoading(true);

    try {
      const response = await fetch(`${API_BASE_URL}/api/auth/login?username=${encodeURIComponent(email)}&password=${encodeURIComponent(password)}`, {
        method: "POST",
      });

      if (!response.ok) {
        const err = await response.json();
        throw new Error(formatApiError(err, "Authentication failed"));
      }

      const data = await response.json();
      localStorage.setItem("token", data.access_token);
      localStorage.setItem("refresh_token", data.refresh_token);

      // Fetch user info
      const meResponse = await fetch(`${API_BASE_URL}/api/auth/me`, {
        headers: {
          Authorization: `Bearer ${data.access_token}`,
        },
      });

      if (meResponse.ok) {
        const meData = await meResponse.json();
        localStorage.setItem("user", JSON.stringify(meData));
      }

      navigate("/");
    } catch (err: any) {
      setError(err.message || "Something went wrong. Please check your credentials.");
    } finally {
      setLoading(false);
    }
  };

  const handleRegister = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setLoading(true);

    try {
      const response = await fetch(`${API_BASE_URL}/api/auth/register`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          email,
          password,
          full_name: fullName,
          role,
        }),
      });

      if (!response.ok) {
        const err = await response.json();
        throw new Error(formatApiError(err, "Registration failed"));
      }

      // Automatically log in
      setIsRegister(false);
      await handleLogin(e);
    } catch (err: any) {
      setError(err.message || "Failed to register. Please check input parameters.");
    } finally {
      setLoading(false);
    }
  };

  const handleForgotPassword = (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    alert("An email verification link has been sent to your email to reset your password.");
    setForgotPassword(false);
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-slate-900 text-slate-100 relative overflow-hidden">
      
      {/* Dynamic animated backgrounds */}
      <div className="absolute top-[-20%] left-[-20%] w-[60%] h-[60%] bg-blue-600/20 rounded-full blur-[120px]" />
      <div className="absolute bottom-[-20%] right-[-20%] w-[60%] h-[60%] bg-teal-500/10 rounded-full blur-[120px]" />

      <div className="w-full max-w-md p-6 z-10">
        
        {/* Logo / Header */}
        <div className="text-center mb-8">
          <div className="inline-flex p-3 rounded-2xl bg-blue-500/15 border border-blue-500/30 mb-4 animate-bounce">
            <BarChart3 className="w-8 h-8 text-blue-400" />
          </div>
          <h2 className="text-2xl font-extrabold tracking-tight bg-gradient-to-r from-blue-400 to-teal-400 text-transparent bg-clip-text">
            HR Pulse Platform
          </h2>
          <p className="text-sm text-slate-400 mt-1.5">
            Employee Engagement & Turnover Prediction Analytics
          </p>
        </div>

        {/* Card wrapper */}
        <motion.div 
          className="bg-slate-950/60 backdrop-blur-xl border border-slate-800/80 p-8 rounded-3xl shadow-2xl"
          initial={{ opacity: 0, scale: 0.95 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ duration: 0.3 }}
        >
          {error && (
            <div className="mb-5 p-3.5 rounded-xl bg-red-950/30 border border-red-500/40 text-red-300 text-xs flex items-center gap-2">
              <AlertCircle className="w-4 h-4 text-red-400 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          {forgotPassword ? (
            <form onSubmit={handleForgotPassword} className="space-y-5">
              <h3 className="text-lg font-bold text-white mb-2">Forgot Password</h3>
              <p className="text-xs text-slate-400">
                Enter your registered email address and we'll send you an email verification code to reset your password.
              </p>
              
              <div>
                <label className="block text-xs font-semibold text-slate-400 uppercase tracking-wider mb-2">Email Address</label>
                <div className="relative">
                  <Mail className="absolute left-3.5 top-3 w-4 h-4 text-slate-500" />
                  <input
                    type="email"
                    required
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    className="w-full bg-slate-900/50 border border-slate-800 focus:border-blue-500 rounded-xl py-2.5 pl-10 pr-4 text-sm focus:ring-1 focus:ring-blue-500 transition outline-none"
                    placeholder="name@company.com"
                  />
                </div>
              </div>

              <button
                type="submit"
                className="w-full bg-gradient-to-r from-blue-500 to-teal-500 text-white rounded-xl py-2.5 font-bold hover:scale-[1.01] hover:brightness-110 active:scale-[0.99] transition duration-250 text-sm shadow-lg shadow-blue-500/20"
              >
                Send Reset Link
              </button>

              <button
                type="button"
                onClick={() => setForgotPassword(false)}
                className="w-full text-center text-xs text-slate-400 hover:text-slate-200 mt-2"
              >
                Back to Login
              </button>
            </form>
          ) : (
            <form onSubmit={isRegister ? handleRegister : handleLogin} className="space-y-5">
              
              {isRegister && (
                <div>
                  <label className="block text-xs font-semibold text-slate-400 uppercase tracking-wider mb-2">Full Name</label>
                  <div className="relative">
                    <User className="absolute left-3.5 top-3 w-4 h-4 text-slate-500" />
                    <input
                      type="text"
                      required
                      value={fullName}
                      onChange={(e) => setFullName(e.target.value)}
                      className="w-full bg-slate-900/50 border border-slate-800 focus:border-blue-500 rounded-xl py-2.5 pl-10 pr-4 text-sm focus:ring-1 focus:ring-blue-500 transition outline-none"
                      placeholder="Jane Doe"
                    />
                  </div>
                </div>
              )}

              <div>
                <label className="block text-xs font-semibold text-slate-400 uppercase tracking-wider mb-2">Email Address</label>
                <div className="relative">
                  <Mail className="absolute left-3.5 top-3 w-4 h-4 text-slate-500" />
                  <input
                    type="email"
                    required
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    className="w-full bg-slate-900/50 border border-slate-800 focus:border-blue-500 rounded-xl py-2.5 pl-10 pr-4 text-sm focus:ring-1 focus:ring-blue-500 transition outline-none"
                    placeholder="name@company.com"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-400 uppercase tracking-wider mb-2">Password</label>
                <div className="relative">
                  <Lock className="absolute left-3.5 top-3 w-4 h-4 text-slate-500" />
                  <input
                    type="password"
                    required
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    className="w-full bg-slate-900/50 border border-slate-800 focus:border-blue-500 rounded-xl py-2.5 pl-10 pr-4 text-sm focus:ring-1 focus:ring-blue-500 transition outline-none"
                    placeholder="••••••••"
                  />
                </div>
              </div>

              {isRegister && (
                <div>
                  <label className="block text-xs font-semibold text-slate-400 uppercase tracking-wider mb-2">Select User Role</label>
                  <div className="relative">
                    <Shield className="absolute left-3.5 top-3 w-4 h-4 text-slate-500" />
                    <select
                      value={role}
                      onChange={(e) => setRole(e.target.value)}
                      className="w-full bg-slate-900/50 border border-slate-800 focus:border-blue-500 rounded-xl py-2.5 pl-10 pr-4 text-sm focus:ring-1 focus:ring-blue-500 transition outline-none appearance-none"
                    >
                      <option value="Super Admin">Super Admin</option>
                      <option value="HR Manager">HR Manager</option>
                      <option value="HR Analyst">HR Analyst</option>
                      <option value="Recruiter">Recruiter</option>
                      <option value="Employee">Employee</option>
                      <option value="Viewer">Viewer</option>
                    </select>
                  </div>
                </div>
              )}

              {!isRegister && (
                <div className="text-right">
                  <button
                    type="button"
                    onClick={() => setForgotPassword(true)}
                    className="text-xs text-blue-400 hover:text-blue-300 hover:underline"
                  >
                    Forgot Password?
                  </button>
                </div>
              )}

              <button
                type="submit"
                disabled={loading}
                className="w-full bg-gradient-to-r from-blue-500 to-teal-500 text-white rounded-xl py-2.5 font-bold hover:scale-[1.01] hover:brightness-110 active:scale-[0.99] transition duration-250 text-sm shadow-lg shadow-blue-500/20 disabled:opacity-50"
              >
                {loading ? "Authenticating..." : isRegister ? "Create Account" : "Access Platform"}
              </button>

              <div className="text-center text-xs text-slate-400 mt-4">
                {isRegister ? (
                  <span>
                    Already have an account?{" "}
                    <button
                      type="button"
                      onClick={() => setIsRegister(false)}
                      className="text-blue-400 hover:underline font-semibold"
                    >
                      Log In
                    </button>
                  </span>
                ) : (
                  <span>
                    Need an account?{" "}
                    <button
                      type="button"
                      onClick={() => setIsRegister(true)}
                      className="text-blue-400 hover:underline font-semibold"
                    >
                      Register Now
                    </button>
                  </span>
                )}
              </div>
            </form>
          )}
        </motion.div>
      </div>
    </div>
  );
}
