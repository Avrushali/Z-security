from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class FlatCreate(BaseModel):
    wing: str = Field(..., min_length=1, max_length=16)
    flat_number: str = Field(..., min_length=1, max_length=24)
    floor_number: int | None = None
    is_occupied: bool = True


class FlatUpdate(BaseModel):
    floor_number: int | None = None
    is_occupied: bool | None = None


class FlatResponse(BaseModel):
    id: int
    wing: str
    flat_number: str
    floor_number: int | None
    is_occupied: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class ResidentCreate(BaseModel):
    flat_id: int
    full_name: str = Field(..., min_length=1, max_length=150)
    phone_number: str | None = Field(default=None, max_length=24)
    email: str | None = Field(default=None, max_length=150)
    is_active: bool = True


class ResidentUpdate(BaseModel):
    flat_id: int | None = None
    full_name: str | None = Field(default=None, min_length=1, max_length=150)
    phone_number: str | None = Field(default=None, max_length=24)
    email: str | None = Field(default=None, max_length=150)
    is_active: bool | None = None


class ResidentResponse(BaseModel):
    id: int
    flat_id: int
    full_name: str
    phone_number: str | None
    email: str | None
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class VehicleCreate(BaseModel):
    resident_id: int
    flat_id: int
    registration_number: str = Field(..., min_length=4, max_length=24)
    vehicle_type: Literal["TWO_WHEELER", "FOUR_WHEELER"]
    make_model: str | None = Field(default=None, max_length=100)
    color: str | None = Field(default=None, max_length=40)


class VehicleUpdate(BaseModel):
    make_model: str | None = Field(default=None, max_length=100)
    color: str | None = Field(default=None, max_length=40)
    vehicle_type: Literal["TWO_WHEELER", "FOUR_WHEELER"] | None = None


class VehicleRevokeRequest(BaseModel):
    reason: str | None = Field(default="Revoked by administrator", max_length=255)


class VehicleResponse(BaseModel):
    id: int
    resident_id: int
    flat_id: int
    registration_number: str
    vehicle_type: str
    make_model: str | None
    color: str | None
    approval_status: str
    operational_status: str
    approved_by_user_id: int | None
    approved_at: datetime | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
