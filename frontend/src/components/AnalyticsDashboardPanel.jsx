import { useEffect, useState } from "react";
import { Download, Filter, RefreshCw, Search } from "lucide-react";
import { apiRequest } from "../api/client";

function formatTimestamp(iso) {
  if (!iso) return "—";
  const normalized = iso.endsWith("Z") || iso.includes("+") ? iso : `${iso}Z`;
  const d = new Date(normalized);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleString("en-IN", {
    day: "2-digit",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
    hour12: true,
  });
}

export default function AnalyticsDashboardPanel({ token }) {
  const [entries, setEntries] = useState([]);
  const [summary, setSummary] = useState({ total: 0, granted: 0, denied: 0 });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  // Filters
  const [search, setSearch] = useState("");
  const [outcome, setOutcome] = useState("ALL");
  const [accessFilter, setAccessFilter] = useState("ALL");
  const [scanMethod, setScanMethod] = useState("ALL");
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");

  const fetchEntries = async (overrides = {}) => {
    setLoading(true);
    setError("");
    const params = new URLSearchParams();

    const s = overrides.search ?? search;
    const o = overrides.outcome ?? outcome;
    const a = overrides.accessFilter ?? accessFilter;
    const m = overrides.scanMethod ?? scanMethod;
    const df = overrides.dateFrom ?? dateFrom;
    const dt = overrides.dateTo ?? dateTo;

    if (s.trim()) params.set("search", s.trim());
    if (o !== "ALL") params.set("outcome", o);
    if (a === "GRANTED") params.set("access_granted", "true");
    if (a === "DENIED") params.set("access_granted", "false");
    if (m !== "ALL") params.set("scan_method", m);
    if (df) params.set("date_from", df);
    if (dt) params.set("date_to", dt);

    const qs = params.toString();
    try {
      const data = await apiRequest(`/analytics/entries${qs ? `?${qs}` : ""}`, { token });
      setEntries(data.entries || []);
      setSummary(data.summary || { total: 0, granted: 0, denied: 0 });
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchEntries();
  }, []);

  const handleResetFilters = () => {
    setSearch("");
    setOutcome("ALL");
    setAccessFilter("ALL");
    setScanMethod("ALL");
    setDateFrom("");
    setDateTo("");
    fetchEntries({
      search: "",
      outcome: "ALL",
      accessFilter: "ALL",
      scanMethod: "ALL",
      dateFrom: "",
      dateTo: "",
    });
  };

  const handleExportCsv = () => {
    if (entries.length === 0) return;
    const headers = [
      "Scan ID",
      "Timestamp",
      "Plate",
      "Vehicle Type",
      "Flat",
      "Resident",
      "Scan Method",
      "Outcome",
      "Access Granted",
      "Scanned By",
    ];
    const rows = entries.map((e) => [
      e.scan_id,
      formatTimestamp(e.scanned_at),
      e.plate,
      e.vehicle_type,
      e.wing && e.flat_number ? `${e.wing}-${e.flat_number}` : "",
      e.resident_name || "",
      e.scan_method,
      e.outcome,
      e.access_granted ? "YES" : "NO",
      e.scanned_by || "",
    ]);
    const csv = [headers, ...rows]
      .map((r) => r.map((v) => `"${String(v ?? "").replace(/"/g, '""')}"`).join(","))
      .join("\n");
    const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `zsecurity_entries_${new Date().toISOString().slice(0, 10)}.csv`;
    link.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2 className="text-lg font-bold text-blue-950">
          Arihant Aaradhya Phase 1 — Vehicle Entry Logs & Analytics
        </h2>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={handleExportCsv}
            disabled={entries.length === 0}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-blue-950 text-white text-xs font-semibold hover:bg-blue-900 disabled:opacity-40"
          >
            <Download className="w-4 h-4" />
            Export CSV
          </button>
          <button
            type="button"
            onClick={() => fetchEntries()}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-white border border-slate-300 text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            <RefreshCw className={`w-4 h-4 ${loading ? "animate-spin" : ""}`} />
            Refresh
          </button>
        </div>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-sm">
          <div className="text-xs font-semibold text-slate-500 uppercase">Total Entries</div>
          <div className="text-2xl font-bold text-blue-950 mt-1">{summary.total}</div>
        </div>
        <div className="bg-white border border-emerald-200 rounded-xl p-4 shadow-sm">
          <div className="text-xs font-semibold text-emerald-700 uppercase">Access Granted</div>
          <div className="text-2xl font-bold text-emerald-800 mt-1">{summary.granted}</div>
        </div>
        <div className="bg-white border border-red-200 rounded-xl p-4 shadow-sm">
          <div className="text-xs font-semibold text-red-700 uppercase">Access Denied</div>
          <div className="text-2xl font-bold text-red-800 mt-1">{summary.denied}</div>
        </div>
      </div>

      {/* Filter Bar */}
      <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-sm space-y-3">
        <div className="flex items-center justify-between">
          <h3 className="text-sm font-bold text-blue-950 flex items-center gap-1.5">
            <Filter className="w-4 h-4 text-blue-800" />
            Filter Vehicle Entries
          </h3>
          <button
            type="button"
            onClick={handleResetFilters}
            className="text-xs font-semibold text-blue-900 hover:underline"
          >
            Reset Filters
          </button>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-6 gap-2.5">
          <div className="relative lg:col-span-2">
            <Search className="w-4 h-4 text-slate-400 absolute left-2.5 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Plate, resident, wing, flat..."
              className="w-full pl-8 pr-3 py-1.5 rounded-lg border border-slate-300 text-xs bg-white"
            />
          </div>

          <select
            value={accessFilter}
            onChange={(e) => setAccessFilter(e.target.value)}
            className="px-2.5 py-1.5 rounded-lg border border-slate-300 text-xs bg-white"
          >
            <option value="ALL">All Access</option>
            <option value="GRANTED">Granted Only</option>
            <option value="DENIED">Denied Only</option>
          </select>

          <select
            value={outcome}
            onChange={(e) => setOutcome(e.target.value)}
            className="px-2.5 py-1.5 rounded-lg border border-slate-300 text-xs bg-white"
          >
            <option value="ALL">All Outcomes</option>
            <option value="VALID_ACTIVE">VALID_ACTIVE</option>
            <option value="VISITOR_GRANTED">VISITOR_GRANTED</option>
            <option value="PLATE_MISMATCH">PLATE_MISMATCH</option>
            <option value="VISITOR_PASS_EXPIRED">VISITOR_PASS_EXPIRED</option>
            <option value="VISITOR_PASS_REVOKED">VISITOR_PASS_REVOKED</option>
            <option value="REVOKED_QR">REVOKED_QR</option>
            <option value="UNKNOWN_QR">UNKNOWN_QR</option>
          </select>

          <input
            type="date"
            value={dateFrom}
            onChange={(e) => setDateFrom(e.target.value)}
            className="px-2.5 py-1.5 rounded-lg border border-slate-300 text-xs bg-white"
            title="From date"
          />

          <input
            type="date"
            value={dateTo}
            onChange={(e) => setDateTo(e.target.value)}
            className="px-2.5 py-1.5 rounded-lg border border-slate-300 text-xs bg-white"
            title="To date"
          />
        </div>

        <div className="flex items-center justify-between pt-1">
          <select
            value={scanMethod}
            onChange={(e) => setScanMethod(e.target.value)}
            className="px-2.5 py-1.5 rounded-lg border border-slate-300 text-xs bg-white"
          >
            <option value="ALL">All Methods</option>
            <option value="QR_SCAN">QR_SCAN</option>
            <option value="MANUAL_TOKEN">MANUAL_TOKEN</option>
          </select>
          <button
            type="button"
            onClick={() => fetchEntries()}
            className="px-4 py-1.5 rounded-lg bg-blue-900 text-white text-xs font-semibold hover:bg-blue-800"
          >
            Apply Filters
          </button>
        </div>
      </div>

      {error && (
        <div className="rounded-lg bg-red-50 border border-red-200 px-4 py-2.5 text-sm text-red-800">
          {error}
        </div>
      )}

      {/* Vehicle Entries Table */}
      <div className="bg-white border border-slate-200 rounded-xl overflow-hidden shadow-sm">
        <div className="px-4 py-3 border-b border-slate-200 bg-slate-50 font-bold text-sm text-blue-950">
          Recent Vehicle Entries ({entries.length})
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead className="bg-slate-50 text-slate-600 text-xs uppercase border-b border-slate-200">
              <tr>
                <th className="px-4 py-2.5">Timestamp</th>
                <th className="px-4 py-2.5">Plate</th>
                <th className="px-4 py-2.5">Type</th>
                <th className="px-4 py-2.5">Flat / Resident</th>
                <th className="px-4 py-2.5">Method</th>
                <th className="px-4 py-2.5">Outcome</th>
                <th className="px-4 py-2.5">Verified By</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {entries.map((e) => (
                <tr key={e.scan_id} className="hover:bg-slate-50/70">
                  <td className="px-4 py-2.5 text-xs font-mono text-slate-700 whitespace-nowrap">
                    {formatTimestamp(e.scanned_at)}
                  </td>
                  <td className="px-4 py-2.5 font-mono font-semibold text-slate-900">
                    {e.plate}
                  </td>
                  <td className="px-4 py-2.5 text-xs text-slate-600">{e.vehicle_type}</td>
                  <td className="px-4 py-2.5 text-xs">
                    {e.wing && e.flat_number ? `${e.wing}-${e.flat_number}` : "—"}
                    {e.resident_name ? ` • ${e.resident_name}` : ""}
                  </td>
                  <td className="px-4 py-2.5 text-xs font-mono">{e.scan_method}</td>
                  <td className="px-4 py-2.5">
                    <span
                      className={`px-2 py-0.5 rounded-full text-xs font-semibold ${
                        e.access_granted
                          ? "bg-emerald-50 text-emerald-800"
                          : "bg-red-50 text-red-800"
                      }`}
                    >
                      {e.outcome}
                    </span>
                  </td>
                  <td className="px-4 py-2.5 text-xs text-slate-600">{e.scanned_by || "—"}</td>
                </tr>
              ))}
              {entries.length === 0 && !loading && (
                <tr>
                  <td colSpan={7} className="px-4 py-6 text-center text-slate-500">
                    No vehicle entries match the selected filters.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
