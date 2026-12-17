import { useState } from "react";
import { LogOut, Shield } from "lucide-react";
import { apiRequest } from "./api/client";
import GateScannerPanel from "./components/GateScannerPanel";
import AdminManagementPanel from "./components/AdminManagementPanel";
import AnalyticsDashboardPanel from "./components/AnalyticsDashboardPanel";
import VisitorPassPanel from "./components/VisitorPassPanel";

export default function App() {
  const [authState, setAuthState] = useState(null);
  const [email, setEmail] = useState("admin@zsecurity.example");
  const [password, setPassword] = useState("Admin@12345");
  const [loginError, setLoginError] = useState("");
  const [loggingIn, setLoggingIn] = useState(false);

  const roles = authState?.user?.roles || [];
  const isAdmin = roles.includes("ADMIN");
  const [activeTab, setActiveTab] = useState("scan");

  const handleLogin = async (e) => {
    e.preventDefault();
    setLoginError("");
    setLoggingIn(true);
    try {
      const data = await apiRequest("/auth/login", {
        method: "POST",
        body: { email: email.trim(), password },
      });
      setAuthState(data);
      setActiveTab(data.user.roles.includes("ADMIN") ? "analytics" : "scan");
    } catch (err) {
      setLoginError(err.message);
    } finally {
      setLoggingIn(false);
    }
  };

  const handleLogout = () => {
    setAuthState(null);
    setActiveTab("scan");
  };

  if (!authState) {
    return (
      <div className="min-h-screen bg-slate-50 flex flex-col justify-center items-center p-4">
        <div className="w-full max-w-md bg-white border border-slate-200 rounded-2xl shadow-sm overflow-hidden">
          <div className="bg-blue-950 text-white px-6 py-5">
            <div className="flex items-center gap-2.5">
              <Shield className="w-6 h-6 text-blue-200" />
              <div>
                <h1 className="text-xl font-bold tracking-tight">ZSecurity</h1>
                <p className="text-xs text-blue-200">
                  Arihant Aaradhya Phase 1 — Vehicle Identity & Gate Control
                </p>
              </div>
            </div>
          </div>

          <form onSubmit={handleLogin} className="p-6 space-y-4">
            <div>
              <label className="block text-sm font-semibold text-slate-700 mb-1">
                Email Address
              </label>
              <input
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-800"
              />
            </div>

            <div>
              <label className="block text-sm font-semibold text-slate-700 mb-1">
                Password
              </label>
              <input
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-800"
              />
            </div>

            {loginError && (
              <div className="rounded-lg bg-red-50 border border-red-200 px-3 py-2 text-sm text-red-700">
                {loginError}
              </div>
            )}

            <button
              type="submit"
              disabled={loggingIn}
              className="w-full py-2.5 px-4 rounded-lg bg-blue-950 text-white font-semibold text-sm hover:bg-blue-900 disabled:opacity-50"
            >
              {loggingIn ? "Signing in..." : "Sign In"}
            </button>
          </form>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <header className="bg-blue-950 text-white border-b border-blue-900">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 py-4 flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <Shield className="w-6 h-6 text-blue-200" />
            <div>
              <h1 className="text-lg font-bold tracking-tight">ZSecurity</h1>
              <p className="text-xs text-blue-200">
                Arihant Aaradhya Phase 1 • {authState.user.full_name} ({roles.join(", ")})
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => setActiveTab("scan")}
              className={`px-3.5 py-1.5 rounded-lg text-sm font-medium ${
                activeTab === "scan"
                  ? "bg-white text-blue-950"
                  : "bg-blue-900/70 text-blue-100 hover:bg-blue-900"
              }`}
            >
              Gate Scan
            </button>

            <button
              type="button"
              onClick={() => setActiveTab("visitors")}
              className={`px-3.5 py-1.5 rounded-lg text-sm font-medium ${
                activeTab === "visitors"
                  ? "bg-white text-blue-950"
                  : "bg-blue-900/70 text-blue-100 hover:bg-blue-900"
              }`}
            >
              Visitor Passes
            </button>

            {isAdmin && (
              <>
                <button
                  type="button"
                  onClick={() => setActiveTab("manage")}
                  className={`px-3.5 py-1.5 rounded-lg text-sm font-medium ${
                    activeTab === "manage"
                      ? "bg-white text-blue-950"
                      : "bg-blue-900/70 text-blue-100 hover:bg-blue-900"
                  }`}
                >
                  Management
                </button>
                <button
                  type="button"
                  onClick={() => setActiveTab("analytics")}
                  className={`px-3.5 py-1.5 rounded-lg text-sm font-medium ${
                    activeTab === "analytics"
                      ? "bg-white text-blue-950"
                      : "bg-blue-900/70 text-blue-100 hover:bg-blue-900"
                  }`}
                >
                  Analytics
                </button>
              </>
            )}

            <button
              type="button"
              onClick={handleLogout}
              className="ml-2 inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-blue-900/70 text-blue-100 text-sm hover:bg-blue-900"
            >
              <LogOut className="w-4 h-4" />
              Sign Out
            </button>
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 sm:px-6 py-6">
        {activeTab === "scan" && <GateScannerPanel token={authState.access_token} />}
        {activeTab === "visitors" && <VisitorPassPanel token={authState.access_token} />}
        {activeTab === "manage" && isAdmin && (
          <AdminManagementPanel token={authState.access_token} />
        )}
        {activeTab === "analytics" && isAdmin && (
          <AnalyticsDashboardPanel token={authState.access_token} />
        )}
      </main>
    </div>
  );
}
