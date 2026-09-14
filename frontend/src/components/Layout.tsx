import React, { useState, useEffect } from "react";
import { Link, useNavigate, useLocation } from "react-router-dom";
import { 
  LayoutDashboard, Users, BarChart3, LogOut, Sun, Moon, Menu, X, Shield, Settings, User 
} from "lucide-react";
import { motion, AnimatePresence } from "framer-motion";

interface LayoutProps {
  children: React.ReactNode;
}

export default function Layout({ children }: LayoutProps) {
  const navigate = useNavigate();
  const location = useLocation();
  const [theme, setTheme] = useState<"light" | "dark">(
    (localStorage.getItem("theme") as "light" | "dark") || "light"
  );
  const [isSidebarOpen, setIsSidebarOpen] = useState(true);
  
  const userStr = localStorage.getItem("user");
  const user = userStr ? JSON.parse(userStr) : { full_name: "HR Admin", role: "HR Manager", email: "hr@company.com" };

  useEffect(() => {
    const root = window.document.documentElement;
    if (theme === "dark") {
      root.classList.add("dark");
    } else {
      root.classList.remove("dark");
    }
    localStorage.setItem("theme", theme);
  }, [theme]);

  const toggleTheme = () => {
    setTheme(theme === "light" ? "dark" : "light");
  };

  const handleLogout = () => {
    localStorage.removeItem("token");
    localStorage.removeItem("refresh_token");
    localStorage.removeItem("user");
    navigate("/login");
  };

  const menuItems = [
    { name: "Executive Dashboard", path: "/", icon: LayoutDashboard },
    { name: "Employee Directory", path: "/directory", icon: Users },
    { name: "Analytics Center", path: "/analytics", icon: BarChart3 },
  ];

  return (
    <div className="min-h-screen flex bg-background text-foreground transition-colors duration-300">
      
      {/* Desktop Sidebar */}
      <aside className={`glass-sidebar hidden md:flex flex-col fixed inset-y-0 left-0 z-20 transition-all duration-300 ${isSidebarOpen ? "w-64" : "w-20"}`}>
        <div className="h-16 flex items-center justify-between px-6 border-b border-slate-200/50 dark:border-slate-800/50">
          <Link to="/" className="flex items-center gap-2 font-bold text-lg text-primary tracking-wide">
            <BarChart3 className="w-6 h-6 text-primary animate-pulse" />
            <span className={`${isSidebarOpen ? "block" : "hidden"} transition-all duration-300 font-extrabold text-transparent bg-clip-text bg-gradient-to-r from-blue-500 to-teal-500`}>
              HR Pulse
            </span>
          </Link>
          <button 
            onClick={() => setIsSidebarOpen(!isSidebarOpen)}
            className="text-slate-400 hover:text-slate-600 dark:hover:text-slate-200"
          >
            {isSidebarOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
          </button>
        </div>

        <nav className="flex-1 px-4 py-6 space-y-1">
          {menuItems.map((item) => {
            const isActive = location.pathname === item.path;
            const Icon = item.icon;
            return (
              <Link
                key={item.path}
                to={item.path}
                className={`flex items-center gap-4 px-4 py-3 rounded-xl transition-all duration-300 group ${
                  isActive 
                    ? "bg-primary text-primary-foreground shadow-lg shadow-primary/20 scale-[1.02]" 
                    : "text-slate-500 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-900 hover:text-slate-800 dark:hover:text-slate-100"
                }`}
              >
                <Icon className={`w-5 h-5 ${isActive ? "" : "group-hover:text-primary transition-colors"}`} />
                <span className={`${isSidebarOpen ? "block" : "hidden"} font-medium transition-all duration-300`}>
                  {item.name}
                </span>
              </Link>
            );
          })}
        </nav>

        {/* Sidebar Footer */}
        <div className="p-4 border-t border-slate-200/50 dark:border-slate-800/50">
          <div className="flex items-center gap-3 p-2 rounded-xl bg-slate-500/5 dark:bg-slate-400/5 mb-4">
            <div className="w-9 h-9 rounded-lg bg-gradient-to-tr from-blue-500 to-teal-400 flex items-center justify-center text-white font-bold text-sm shadow">
              {user.full_name.charAt(0)}
            </div>
            {isSidebarOpen && (
              <div className="flex-1 min-w-0">
                <p className="text-xs font-semibold truncate leading-none">{user.full_name}</p>
                <p className="text-[10px] text-slate-400 truncate mt-0.5 flex items-center gap-1 font-mono">
                  <Shield className="w-3 h-3 text-teal-500" />
                  {user.role}
                </p>
              </div>
            )}
          </div>
          
          <button
            onClick={handleLogout}
            className="w-full flex items-center gap-4 px-4 py-3 text-red-500 hover:bg-red-50 dark:hover:bg-red-950/20 rounded-xl transition-all duration-300 font-medium"
          >
            <LogOut className="w-5 h-5" />
            <span className={`${isSidebarOpen ? "block" : "hidden"} transition-all duration-300`}>
              Log Out
            </span>
          </button>
        </div>
      </aside>

      {/* Main Layout Area */}
      <div className={`flex-1 flex flex-col min-w-0 transition-all duration-300 ${isSidebarOpen ? "md:pl-64" : "md:pl-20"}`}>
        
        {/* Navigation Navbar */}
        <header className="glass-nav h-16 flex items-center justify-between px-6 z-10">
          <div className="flex items-center gap-4">
            <h1 className="font-semibold text-lg text-slate-800 dark:text-slate-100 capitalize">
              {location.pathname === "/" ? "Executive Dashboard" : location.pathname.substring(1).replace("-", " ")}
            </h1>
          </div>

          <div className="flex items-center gap-4">
            {/* Theme Toggle */}
            <button
              onClick={toggleTheme}
              className="p-2 rounded-xl bg-slate-100 dark:bg-slate-900 text-slate-500 dark:text-slate-400 hover:text-slate-800 dark:hover:text-slate-100 transition-all"
            >
              {theme === "light" ? <Moon className="w-5 h-5" /> : <Sun className="w-5 h-5" />}
            </button>

            {/* Quick Profile Dropdown Mock */}
            <div className="h-9 w-px bg-slate-200 dark:bg-slate-800" />
            
            <div className="flex items-center gap-2">
              <span className="text-sm font-semibold text-slate-600 dark:text-slate-300 hidden sm:inline">
                {user.full_name}
              </span>
              <div className="w-8 h-8 rounded-full bg-slate-100 dark:bg-slate-900 border border-slate-200 dark:border-slate-800 flex items-center justify-center text-slate-600 dark:text-slate-300">
                <User className="w-4 h-4" />
              </div>
            </div>
          </div>
        </header>

        {/* Page Content Container */}
        <main className="flex-1 p-6 md:p-8 max-w-[1600px] mx-auto w-full">
          <motion.div
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.3 }}
          >
            {children}
          </motion.div>
        </main>
      </div>
    </div>
  );
}
