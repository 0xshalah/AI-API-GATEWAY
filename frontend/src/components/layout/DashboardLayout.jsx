import React from "react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";
import {
  Activity,
  Boxes,
  FileText,
  LayoutDashboard,
  LogOut,
  ScrollText,
  Settings,
  Sparkles,
} from "lucide-react";
import { clearAdminToken } from "@/lib/api";

const NAV = [
  { to: "/", label: "Overview", icon: LayoutDashboard, testId: "nav-overview" },
  { to: "/logs", label: "Request Logs", icon: ScrollText, testId: "nav-logs" },
  { to: "/providers", label: "Providers", icon: Boxes, testId: "nav-providers" },
  { to: "/aliases", label: "Model Aliases", icon: Sparkles, testId: "nav-aliases" },
  { to: "/docs", label: "API Docs", icon: FileText, testId: "nav-docs" },
  { to: "/settings", label: "Settings", icon: Settings, testId: "nav-settings" },
];

export default function DashboardLayout() {
  const navigate = useNavigate();

  const logout = () => {
    clearAdminToken();
    navigate("/login");
  };

  return (
    <div
      className="min-h-screen flex"
      style={{ background: "var(--canvas)" }}
      data-testid="dashboard-shell"
    >
      {/* sidebar */}
      <aside
        className="w-[248px] shrink-0 flex flex-col"
        style={{
          background: "var(--canvas)",
          borderRight: "1px solid var(--hairline)",
        }}
      >
        <div
          className="px-5 py-5 flex items-center gap-2"
          style={{ borderBottom: "1px solid var(--hairline)" }}
        >
          <Activity size={18} style={{ color: "var(--ink)" }} />
          <div className="flex flex-col leading-tight">
            <span
              className="serif text-[18px]"
              style={{ color: "var(--ink)" }}
            >
              Gateway
            </span>
            <span
              className="text-[11px] font-mono"
              style={{ color: "var(--ash)" }}
            >
              ai-api-gateway · v0.1
            </span>
          </div>
        </div>

        <nav className="px-3 py-4 flex flex-col gap-1 flex-1">
          {NAV.map(({ to, label, icon: Icon, testId }) => (
            <NavLink
              key={to}
              to={to}
              end={to === "/"}
              data-testid={testId}
              className={({ isActive }) =>
                `gw-side-link ${isActive ? "active" : ""}`
              }
            >
              <Icon size={15} />
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>

        <div
          className="px-3 py-4"
          style={{ borderTop: "1px solid var(--hairline)" }}
        >
          <button
            onClick={logout}
            className="gw-side-link w-full"
            data-testid="logout-button"
          >
            <LogOut size={15} />
            <span>Sign out</span>
          </button>
        </div>
      </aside>

      {/* main */}
      <main className="flex-1 min-w-0" style={{ background: "var(--canvas)" }}>
        <Outlet />
      </main>
    </div>
  );
}
