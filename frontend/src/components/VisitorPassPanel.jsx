import { useEffect, useMemo, useState } from "react";
import { QRCodeSVG } from "qrcode.react";
import { Ticket, RefreshCw, XCircle, X } from "lucide-react";
import { apiRequest } from "../api/client";

export default function VisitorPassPanel({ token }) {
  const [flats, setFlats] = useState([]);
  const [passes, setPasses] = useState([]);
  const [loading, setLoading] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [activePassQr, setActivePassQr] = useState(null);

  const [flatId, setFlatId] = useState("");
  const [visitorName, setVisitorName] = useState("");
  const [visitorPhone, setVisitorPhone] = useState("");
  const [plateNumber, setPlateNumber] = useState("");
  const [vehicleType, setVehicleType] = useState("FOUR_WHEELER");
  const [purpose, setPurpose] = useState("Guest Visit");
  const [durationHours, setDurationHours] = useState("12");

  const loadData = async () => {
    setLoading(true);
    setError("");
    try {
      const [flatsData, passesData] = await Promise.all([
        apiRequest("/flats", { token }),
        apiRequest("/visitor-passes", { token }),
      ]);
      setFlats(flatsData);
      setPasses(passesData);
      if (flatsData.length > 0 && !flatId) {
        setFlatId(String(flatsData[0].id));
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const flatMap = useMemo(() => {
    const map = new Map();
    flats.forEach((f) => map.set(f.id, f));
    return map;
  }, [flats]);

  const handleCreatePass = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    setError("");
    setMessage("");
    try {
      const created = await apiRequest("/visitor-passes", {
        method: "POST",
        token,
        body: {
          flat_id: Number(flatId),
          visitor_name: visitorName.trim(),
          visitor_phone: visitorPhone.trim() || null,
          registration_number: plateNumber.trim().toUpperCase(),
          vehicle_type: vehicleType,
          purpose: purpose.trim() || "Guest Visit",
          duration_hours: Number(durationHours),
        },
      });
      setVisitorName("");
      setVisitorPhone("");
      setPlateNumber("");
      setActivePassQr(created);
      setMessage(`Issued temporary visitor pass for ${created.registration_number}.`);
      await loadData();
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  const handleRevokePass = async (passId) => {
    setError("");
    setMessage("");
    try {
      await apiRequest(`/visitor-passes/${passId}/revoke`, {
        method: "POST",
        token,
      });
      setMessage(`Visitor pass #${passId} revoked.`);
      await loadData();
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h2 className="text-lg font-bold text-blue-950 flex items-center gap-2">
          <Ticket className="w-5 h-5 text-blue-800" />
          Arihant Aaradhya Phase 1 — Temporary Visitor Vehicle Passes
        </h2>
        <button
          type="button"
          onClick={loadData}
          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-white border border-slate-300 text-sm font-medium text-slate-700 hover:bg-slate-50"
        >
          <RefreshCw className={`w-4 h-4 ${loading ? "animate-spin" : ""}`} />
          Refresh
        </button>
      </div>

      {message && (
        <div className="rounded-lg bg-emerald-50 border border-emerald-200 px-4 py-2.5 text-sm text-emerald-900">
          {message}
        </div>
      )}
      {error && (
        <div className="rounded-lg bg-red-50 border border-red-200 px-4 py-2.5 text-sm text-red-800">
          {error}
        </div>
      )}

      <form
        onSubmit={handleCreatePass}
        className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm space-y-4"
      >
        <h3 className="font-bold text-blue-950 text-sm">Issue Guest / Visitor Pass</h3>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Host Flat</label>
            <select
              value={flatId}
              onChange={(e) => setFlatId(e.target.value)}
              required
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm bg-white"
            >
              {flats.map((f) => (
                <option key={f.id} value={f.id}>
                  {f.wing}-{f.flat_number}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Visitor Name</label>
            <input
              type="text"
              value={visitorName}
              onChange={(e) => setVisitorName(e.target.value)}
              placeholder="Guest full name"
              required
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Visitor Phone</label>
            <input
              type="text"
              value={visitorPhone}
              onChange={(e) => setVisitorPhone(e.target.value)}
              placeholder="Optional mobile"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Vehicle Plate</label>
            <input
              type="text"
              value={plateNumber}
              onChange={(e) => setPlateNumber(e.target.value)}
              placeholder="MH04CD5678"
              required
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm uppercase"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Vehicle Type</label>
            <select
              value={vehicleType}
              onChange={(e) => setVehicleType(e.target.value)}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm bg-white"
            >
              <option value="FOUR_WHEELER">FOUR_WHEELER</option>
              <option value="TWO_WHEELER">TWO_WHEELER</option>
            </select>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Validity Window</label>
            <select
              value={durationHours}
              onChange={(e) => setDurationHours(e.target.value)}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm bg-white"
            >
              <option value="4">4 Hours</option>
              <option value="12">12 Hours</option>
              <option value="24">24 Hours</option>
              <option value="48">48 Hours</option>
              <option value="168">7 Days</option>
            </select>
          </div>

          <div className="sm:col-span-2">
            <label className="block text-xs font-semibold text-slate-700 mb-1">Purpose</label>
            <input
              type="text"
              value={purpose}
              onChange={(e) => setPurpose(e.target.value)}
              placeholder="Guest Visit / Delivery / Maintenance"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
        </div>

        <button
          type="submit"
          disabled={submitting}
          className="px-4 py-2 rounded-lg bg-blue-950 text-white text-xs font-semibold hover:bg-blue-900 disabled:opacity-50"
        >
          {submitting ? "Generating Pass..." : "Generate Visitor QR Pass"}
        </button>
      </form>

      {activePassQr && (
        <div className="bg-white border border-blue-200 rounded-xl p-5 shadow-sm flex flex-col sm:flex-row items-center justify-between gap-6">
          <div className="flex flex-col sm:flex-row items-center gap-6">
            <QRCodeSVG value={activePassQr.qr_token} size={132} />
            <div className="space-y-1.5 text-sm">
              <div className="font-bold text-blue-950 text-base">
                Visitor Pass QR — {activePassQr.registration_number} ({activePassQr.visitor_name})
              </div>
              <div className="text-slate-600 text-xs">
                Valid until: <span className="font-mono">{activePassQr.valid_until}</span> | Status:{" "}
                <span className="font-semibold text-emerald-700">{activePassQr.status}</span>
              </div>
              <div className="text-xs font-mono bg-slate-100 p-2 rounded break-all border border-slate-200">
                {activePassQr.qr_token}
              </div>
            </div>
          </div>
          <button
            type="button"
            onClick={() => setActivePassQr(null)}
            className="self-start text-slate-400 hover:text-slate-700"
          >
            <X className="w-5 h-5" />
          </button>
        </div>
      )}

      <div className="bg-white border border-slate-200 rounded-xl overflow-hidden shadow-sm">
        <div className="px-4 py-3 border-b border-slate-200 bg-slate-50 font-bold text-sm text-blue-950">
          Visitor Passes ({passes.length})
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead className="bg-slate-50 text-slate-600 text-xs uppercase border-b border-slate-200">
              <tr>
                <th className="px-4 py-2.5">Plate</th>
                <th className="px-4 py-2.5">Visitor & Flat</th>
                <th className="px-4 py-2.5">Valid Until</th>
                <th className="px-4 py-2.5">Status</th>
                <th className="px-4 py-2.5 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {passes.map((p) => {
                const f = flatMap.get(p.flat_id);
                return (
                  <tr key={p.id} className="hover:bg-slate-50/70">
                    <td className="px-4 py-2.5 font-mono font-semibold">{p.registration_number}</td>
                    <td className="px-4 py-2.5 text-xs">
                      <div className="font-semibold">{p.visitor_name}</div>
                      <div className="text-slate-500">
                        {f ? `${f.wing}-${f.flat_number}` : `Flat #${p.flat_id}`} • {p.purpose || "Guest"}
                      </div>
                    </td>
                    <td className="px-4 py-2.5 font-mono text-xs">{p.valid_until}</td>
                    <td className="px-4 py-2.5">
                      <span
                        className={`px-2 py-0.5 rounded-full text-xs font-semibold ${
                          p.status === "ACTIVE"
                            ? "bg-emerald-50 text-emerald-800"
                            : "bg-amber-50 text-amber-800"
                        }`}
                      >
                        {p.status}
                      </span>
                    </td>
                    <td className="px-4 py-2.5 text-right space-x-2">
                      <button
                        type="button"
                        onClick={() => setActivePassQr(p)}
                        className="px-2.5 py-1 rounded bg-blue-900 text-white text-xs font-medium hover:bg-blue-800"
                      >
                        Show QR
                      </button>
                      {p.status === "ACTIVE" && (
                        <button
                          type="button"
                          onClick={() => handleRevokePass(p.id)}
                          className="inline-flex items-center gap-1 px-2.5 py-1 rounded bg-red-600 text-white text-xs font-medium hover:bg-red-700"
                        >
                          <XCircle className="w-3.5 h-3.5" />
                          Revoke
                        </button>
                      )}
                    </td>
                  </tr>
                );
              })}
              {passes.length === 0 && (
                <tr>
                  <td colSpan={5} className="px-4 py-6 text-center text-slate-500">
                    No visitor passes issued yet.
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
