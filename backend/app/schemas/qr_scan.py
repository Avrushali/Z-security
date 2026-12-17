from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class QRTokenIssueRequest(BaseModel):
    vehicle_id: int


class QRTokenIssueResponse(BaseModel):
    token_id: int
    vehicle_id: int
    registration_number: str
    token_prefix: str
    qr_token: str
    status: str
    issued_at: datetime


class QRTokenStatusResponse(BaseModel):
    id: int
    vehicle_id: int
    token_prefix: str
    status: str
    issued_at: datetime
    revoked_at: datetime | None
    revoked_reason: str | None

    model_config = {"from_attributes": True}


class ScanVerifyRequest(BaseModel):
    qr_token: str = Field(..., min_length=8, max_length=256)
    scan_method: Literal["QR_SCAN", "MANUAL_TOKEN"] = "QR_SCAN"
    attempted_plate: str | None = Field(default=None, max_length=24)


class ScanVerifyResponse(BaseModel):
    scan_id: int
    outcome: Literal[
        "VALID_ACTIVE",
        "REVOKED_QR",
        "UNKNOWN_QR",
        "INACTIVE_VEHICLE",
        "VISITOR_GRANTED",
        "VISITOR_PASS_EXPIRED",
        "VISITOR_PASS_REVOKED",
        "INVALID_VISITOR_PASS",
        "PLATE_MISMATCH",
    ]
    access_granted: bool
    registration_number: str | None
    vehicle_type: str | None
    wing: str | None
    flat_number: str | None
    resident_name: str | None
    plate_matches: bool | None
    scanned_at: datetime
