import { useEffect, useRef, useState } from "react";
import { Html5Qrcode } from "html5-qrcode";
import { Camera, CheckCircle2, ShieldAlert, StopCircle, ScanLine } from "lucide-react";
import { apiRequest } from "../api/client";

export default function GateScannerPanel({ token }) {
  const [qrToken, setQrToken] = useState("");
  const [attemptedPlate, setAttemptedPlate] = useState("");
  const [scanMethod, setScanMethod] = useState("QR_SCAN");
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [cameraActive, setCameraActive] = useState(false);

  const scannerRef = useRef(null);
  const readerContainerId = "zsecurity-qr-reader";

  const stopCamera = async () => {
    if (scannerRef.current) {
      try {
        if (scannerRef.current.isScanning) {
          await scannerRef.current.stop();
        }
        await scannerRef.current.clear();
      } catch {
        // Ignore cleanup errors on unmount/stop
      }
      scannerRef.current = null;
    }
    setCameraActive(false);
  };

  useEffect(() => {
    return () => {
      stopCamera();
    };
  }, []);

  const verifyPayload = async (tokenValue, methodValue, plateValue) => {
    setError("");
    setSubmitting(true);
    try {
      const resp = await apiRequest("/scans/verify", {
        method: "POST",
        token,
        body: {
          qr_token: tokenValue.trim(),
          scan_method: methodValue,
          attempted_plate: plateValue.trim() ? plateValue.trim() : null,
        },
      });
      setResult(resp);
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  const startCamera = async () => {
    setError("");
    try {
      await stopCamera();
      const instance = new Html5Qrcode(readerContainerId);
      scannerRef.current = instance;
      setCameraActive(true);
      await instance.start(
        { facingMode: "environment" },
        { fps: 10, qrbox: { width: 220, height: 220 } },
        async (decodedText) => {
          setQrToken(decodedText);
          setScanMethod("QR_SCAN");
          await stopCamera();
          await verifyPayload(decodedText, "QR_SCAN", attemptedPlate);
        },
        () => {}
      );
    } catch (err) {
      setCameraActive(false);
      setError(`Camera unavailable or permission denied: ${err.message || err}`);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!qrToken.trim()) {
      setError("Enter or scan a QR token first.");
      return;
    }
    await verifyPayload(qrToken, scanMethod, attemptedPlate);
  };

  return (
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
      <div className="bg-white border border-slate-200 rounded-xl p-6 shadow-sm">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-lg font-bold text-blue-950 flex items-center gap-2">
            <ScanLine className="w-5 h-5 text-blue-800" />
            Gate QR Verification
          </h2>
          {!cameraActive ? (
            <button
              type="button"
              onClick={startCamera}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-blue-900 text-white text-sm font-medium hover:bg-blue-800"
            >
              <Camera className="w-4 h-4" />
              Start Camera
            </button>
          ) : (
            <button
              type="button"
              onClick={stopCamera}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-red-600 text-white text-sm font-medium hover:bg-red-700"
            >
              <StopCircle className="w-4 h-4" />
              Stop Camera
            </button>
          )}
        </div>

        <div
          id={readerContainerId}
          className={`w-full rounded-lg overflow-hidden border border-slate-200 bg-slate-50 mb-4 ${
            cameraActive ? "min-h-[240px]" : "hidden"
          }`}
        />

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-sm font-semibold text-slate-700 mb-1">
              QR Token Payload
            </label>
            <input
              type="text"
              value={qrToken}
              onChange={(e) => setQrToken(e.target.value)}
              placeholder="Paste or scan vehicle QR token"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900 focus:outline-none focus:ring-2 focus:ring-blue-800"
            />
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-semibold text-slate-700 mb-1">
                Attempted Number Plate (Optional)
              </label>
              <input
                type="text"
                value={attemptedPlate}
                onChange={(e) => setAttemptedPlate(e.target.value)}
                placeholder="e.g. MH04AB1234"
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900 uppercase focus:outline-none focus:ring-2 focus:ring-blue-800"
              />
            </div>

            <div>
              <label className="block text-sm font-semibold text-slate-700 mb-1">
                Scan Method
              </label>
              <select
                value={scanMethod}
                onChange={(e) => setScanMethod(e.target.value)}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900 bg-white focus:outline-none focus:ring-2 focus:ring-blue-800"
              >
                <option value="QR_SCAN">QR_SCAN</option>
                <option value="MANUAL_TOKEN">MANUAL_TOKEN</option>
              </select>
            </div>
          </div>

          {error && (
            <div className="rounded-lg bg-red-50 border border-red-200 px-3 py-2 text-sm text-red-700">
              {error}
            </div>
          )}

          <button
            type="submit"
            disabled={submitting}
            className="w-full py-2.5 px-4 rounded-lg bg-blue-950 text-white font-semibold text-sm hover:bg-blue-900 disabled:opacity-50"
          >
            {submitting ? "Verifying..." : "Verify at Gate"}
          </button>
        </form>
      </div>

      <div className="bg-white border border-slate-200 rounded-xl p-6 shadow-sm">
        <h2 className="text-lg font-bold text-blue-950 mb-4">Verification Result</h2>

        {!result ? (
          <div className="rounded-lg border border-dashed border-slate-300 p-8 text-center text-sm text-slate-500">
            Scan a QR code or submit a token to view gate clearance details.
          </div>
        ) : (
          <div className="space-y-4">
            <div
              className={`rounded-xl p-4 border flex items-center justify-between ${
                result.access_granted
                  ? "bg-emerald-50 border-emerald-200 text-emerald-950"
                  : "bg-red-50 border-red-200 text-red-950"
              }`}
            >
              <div className="flex items-center gap-3">
                {result.access_granted ? (
                  <CheckCircle2 className="w-7 h-7 text-emerald-700 shrink-0" />
                ) : (
                  <ShieldAlert className="w-7 h-7 text-red-700 shrink-0" />
                )}
                <div>
                  <div className="text-base font-bold">
                    {result.access_granted ? "ACCESS GRANTED" : "ACCESS DENIED"}
                  </div>
                  <div className="text-xs font-semibold uppercase tracking-wide">
                    Outcome: {result.outcome}
                  </div>
                </div>
              </div>
              <span className="text-xs font-mono bg-white/80 px-2.5 py-1 rounded border border-slate-200">
                Scan #{result.scan_id}
              </span>
            </div>

            <dl className="grid grid-cols-2 gap-3 text-sm border-t border-slate-100 pt-4">
              <div>
                <dt className="text-slate-500 text-xs">Registration Number</dt>
                <dd className="font-semibold text-slate-900">
                  {result.registration_number || "—"}
                </dd>
              </div>
              <div>
                <dt className="text-slate-500 text-xs">Vehicle Type</dt>
                <dd className="font-semibold text-slate-900">
                  {result.vehicle_type || "—"}
                </dd>
              </div>
              <div>
                <dt className="text-slate-500 text-xs">Wing & Flat</dt>
                <dd className="font-semibold text-slate-900">
                  {result.wing && result.flat_number
                    ? `${result.wing}-${result.flat_number}`
                    : "—"}
                </dd>
              </div>
              <div>
                <dt className="text-slate-500 text-xs">Resident</dt>
                <dd className="font-semibold text-slate-900">
                  {result.resident_name || "—"}
                </dd>
              </div>
              <div>
                <dt className="text-slate-500 text-xs">Plate Cross-Check</dt>
                <dd className="font-semibold text-slate-900">
                  {result.plate_matches === null
                    ? "Not checked"
                    : result.plate_matches
                      ? "Matched"
                      : "Mismatch"}
                </dd>
              </div>
              <div>
                <dt className="text-slate-500 text-xs">Scanned At</dt>
                <dd className="font-mono text-xs text-slate-700">
                  {result.scanned_at}
                </dd>
              </div>
            </dl>
          </div>
        )}
      </div>
    </div>
  );
}
