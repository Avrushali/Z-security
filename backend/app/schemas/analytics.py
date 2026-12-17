from __future__ import annotations

from datetime import date, datetime
from typing import Any

from pydantic import BaseModel


class WingVehicleSummaryItem(BaseModel):
    wing: str
    vehicle_type: str
    approval_status: str
    operational_status: str
    vehicle_count: int


class RevokedInactiveVehicleItem(BaseModel):
    wing: str
    vehicle_type: str
    operational_status: str
    vehicle_count: int
    total_revoked_qr_tokens: int


class FailedVerificationItem(BaseModel):
    scan_date: date
    wing: str
    vehicle_type: str
    outcome: str
    failed_scan_count: int


class GuardActivityItem(BaseModel):
    scanner_user_id: int
    scanner_name: str
    total_scans: int
    valid_scans: int
    failed_or_flagged_scans: int
    last_scan_at: datetime | None


class DataQualityBatchItem(BaseModel):
    batch_id: str
    source_filename: str | None
    batch_status: str
    input_row_count: int
    valid_row_count: int
    quarantined_row_count: int
    duplicate_row_count: int
    valid_row_pct: float
    started_at: datetime | None
    completed_at: datetime | None
    refreshed_at: datetime | None


class AnalyticsOverviewResponse(BaseModel):
    total_vehicles: int
    active_vehicles: int
    revoked_or_inactive_vehicles: int
    total_scans: int
    valid_scans: int
    failed_scans: int
    latest_batches: list[DataQualityBatchItem]
    raw_meta: dict[str, Any] | None = None
