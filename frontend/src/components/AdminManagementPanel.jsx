import { useEffect, useMemo, useState } from "react";
import { QRCodeSVG } from "qrcode.react";
import {
  Building2,
  Car,
  Pencil,
  QrCode,
  RefreshCw,
  Search,
  ShieldCheck,
  Trash2,
  Upload,
  Users,
  X,
  XCircle,
} from "lucide-react";
import { apiRequest } from "../api/client";

function parseSimpleCsv(text) {
  const lines = text
    .split(/\r?\n/)
    .map((l) => l.trim())
    .filter(Boolean);
  if (lines.length < 2) return [];

  const headers = lines[0].split(",").map((h) => h.trim().toLowerCase());
  return lines.slice(1).map((line, idx) => {
    const cols = line.split(",").map((c) => c.trim());
    const row = { _line: idx + 2 };
    headers.forEach((h, i) => {
      row[h] = cols[i] ?? "";
    });
    return row;
  });
}

async function tryMutate(path, payload, token) {
  try {
    return await apiRequest(path, { method: "PATCH", token, body: payload });
  } catch (patchErr) {
    return await apiRequest(path, { method: "PUT", token, body: payload }).catch((putErr) => {
      throw new Error(putErr.message || patchErr.message);
    });
  }
}

export default function AdminManagementPanel({ token }) {
  const [flats, setFlats] = useState([]);
  const [residents, setResidents] = useState([]);
  const [vehicles, setVehicles] = useState([]);
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [issuedQr, setIssuedQr] = useState(null);

  // Create Flat
  const [wing, setWing] = useState("A");
  const [flatNumber, setFlatNumber] = useState("");
  const [floorNumber, setFloorNumber] = useState("1");

  // Create Resident
  const [residentFlatId, setResidentFlatId] = useState("");
  const [residentName, setResidentName] = useState("");
  const [residentPhone, setResidentPhone] = useState("");

  // Create Vehicle
  const [vehicleResidentId, setVehicleResidentId] = useState("");
  const [vehicleFlatId, setVehicleFlatId] = useState("");
  const [plateNumber, setPlateNumber] = useState("");
  const [vehicleType, setVehicleType] = useState("FOUR_WHEELER");

  // Search & Filter
  const [searchQuery, setSearchQuery] = useState("");
  const [statusFilter, setStatusFilter] = useState("ALL");

  // Edit Flat Modal
  const [editingFlat, setEditingFlat] = useState(null);
  const [editWing, setEditWing] = useState("A");
  const [editFlatNo, setEditFlatNo] = useState("");
  const [editFloorNo, setEditFloorNo] = useState("");
  const [editOccupied, setEditOccupied] = useState(true);
  const [savingFlat, setSavingFlat] = useState(false);
  const [confirmDeleteFlatId, setConfirmDeleteFlatId] = useState(null);

  // Edit Resident Modal
  const [editingResident, setEditingResident] = useState(null);
  const [editResName, setEditResName] = useState("");
  const [editResPhone, setEditResPhone] = useState("");
  const [editResFlatId, setEditResFlatId] = useState("");
  const [editResActive, setEditResActive] = useState(true);
  const [savingResident, setSavingResident] = useState(false);
  const [confirmDeleteResidentId, setConfirmDeleteResidentId] = useState(null);

  // Edit Vehicle Modal
  const [editingVehicle, setEditingVehicle] = useState(null);
  const [editPlate, setEditPlate] = useState("");
  const [editType, setEditType] = useState("FOUR_WHEELER");
  const [editResidentId, setEditResidentId] = useState("");
  const [editFlatId, setEditFlatId] = useState("");
  const [editOperationalStatus, setEditOperationalStatus] = useState("ACTIVE");
  const [savingEdit, setSavingEdit] = useState(false);
  const [confirmDeleteId, setConfirmDeleteId] = useState(null);
  const [deletingId, setDeletingId] = useState(null);

  // CSV Batch Upload
  const [csvRows, setCsvRows] = useState([]);
  const [csvFileName, setCsvFileName] = useState("");
  const [uploadingCsv, setUploadingCsv] = useState(false);

  const loadAll = async () => {
    setLoading(true);
    setError("");
    try {
      const [flatsData, residentsData, vehiclesData] = await Promise.all([
        apiRequest("/flats", { token }),
        apiRequest("/residents", { token }),
        apiRequest("/vehicles", { token }),
      ]);
      setFlats(flatsData);
      setResidents(residentsData);
      setVehicles(vehiclesData);
      if (flatsData.length > 0 && !residentFlatId) {
        setResidentFlatId(String(flatsData[0].id));
        setVehicleFlatId(String(flatsData[0].id));
      }
      if (residentsData.length > 0 && !vehicleResidentId) {
        setVehicleResidentId(String(residentsData[0].id));
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAll();
  }, []);

  const flatMap = useMemo(() => {
    const map = new Map();
    flats.forEach((f) => map.set(f.id, f));
    return map;
  }, [flats]);

  const residentMap = useMemo(() => {
    const map = new Map();
    residents.forEach((r) => map.set(r.id, r));
    return map;
  }, [residents]);

  const filteredVehicles = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    return vehicles.filter((v) => {
      if (statusFilter !== "ALL" && v.operational_status !== statusFilter) {
        return false;
      }
      if (!q) return true;
      const flat = flatMap.get(v.flat_id);
      const resident = residentMap.get(v.resident_id);
      const flatLabel = flat ? `${flat.wing}-${flat.flat_number}`.toLowerCase() : "";
      const residentLabel = (resident?.full_name || "").toLowerCase();
      return (
        (v.registration_number || "").toLowerCase().includes(q) ||
        (v.vehicle_type || "").toLowerCase().includes(q) ||
        flatLabel.includes(q) ||
        residentLabel.includes(q)
      );
    });
  }, [vehicles, searchQuery, statusFilter, flatMap, residentMap]);

  // Flat CRUD
  const handleCreateFlat = async (e) => {
    e.preventDefault();
    setError("");
    setMessage("");
    try {
      await apiRequest("/flats", {
        method: "POST",
        token,
        body: {
          wing: wing.trim().toUpperCase(),
          flat_number: flatNumber.trim().toUpperCase(),
          floor_number: floorNumber ? Number(floorNumber) : null,
          is_occupied: true,
        },
      });
      setFlatNumber("");
      setMessage("Flat added successfully.");
      await loadAll();
    } catch (err) {
      setError(err.message);
    }
  };

  const openEditFlat = (f) => {
    setError("");
    setMessage("");
    setEditingFlat(f);
    setEditWing(f.wing || "A");
    setEditFlatNo(f.flat_number || "");
    setEditFloorNo(f.floor_number !== null && f.floor_number !== undefined ? String(f.floor_number) : "");
    setEditOccupied(Boolean(f.is_occupied));
  };

  const handleSaveFlat = async (e) => {
    e.preventDefault();
    if (!editingFlat) return;
    setSavingFlat(true);
    setError("");
    setMessage("");
    try {
      await tryMutate(
        `/flats/${editingFlat.id}`,
        {
          wing: editWing.trim().toUpperCase(),
          flat_number: editFlatNo.trim().toUpperCase(),
          floor_number: editFloorNo ? Number(editFloorNo) : null,
          is_occupied: editOccupied,
        },
        token
      );
      setEditingFlat(null);
      setMessage("Flat updated successfully.");
      await loadAll();
    } catch (err) {
      setError(err.message);
    } finally {
      setSavingFlat(false);
    }
  };

  const handleDeleteFlat = async (flatId) => {
    setError("");
    setMessage("");
    try {
      await apiRequest(`/flats/${flatId}`, { method: "DELETE", token });
      setConfirmDeleteFlatId(null);
      setMessage(`Deleted flat #${flatId}.`);
      await loadAll();
    } catch (err) {
      setError(err.message);
    }
  };

  // Resident CRUD
  const handleCreateResident = async (e) => {
    e.preventDefault();
    setError("");
    setMessage("");
    try {
      await apiRequest("/residents", {
        method: "POST",
        token,
        body: {
          flat_id: Number(residentFlatId),
          full_name: residentName.trim(),
          phone_number: residentPhone.trim() || null,
          is_active: true,
        },
      });
      setResidentName("");
      setResidentPhone("");
      setMessage("Resident registered successfully.");
      await loadAll();
    } catch (err) {
      setError(err.message);
    }
  };

  const openEditResident = (r) => {
    setError("");
    setMessage("");
    setEditingResident(r);
    setEditResName(r.full_name || "");
    setEditResPhone(r.phone_number || "");
    setEditResFlatId(r.flat_id ? String(r.flat_id) : "");
    setEditResActive(r.is_active !== false);
  };

  const handleSaveResident = async (e) => {
    e.preventDefault();
    if (!editingResident) return;
    setSavingResident(true);
    setError("");
    setMessage("");
    try {
      await tryMutate(
        `/residents/${editingResident.id}`,
        {
          flat_id: editResFlatId ? Number(editResFlatId) : null,
          full_name: editResName.trim(),
          phone_number: editResPhone.trim() || null,
          is_active: editResActive,
        },
        token
      );
      setEditingResident(null);
      setMessage("Resident updated successfully.");
      await loadAll();
    } catch (err) {
      setError(err.message);
    } finally {
      setSavingResident(false);
    }
  };

  const handleDeleteResident = async (residentId) => {
    setError("");
    setMessage("");
    try {
      await apiRequest(`/residents/${residentId}`, { method: "DELETE", token });
      setConfirmDeleteResidentId(null);
      setMessage(`Deleted resident #${residentId}.`);
      await loadAll();
    } catch (err) {
      setError(err.message);
    }
  };

  // Vehicle CRUD & Actions
  const handleCreateVehicle = async (e) => {
    e.preventDefault();
    setError("");
    setMessage("");
    try {
      await apiRequest("/vehicles", {
        method: "POST",
        token,
        body: {
          resident_id: Number(vehicleResidentId),
          flat_id: Number(vehicleFlatId),
          registration_number: plateNumber.trim().toUpperCase(),
          vehicle_type: vehicleType,
        },
      });
      setPlateNumber("");
      setMessage("Vehicle added with PENDING approval.");
      await loadAll();
    } catch (err) {
      setError(err.message);
    }
  };

  const openEditModal = (v) => {
    setError("");
    setMessage("");
    setEditingVehicle(v);
    setEditPlate(v.registration_number || "");
    setEditType(v.vehicle_type || "FOUR_WHEELER");
    setEditResidentId(v.resident_id ? String(v.resident_id) : "");
    setEditFlatId(v.flat_id ? String(v.flat_id) : "");
    setEditOperationalStatus(v.operational_status || "ACTIVE");
  };

  const handleSaveEdit = async (e) => {
    e.preventDefault();
    if (!editingVehicle) return;
    setSavingEdit(true);
    setError("");
    setMessage("");

    const payload = {
      registration_number: editPlate.trim().toUpperCase(),
      vehicle_type: editType,
      resident_id: editResidentId ? Number(editResidentId) : null,
      flat_id: editFlatId ? Number(editFlatId) : null,
      operational_status: editOperationalStatus,
    };

    try {
      await tryMutate(`/vehicles/${editingVehicle.id}`, payload, token);
      setEditingVehicle(null);
      setMessage(`Updated vehicle ${payload.registration_number}.`);
      await loadAll();
    } catch (err) {
      setError(err.message);
    } finally {
      setSavingEdit(false);
    }
  };

  const handleDeleteVehicle = async (vehicleId) => {
    setDeletingId(vehicleId);
    setError("");
    setMessage("");
    try {
      await apiRequest(`/vehicles/${vehicleId}`, { method: "DELETE", token });
      setConfirmDeleteId(null);
      setMessage(`Deleted vehicle #${vehicleId}.`);
      await loadAll();
    } catch (err) {
      setError(err.message);
    } finally {
      setDeletingId(null);
    }
  };

  const handleApprove = async (vehicleId) => {
    setError("");
    setMessage("");
    try {
      await apiRequest(`/vehicles/${vehicleId}/approve`, { method: "POST", token });
      setMessage(`Vehicle #${vehicleId} approved and activated.`);
      await loadAll();
    } catch (err) {
      setError(err.message);
    }
  };

  const handleRevoke = async (vehicleId) => {
    setError("");
    setMessage("");
    try {
      await apiRequest(`/vehicles/${vehicleId}/revoke`, {
        method: "POST",
        token,
        body: { reason: "Revoked via Admin Console" },
      });
      setMessage(`Vehicle #${vehicleId} and its active QR tokens revoked.`);
      await loadAll();
    } catch (err) {
      setError(err.message);
    }
  };

  const handleIssueQr = async (vehicleId) => {
    setError("");
    setMessage("");
    try {
      const qrData = await apiRequest("/qr/issue", {
        method: "POST",
        token,
        body: { vehicle_id: vehicleId },
      });
      setIssuedQr(qrData);
      setMessage(`Issued new QR token for ${qrData.registration_number}.`);
    } catch (err) {
      setError(err.message);
    }
  };

  const handleCsvFileChange = async (e) => {
    const file = e.target.files?.[0];
    setError("");
    setMessage("");
    if (!file) {
      setCsvRows([]);
      setCsvFileName("");
      return;
    }
    setCsvFileName(file.name);
    const text = await file.text();
    setCsvRows(parseSimpleCsv(text));
  };

  const handleUploadCsv = async () => {
    if (csvRows.length === 0) return;
    setUploadingCsv(true);
    setError("");
    setMessage("");

    let created = 0;
    let failed = 0;

    for (const row of csvRows) {
      const reg = (row.registration_number || row.plate || row.plate_number || "")
        .trim()
        .toUpperCase();
      const vType = (row.vehicle_type || row.type || "FOUR_WHEELER")
        .trim()
        .toUpperCase();

      let matchedFlatId = row.flat_id ? Number(row.flat_id) : null;
      if (!matchedFlatId && row.wing && row.flat_number) {
        const foundFlat = flats.find(
          (f) =>
            f.wing.toUpperCase() === row.wing.trim().toUpperCase() &&
            String(f.flat_number).toUpperCase() === row.flat_number.trim().toUpperCase()
        );
        if (foundFlat) matchedFlatId = foundFlat.id;
      }
      if (!matchedFlatId && vehicleFlatId) matchedFlatId = Number(vehicleFlatId);

      let matchedResidentId = row.resident_id ? Number(row.resident_id) : null;
      if (!matchedResidentId && row.resident_name) {
        const foundRes = residents.find(
          (r) => r.full_name.toLowerCase() === row.resident_name.trim().toLowerCase()
        );
        if (foundRes) matchedResidentId = foundRes.id;
      }
      if (!matchedResidentId && matchedFlatId) {
        const flatRes = residents.find((r) => r.flat_id === matchedFlatId);
        if (flatRes) matchedResidentId = flatRes.id;
      }
      if (!matchedResidentId && vehicleResidentId) matchedResidentId = Number(vehicleResidentId);

      if (!reg || !matchedFlatId || !matchedResidentId) {
        failed += 1;
        continue;
      }

      try {
        await apiRequest("/vehicles", {
          method: "POST",
          token,
          body: {
            resident_id: matchedResidentId,
            flat_id: matchedFlatId,
            registration_number: reg,
            vehicle_type: vType === "TWO_WHEELER" ? "TWO_WHEELER" : "FOUR_WHEELER",
          },
        });
        created += 1;
      } catch {
        failed += 1;
      }
    }

    setUploadingCsv(false);
    setCsvRows([]);
    setCsvFileName("");
    setMessage(`CSV import complete: ${created} added, ${failed} skipped/failed.`);
    await loadAll();
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h2 className="text-lg font-bold text-blue-950">
          Arihant Aaradhya Phase 1 — Society & Vehicle Registry
        </h2>
        <button
          type="button"
          onClick={loadAll}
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

      {/* Creation Cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <form onSubmit={handleCreateFlat} className="bg-white border border-slate-200 rounded-xl p-4 space-y-3 shadow-sm">
          <h3 className="font-bold text-blue-950 text-sm flex items-center gap-1.5">
            <Building2 className="w-4 h-4 text-blue-800" />
            Add Flat
          </h3>
          <div className="grid grid-cols-3 gap-2">
            <input
              type="text"
              value={wing}
              onChange={(e) => setWing(e.target.value)}
              placeholder="Wing"
              required
              className="rounded-lg border border-slate-300 px-2.5 py-1.5 text-sm uppercase"
            />
            <input
              type="text"
              value={flatNumber}
              onChange={(e) => setFlatNumber(e.target.value)}
              placeholder="Flat No"
              required
              className="rounded-lg border border-slate-300 px-2.5 py-1.5 text-sm"
            />
            <input
              type="number"
              value={floorNumber}
              onChange={(e) => setFloorNumber(e.target.value)}
              placeholder="Floor"
              className="rounded-lg border border-slate-300 px-2.5 py-1.5 text-sm"
            />
          </div>
          <button
            type="submit"
            className="w-full py-2 rounded-lg bg-blue-900 text-white text-xs font-semibold hover:bg-blue-800"
          >
            Save Flat
          </button>
        </form>

        <form onSubmit={handleCreateResident} className="bg-white border border-slate-200 rounded-xl p-4 space-y-3 shadow-sm">
          <h3 className="font-bold text-blue-950 text-sm flex items-center gap-1.5">
            <Users className="w-4 h-4 text-blue-800" />
            Add Resident
          </h3>
          <select
            value={residentFlatId}
            onChange={(e) => setResidentFlatId(e.target.value)}
            required
            className="w-full rounded-lg border border-slate-300 px-2.5 py-1.5 text-sm bg-white"
          >
            {flats.map((f) => (
              <option key={f.id} value={f.id}>
                {f.wing}-{f.flat_number} (Flat #{f.id})
              </option>
            ))}
          </select>
          <div className="grid grid-cols-2 gap-2">
            <input
              type="text"
              value={residentName}
              onChange={(e) => setResidentName(e.target.value)}
              placeholder="Resident full name"
              required
              className="rounded-lg border border-slate-300 px-2.5 py-1.5 text-sm"
            />
            <input
              type="text"
              value={residentPhone}
              onChange={(e) => setResidentPhone(e.target.value)}
              placeholder="Phone number"
              className="rounded-lg border border-slate-300 px-2.5 py-1.5 text-sm"
            />
          </div>
          <button
            type="submit"
            className="w-full py-2 rounded-lg bg-blue-900 text-white text-xs font-semibold hover:bg-blue-800"
          >
            Save Resident
          </button>
        </form>

        <form onSubmit={handleCreateVehicle} className="bg-white border border-slate-200 rounded-xl p-4 space-y-3 shadow-sm">
          <h3 className="font-bold text-blue-950 text-sm flex items-center gap-1.5">
            <Car className="w-4 h-4 text-blue-800" />
            Register Vehicle
          </h3>
          <div className="grid grid-cols-2 gap-2">
            <select
              value={vehicleResidentId}
              onChange={(e) => setVehicleResidentId(e.target.value)}
              required
              className="rounded-lg border border-slate-300 px-2 py-1.5 text-sm bg-white"
            >
              {residents.map((r) => (
                <option key={r.id} value={r.id}>
                  {r.full_name} (#{r.id})
                </option>
              ))}
            </select>
            <select
              value={vehicleFlatId}
              onChange={(e) => setVehicleFlatId(e.target.value)}
              required
              className="rounded-lg border border-slate-300 px-2 py-1.5 text-sm bg-white"
            >
              {flats.map((f) => (
                <option key={f.id} value={f.id}>
                  {f.wing}-{f.flat_number}
                </option>
              ))}
            </select>
          </div>
          <div className="grid grid-cols-2 gap-2">
            <input
              type="text"
              value={plateNumber}
              onChange={(e) => setPlateNumber(e.target.value)}
              placeholder="MH04XY9999"
              required
              className="rounded-lg border border-slate-300 px-2.5 py-1.5 text-sm uppercase"
            />
            <select
              value={vehicleType}
              onChange={(e) => setVehicleType(e.target.value)}
              className="rounded-lg border border-slate-300 px-2 py-1.5 text-sm bg-white"
            >
              <option value="FOUR_WHEELER">FOUR_WHEELER</option>
              <option value="TWO_WHEELER">TWO_WHEELER</option>
            </select>
          </div>
          <button
            type="submit"
            className="w-full py-2 rounded-lg bg-blue-900 text-white text-xs font-semibold hover:bg-blue-800"
          >
            Add Vehicle
          </button>
        </form>
      </div>

      {/* CSV Batch Upload */}
      <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-sm space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h3 className="font-bold text-blue-950 text-sm flex items-center gap-1.5">
              <Upload className="w-4 h-4 text-blue-800" />
              CSV Batch Vehicle Upload
            </h3>
            <p className="text-xs text-slate-500">
              Columns: <span className="font-mono">registration_number,vehicle_type,wing,flat_number,resident_name</span>
            </p>
          </div>
          <div className="flex items-center gap-2">
            <input
              type="file"
              accept=".csv,text/csv"
              onChange={handleCsvFileChange}
              className="text-xs text-slate-700 file:mr-2 file:py-1.5 file:px-3 file:rounded-lg file:border-0 file:text-xs file:font-semibold file:bg-slate-100 file:text-slate-800 hover:file:bg-slate-200"
            />
            <button
              type="button"
              onClick={handleUploadCsv}
              disabled={uploadingCsv || csvRows.length === 0}
              className="px-3.5 py-1.5 rounded-lg bg-blue-950 text-white text-xs font-semibold hover:bg-blue-900 disabled:opacity-40"
            >
              {uploadingCsv ? "Importing..." : `Import (${csvRows.length})`}
            </button>
          </div>
        </div>
        {csvFileName && (
          <div className="text-xs text-slate-600 font-mono">
            Selected: {csvFileName} ({csvRows.length} data rows ready)
          </div>
        )}
      </div>

      {/* Issued QR Card */}
      {issuedQr && (
        <div className="bg-white border border-blue-200 rounded-xl p-5 shadow-sm flex flex-col sm:flex-row items-center justify-between gap-6">
          <div className="flex flex-col sm:flex-row items-center gap-6">
            <QRCodeSVG value={issuedQr.qr_token} size={132} />
            <div className="space-y-1.5 text-sm">
              <div className="font-bold text-blue-950 text-base">
                Issued QR Token — {issuedQr.registration_number}
              </div>
              <div className="text-slate-600">
                Token ID: <span className="font-mono">#{issuedQr.token_id}</span> | Prefix:{" "}
                <span className="font-mono">{issuedQr.token_prefix}</span> | Status:{" "}
                <span className="font-semibold text-emerald-700">{issuedQr.status}</span>
              </div>
              <div className="text-xs font-mono bg-slate-100 p-2 rounded break-all border border-slate-200">
                {issuedQr.qr_token}
              </div>
            </div>
          </div>
          <button
            type="button"
            onClick={() => setIssuedQr(null)}
            className="self-start text-slate-400 hover:text-slate-700"
            aria-label="Close QR card"
          >
            <X className="w-5 h-5" />
          </button>
        </div>
      )}

      {/* Registered Vehicles Table */}
      <div className="bg-white border border-slate-200 rounded-xl overflow-hidden shadow-sm">
        <div className="px-4 py-3 border-b border-slate-200 bg-slate-50 flex flex-wrap items-center justify-between gap-3">
          <div className="font-bold text-sm text-blue-950">
            Registered Vehicles ({filteredVehicles.length} of {vehicles.length})
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <div className="relative">
              <Search className="w-3.5 h-3.5 text-slate-400 absolute left-2.5 top-1/2 -translate-y-1/2" />
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Search plate, wing, resident..."
                className="pl-8 pr-3 py-1 rounded-lg border border-slate-300 text-xs bg-white focus:outline-none focus:ring-2 focus:ring-blue-800"
              />
            </div>
            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="px-2.5 py-1 rounded-lg border border-slate-300 text-xs bg-white"
            >
              <option value="ALL">All Statuses</option>
              <option value="ACTIVE">ACTIVE</option>
              <option value="REVOKED">REVOKED</option>
              <option value="INACTIVE">INACTIVE</option>
            </select>
          </div>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead className="bg-slate-50 text-slate-600 text-xs uppercase border-b border-slate-200">
              <tr>
                <th className="px-4 py-2.5">Plate</th>
                <th className="px-4 py-2.5">Flat & Resident</th>
                <th className="px-4 py-2.5">Type</th>
                <th className="px-4 py-2.5">Approval</th>
                <th className="px-4 py-2.5">Operational</th>
                <th className="px-4 py-2.5 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {filteredVehicles.map((v) => {
                const flat = flatMap.get(v.flat_id);
                const resident = residentMap.get(v.resident_id);
                const isConfirmingDelete = confirmDeleteId === v.id;

                return (
                  <tr key={v.id} className="hover:bg-slate-50/70">
                    <td className="px-4 py-2.5 font-mono font-semibold text-slate-900">
                      {v.registration_number}
                    </td>
                    <td className="px-4 py-2.5 text-xs text-slate-700">
                      <div className="font-semibold">
                        {flat ? `${flat.wing}-${flat.flat_number}` : v.flat_id ? `Flat #${v.flat_id}` : "—"}
                      </div>
                      <div className="text-slate-500">
                        {resident?.full_name || (v.resident_id ? `Resident #${v.resident_id}` : "—")}
                      </div>
                    </td>
                    <td className="px-4 py-2.5 text-slate-700 text-xs font-medium">
                      {v.vehicle_type}
                    </td>
                    <td className="px-4 py-2.5">
                      <span className="px-2 py-0.5 rounded-full text-xs font-semibold bg-blue-50 text-blue-900">
                        {v.approval_status}
                      </span>
                    </td>
                    <td className="px-4 py-2.5">
                      <span
                        className={`px-2 py-0.5 rounded-full text-xs font-semibold ${
                          v.operational_status === "ACTIVE"
                            ? "bg-emerald-50 text-emerald-800"
                            : "bg-amber-50 text-amber-800"
                        }`}
                      >
                        {v.operational_status}
                      </span>
                    </td>
                    <td className="px-4 py-2.5 text-right">
                      <div className="inline-flex flex-wrap items-center justify-end gap-1.5">
                        <button
                          type="button"
                          onClick={() => openEditModal(v)}
                          className="inline-flex items-center gap-1 px-2.5 py-1 rounded bg-slate-800 text-white text-xs font-medium hover:bg-slate-700"
                        >
                          <Pencil className="w-3.5 h-3.5" />
                          Edit
                        </button>
                        <button
                          type="button"
                          onClick={() => handleApprove(v.id)}
                          className="inline-flex items-center gap-1 px-2.5 py-1 rounded bg-emerald-700 text-white text-xs font-medium hover:bg-emerald-800"
                        >
                          <ShieldCheck className="w-3.5 h-3.5" />
                          Approve
                        </button>
                        <button
                          type="button"
                          onClick={() => handleIssueQr(v.id)}
                          className="inline-flex items-center gap-1 px-2.5 py-1 rounded bg-blue-900 text-white text-xs font-medium hover:bg-blue-800"
                        >
                          <QrCode className="w-3.5 h-3.5" />
                          Issue QR
                        </button>
                        <button
                          type="button"
                          onClick={() => handleRevoke(v.id)}
                          className="inline-flex items-center gap-1 px-2.5 py-1 rounded bg-amber-600 text-white text-xs font-medium hover:bg-amber-700"
                        >
                          <XCircle className="w-3.5 h-3.5" />
                          Revoke
                        </button>

                        {!isConfirmingDelete ? (
                          <button
                            type="button"
                            onClick={() => setConfirmDeleteId(v.id)}
                            className="inline-flex items-center gap-1 px-2.5 py-1 rounded bg-red-600 text-white text-xs font-medium hover:bg-red-700"
                          >
                            <Trash2 className="w-3.5 h-3.5" />
                            Delete
                          </button>
                        ) : (
                          <span className="inline-flex items-center gap-1">
                            <button
                              type="button"
                              disabled={deletingId === v.id}
                              onClick={() => handleDeleteVehicle(v.id)}
                              className="px-2.5 py-1 rounded bg-red-700 text-white text-xs font-semibold hover:bg-red-800 disabled:opacity-50"
                            >
                              {deletingId === v.id ? "Deleting..." : "Confirm"}
                            </button>
                            <button
                              type="button"
                              onClick={() => setConfirmDeleteId(null)}
                              className="px-2 py-1 rounded bg-slate-200 text-slate-800 text-xs font-medium hover:bg-slate-300"
                            >
                              Cancel
                            </button>
                          </span>
                        )}
                      </div>
                    </td>
                  </tr>
                );
              })}
              {filteredVehicles.length === 0 && (
                <tr>
                  <td colSpan={6} className="px-4 py-6 text-center text-slate-500">
                    No matching vehicles found.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Flats & Residents Directory */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white border border-slate-200 rounded-xl overflow-hidden shadow-sm">
          <div className="px-4 py-3 border-b border-slate-200 bg-slate-50 font-bold text-sm text-blue-950">
            Flats Directory ({flats.length})
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead className="bg-slate-50 text-slate-600 text-xs uppercase border-b border-slate-200">
                <tr>
                  <th className="px-4 py-2">Unit</th>
                  <th className="px-4 py-2">Floor</th>
                  <th className="px-4 py-2">Occupied</th>
                  <th className="px-4 py-2 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {flats.map((f) => (
                  <tr key={f.id}>
                    <td className="px-4 py-2 font-semibold">{f.wing}-{f.flat_number}</td>
                    <td className="px-4 py-2 text-xs text-slate-600">{f.floor_number ?? "—"}</td>
                    <td className="px-4 py-2 text-xs">{f.is_occupied ? "Yes" : "No"}</td>
                    <td className="px-4 py-2 text-right">
                      <div className="inline-flex items-center gap-1.5">
                        <button
                          type="button"
                          onClick={() => openEditFlat(f)}
                          className="inline-flex items-center gap-1 px-2 py-1 rounded bg-slate-800 text-white text-xs"
                        >
                          <Pencil className="w-3 h-3" />
                          Edit
                        </button>
                        {confirmDeleteFlatId !== f.id ? (
                          <button
                            type="button"
                            onClick={() => setConfirmDeleteFlatId(f.id)}
                            className="inline-flex items-center gap-1 px-2 py-1 rounded bg-red-600 text-white text-xs"
                          >
                            <Trash2 className="w-3 h-3" />
                            Delete
                          </button>
                        ) : (
                          <>
                            <button
                              type="button"
                              onClick={() => handleDeleteFlat(f.id)}
                              className="px-2 py-1 rounded bg-red-700 text-white text-xs font-semibold"
                            >
                              Confirm
                            </button>
                            <button
                              type="button"
                              onClick={() => setConfirmDeleteFlatId(null)}
                              className="px-2 py-1 rounded bg-slate-200 text-slate-800 text-xs"
                            >
                              Cancel
                            </button>
                          </>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
                {flats.length === 0 && (
                  <tr>
                    <td colSpan={4} className="px-4 py-4 text-center text-slate-500">
                      No flats added yet.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>

        <div className="bg-white border border-slate-200 rounded-xl overflow-hidden shadow-sm">
          <div className="px-4 py-3 border-b border-slate-200 bg-slate-50 font-bold text-sm text-blue-950">
            Residents Directory ({residents.length})
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead className="bg-slate-50 text-slate-600 text-xs uppercase border-b border-slate-200">
                <tr>
                  <th className="px-4 py-2">Name</th>
                  <th className="px-4 py-2">Flat</th>
                  <th className="px-4 py-2">Phone</th>
                  <th className="px-4 py-2 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {residents.map((r) => {
                  const rFlat = flatMap.get(r.flat_id);
                  return (
                    <tr key={r.id}>
                      <td className="px-4 py-2 font-medium">{r.full_name}</td>
                      <td className="px-4 py-2 text-xs">{rFlat ? `${rFlat.wing}-${rFlat.flat_number}` : "—"}</td>
                      <td className="px-4 py-2 text-xs font-mono">{r.phone_number || "—"}</td>
                      <td className="px-4 py-2 text-right">
                        <div className="inline-flex items-center gap-1.5">
                          <button
                            type="button"
                            onClick={() => openEditResident(r)}
                            className="inline-flex items-center gap-1 px-2 py-1 rounded bg-slate-800 text-white text-xs"
                          >
                            <Pencil className="w-3 h-3" />
                            Edit
                          </button>
                          {confirmDeleteResidentId !== r.id ? (
                            <button
                              type="button"
                              onClick={() => setConfirmDeleteResidentId(r.id)}
                              className="inline-flex items-center gap-1 px-2 py-1 rounded bg-red-600 text-white text-xs"
                            >
                              <Trash2 className="w-3 h-3" />
                              Delete
                            </button>
                          ) : (
                            <>
                              <button
                                type="button"
                                onClick={() => handleDeleteResident(r.id)}
                                className="px-2 py-1 rounded bg-red-700 text-white text-xs font-semibold"
                              >
                                Confirm
                              </button>
                              <button
                                type="button"
                                onClick={() => setConfirmDeleteResidentId(null)}
                                className="px-2 py-1 rounded bg-slate-200 text-slate-800 text-xs"
                              >
                                Cancel
                              </button>
                            </>
                          )}
                        </div>
                      </td>
                    </tr>
                  );
                })}
                {residents.length === 0 && (
                  <tr>
                    <td colSpan={4} className="px-4 py-4 text-center text-slate-500">
                      No residents added yet.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      {/* Edit Vehicle Modal */}
      {editingVehicle && (
        <div className="fixed inset-0 z-50 bg-slate-950/50 flex items-center justify-center p-4">
          <div className="w-full max-w-lg bg-white border border-slate-200 rounded-2xl shadow-lg overflow-hidden">
            <div className="px-5 py-4 bg-blue-950 text-white flex items-center justify-between">
              <h3 className="font-bold text-sm">
                Edit Vehicle — {editingVehicle.registration_number} (#{editingVehicle.id})
              </h3>
              <button type="button" onClick={() => setEditingVehicle(null)} className="text-blue-200 hover:text-white">
                <X className="w-5 h-5" />
              </button>
            </div>
            <form onSubmit={handleSaveEdit} className="p-5 space-y-4 text-sm">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Registration Number</label>
                  <input
                    type="text"
                    value={editPlate}
                    onChange={(e) => setEditPlate(e.target.value)}
                    required
                    className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm uppercase"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Vehicle Type</label>
                  <select
                    value={editType}
                    onChange={(e) => setEditType(e.target.value)}
                    className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm bg-white"
                  >
                    <option value="FOUR_WHEELER">FOUR_WHEELER</option>
                    <option value="TWO_WHEELER">TWO_WHEELER</option>
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Flat</label>
                  <select
                    value={editFlatId}
                    onChange={(e) => setEditFlatId(e.target.value)}
                    className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm bg-white"
                  >
                    <option value="">Unassigned</option>
                    {flats.map((f) => (
                      <option key={f.id} value={f.id}>
                        {f.wing}-{f.flat_number}
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Resident</label>
                  <select
                    value={editResidentId}
                    onChange={(e) => setEditResidentId(e.target.value)}
                    className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm bg-white"
                  >
                    <option value="">Unassigned</option>
                    {residents.map((r) => (
                      <option key={r.id} value={r.id}>
                        {r.full_name} (#{r.id})
                      </option>
                    ))}
                  </select>
                </div>
                <div className="sm:col-span-2">
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Operational Status</label>
                  <select
                    value={editOperationalStatus}
                    onChange={(e) => setEditOperationalStatus(e.target.value)}
                    className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm bg-white"
                  >
                    <option value="ACTIVE">ACTIVE</option>
                    <option value="INACTIVE">INACTIVE</option>
                    <option value="REVOKED">REVOKED</option>
                  </select>
                </div>
              </div>
              <div className="flex justify-end gap-2 pt-2 border-t border-slate-100">
                <button
                  type="button"
                  onClick={() => setEditingVehicle(null)}
                  className="px-4 py-2 rounded-lg border border-slate-300 text-slate-700 text-xs font-semibold"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={savingEdit}
                  className="px-4 py-2 rounded-lg bg-blue-950 text-white text-xs font-semibold disabled:opacity-50"
                >
                  {savingEdit ? "Saving..." : "Save Changes"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Edit Flat Modal */}
      {editingFlat && (
        <div className="fixed inset-0 z-50 bg-slate-950/50 flex items-center justify-center p-4">
          <div className="w-full max-w-md bg-white border border-slate-200 rounded-2xl shadow-lg overflow-hidden">
            <div className="px-5 py-4 bg-blue-950 text-white flex items-center justify-between">
              <h3 className="font-bold text-sm">Edit Flat #{editingFlat.id}</h3>
              <button type="button" onClick={() => setEditingFlat(null)} className="text-blue-200 hover:text-white">
                <X className="w-5 h-5" />
              </button>
            </div>
            <form onSubmit={handleSaveFlat} className="p-5 space-y-4 text-sm">
              <div className="grid grid-cols-3 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Wing</label>
                  <input
                    type="text"
                    value={editWing}
                    onChange={(e) => setEditWing(e.target.value)}
                    required
                    className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm uppercase"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Flat No</label>
                  <input
                    type="text"
                    value={editFlatNo}
                    onChange={(e) => setEditFlatNo(e.target.value)}
                    required
                    className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Floor</label>
                  <input
                    type="number"
                    value={editFloorNo}
                    onChange={(e) => setEditFloorNo(e.target.value)}
                    className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                  />
                </div>
              </div>
              <label className="inline-flex items-center gap-2 text-xs font-medium text-slate-700">
                <input
                  type="checkbox"
                  checked={editOccupied}
                  onChange={(e) => setEditOccupied(e.target.checked)}
                />
                Flat is occupied
              </label>
              <div className="flex justify-end gap-2 pt-2 border-t border-slate-100">
                <button
                  type="button"
                  onClick={() => setEditingFlat(null)}
                  className="px-4 py-2 rounded-lg border border-slate-300 text-slate-700 text-xs font-semibold"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={savingFlat}
                  className="px-4 py-2 rounded-lg bg-blue-950 text-white text-xs font-semibold disabled:opacity-50"
                >
                  {savingFlat ? "Saving..." : "Save Flat"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Edit Resident Modal */}
      {editingResident && (
        <div className="fixed inset-0 z-50 bg-slate-950/50 flex items-center justify-center p-4">
          <div className="w-full max-w-md bg-white border border-slate-200 rounded-2xl shadow-lg overflow-hidden">
            <div className="px-5 py-4 bg-blue-950 text-white flex items-center justify-between">
              <h3 className="font-bold text-sm">Edit Resident #{editingResident.id}</h3>
              <button type="button" onClick={() => setEditingResident(null)} className="text-blue-200 hover:text-white">
                <X className="w-5 h-5" />
              </button>
            </div>
            <form onSubmit={handleSaveResident} className="p-5 space-y-4 text-sm">
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Full Name</label>
                <input
                  type="text"
                  value={editResName}
                  onChange={(e) => setEditResName(e.target.value)}
                  required
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Flat</label>
                  <select
                    value={editResFlatId}
                    onChange={(e) => setEditResFlatId(e.target.value)}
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
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Phone Number</label>
                  <input
                    type="text"
                    value={editResPhone}
                    onChange={(e) => setEditResPhone(e.target.value)}
                    className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                  />
                </div>
              </div>
              <label className="inline-flex items-center gap-2 text-xs font-medium text-slate-700">
                <input
                  type="checkbox"
                  checked={editResActive}
                  onChange={(e) => setEditResActive(e.target.checked)}
                />
                Resident is active
              </label>
              <div className="flex justify-end gap-2 pt-2 border-t border-slate-100">
                <button
                  type="button"
                  onClick={() => setEditingResident(null)}
                  className="px-4 py-2 rounded-lg border border-slate-300 text-slate-700 text-xs font-semibold"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={savingResident}
                  className="px-4 py-2 rounded-lg bg-blue-950 text-white text-xs font-semibold disabled:opacity-50"
                >
                  {savingResident ? "Saving..." : "Save Resident"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
