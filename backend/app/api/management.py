from __future__ import annotations

from datetime import datetime, timezone
import re

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import get_db, require_roles
from app.models import AuditLog, Flat, QRToken, Resident, User, Vehicle
from app.schemas.management import (
    FlatCreate,
    FlatResponse,
    FlatUpdate,
    ResidentCreate,
    ResidentResponse,
    ResidentUpdate,
    VehicleCreate,
    VehicleResponse,
    VehicleRevokeRequest,
    VehicleUpdate,
)

router = APIRouter(tags=["Society & Vehicle Management"])
admin_only = Depends(require_roles("ADMIN"))


def _normalize_plate(raw_plate: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9]", "", raw_plate).upper()
    if len(cleaned) < 4:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Invalid vehicle registration number",
        )
    return cleaned


def _normalize_wing(raw_wing: str) -> str:
    cleaned = raw_wing.strip().upper()
    if not cleaned:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Wing cannot be empty",
        )
    return cleaned


# --- Flats ---


@router.post("/flats", response_model=FlatResponse, status_code=status.HTTP_201_CREATED)
def create_flat(
    payload: FlatCreate,
    db: Session = Depends(get_db),
    current: tuple[User, list[str]] = admin_only,
):
    actor, _ = current
    wing = _normalize_wing(payload.wing)
    flat_number = payload.flat_number.strip().upper()

    existing = (
        db.query(Flat)
        .filter(Flat.wing == wing, Flat.flat_number == flat_number)
        .first()
    )
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Flat {wing}-{flat_number} already exists",
        )

    flat = Flat(
        wing=wing,
        flat_number=flat_number,
        floor_number=payload.floor_number,
        is_occupied=payload.is_occupied,
    )
    db.add(flat)
    db.flush()

    db.add(
        AuditLog(
            actor_user_id=actor.id,
            action="FLAT_CREATED",
            entity_type="FLAT",
            entity_id=str(flat.id),
            details_json={"wing": wing, "flat_number": flat_number},
        )
    )
    db.commit()
    db.refresh(flat)
    return flat


@router.get("/flats", response_model=list[FlatResponse])
def list_flats(
    wing: str | None = Query(default=None),
    db: Session = Depends(get_db),
    _: tuple[User, list[str]] = admin_only,
):
    query = db.query(Flat)
    if wing:
        query = query.filter(Flat.wing == _normalize_wing(wing))
    return query.order_by(Flat.wing.asc(), Flat.flat_number.asc()).all()


@router.patch("/flats/{flat_id}", response_model=FlatResponse)
def update_flat(
    flat_id: int,
    payload: FlatUpdate,
    db: Session = Depends(get_db),
    current: tuple[User, list[str]] = admin_only,
):
    actor, _ = current
    flat = db.query(Flat).filter(Flat.id == flat_id).first()
    if not flat:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Flat not found")

    if payload.floor_number is not None:
        flat.floor_number = payload.floor_number
    if payload.is_occupied is not None:
        flat.is_occupied = payload.is_occupied

    db.add(
        AuditLog(
            actor_user_id=actor.id,
            action="FLAT_UPDATED",
            entity_type="FLAT",
            entity_id=str(flat.id),
            details_json=payload.model_dump(exclude_none=True),
        )
    )
    db.commit()
    db.refresh(flat)
    return flat


# --- Residents ---


@router.post("/residents", response_model=ResidentResponse, status_code=status.HTTP_201_CREATED)
def create_resident(
    payload: ResidentCreate,
    db: Session = Depends(get_db),
    current: tuple[User, list[str]] = admin_only,
):
    actor, _ = current
    flat = db.query(Flat).filter(Flat.id == payload.flat_id).first()
    if not flat:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Flat {payload.flat_id} not found",
        )

    resident = Resident(
        flat_id=payload.flat_id,
        full_name=" ".join(payload.full_name.strip().split()),
        phone_number=payload.phone_number.strip() if payload.phone_number else None,
        email=payload.email.strip().lower() if payload.email else None,
        is_active=payload.is_active,
    )
    db.add(resident)
    db.flush()

    db.add(
        AuditLog(
            actor_user_id=actor.id,
            action="RESIDENT_CREATED",
            entity_type="RESIDENT",
            entity_id=str(resident.id),
            details_json={"flat_id": resident.flat_id, "full_name": resident.full_name},
        )
    )
    db.commit()
    db.refresh(resident)
    return resident


@router.get("/residents", response_model=list[ResidentResponse])
def list_residents(
    flat_id: int | None = Query(default=None),
    is_active: bool | None = Query(default=None),
    db: Session = Depends(get_db),
    _: tuple[User, list[str]] = admin_only,
):
    query = db.query(Resident)
    if flat_id is not None:
        query = query.filter(Resident.flat_id == flat_id)
    if is_active is not None:
        query = query.filter(Resident.is_active.is_(is_active))
    return query.order_by(Resident.id.desc()).all()


@router.patch("/residents/{resident_id}", response_model=ResidentResponse)
def update_resident(
    resident_id: int,
    payload: ResidentUpdate,
    db: Session = Depends(get_db),
    current: tuple[User, list[str]] = admin_only,
):
    actor, _ = current
    resident = db.query(Resident).filter(Resident.id == resident_id).first()
    if not resident:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resident not found")

    if payload.flat_id is not None:
        flat = db.query(Flat).filter(Flat.id == payload.flat_id).first()
        if not flat:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Target flat not found")
        resident.flat_id = payload.flat_id

    if payload.full_name is not None:
        resident.full_name = " ".join(payload.full_name.strip().split())
    if payload.phone_number is not None:
        resident.phone_number = payload.phone_number.strip() or None
    if payload.email is not None:
        resident.email = payload.email.strip().lower() or None
    if payload.is_active is not None:
        resident.is_active = payload.is_active

    db.add(
        AuditLog(
            actor_user_id=actor.id,
            action="RESIDENT_UPDATED",
            entity_type="RESIDENT",
            entity_id=str(resident.id),
            details_json=payload.model_dump(exclude_none=True),
        )
    )
    db.commit()
    db.refresh(resident)
    return resident


# --- Vehicles ---


@router.post("/vehicles", response_model=VehicleResponse, status_code=status.HTTP_201_CREATED)
def create_vehicle(
    payload: VehicleCreate,
    db: Session = Depends(get_db),
    current: tuple[User, list[str]] = admin_only,
):
    actor, _ = current
    resident = db.query(Resident).filter(Resident.id == payload.resident_id).first()
    if not resident:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resident not found")

    flat = db.query(Flat).filter(Flat.id == payload.flat_id).first()
    if not flat:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Flat not found")

    plate = _normalize_plate(payload.registration_number)
    vehicle = Vehicle(
        resident_id=payload.resident_id,
        flat_id=payload.flat_id,
        registration_number=plate,
        vehicle_type=payload.vehicle_type,
        make_model=payload.make_model.strip() if payload.make_model else None,
        color=payload.color.strip() if payload.color else None,
        approval_status="PENDING",
        operational_status="INACTIVE",
    )
    db.add(vehicle)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Vehicle with registration '{plate}' already exists",
        )

    db.add(
        AuditLog(
            actor_user_id=actor.id,
            action="VEHICLE_CREATED",
            entity_type="VEHICLE",
            entity_id=str(vehicle.id),
            details_json={
                "registration_number": plate,
                "vehicle_type": vehicle.vehicle_type,
                "flat_id": vehicle.flat_id,
                "resident_id": vehicle.resident_id,
            },
        )
    )
    db.commit()
    db.refresh(vehicle)
    return vehicle


@router.get("/vehicles", response_model=list[VehicleResponse])
def list_vehicles(
    approval_status: str | None = Query(default=None),
    operational_status: str | None = Query(default=None),
    flat_id: int | None = Query(default=None),
    db: Session = Depends(get_db),
    _: tuple[User, list[str]] = admin_only,
):
    query = db.query(Vehicle)
    if approval_status:
        query = query.filter(Vehicle.approval_status == approval_status.strip().upper())
    if operational_status:
        query = query.filter(Vehicle.operational_status == operational_status.strip().upper())
    if flat_id is not None:
        query = query.filter(Vehicle.flat_id == flat_id)
    return query.order_by(Vehicle.id.desc()).all()


@router.patch("/vehicles/{vehicle_id}", response_model=VehicleResponse)
def update_vehicle(
    vehicle_id: int,
    payload: VehicleUpdate,
    db: Session = Depends(get_db),
    current: tuple[User, list[str]] = admin_only,
):
    actor, _ = current
    vehicle = db.query(Vehicle).filter(Vehicle.id == vehicle_id).first()
    if not vehicle:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Vehicle not found")

    if payload.make_model is not None:
        vehicle.make_model = payload.make_model.strip() or None
    if payload.color is not None:
        vehicle.color = payload.color.strip() or None
    if payload.vehicle_type is not None:
        vehicle.vehicle_type = payload.vehicle_type

    db.add(
        AuditLog(
            actor_user_id=actor.id,
            action="VEHICLE_UPDATED",
            entity_type="VEHICLE",
            entity_id=str(vehicle.id),
            details_json=payload.model_dump(exclude_none=True),
        )
    )
    db.commit()
    db.refresh(vehicle)
    return vehicle


@router.post("/vehicles/{vehicle_id}/approve", response_model=VehicleResponse)
def approve_vehicle(
    vehicle_id: int,
    db: Session = Depends(get_db),
    current: tuple[User, list[str]] = admin_only,
):
    actor, _ = current
    vehicle = db.query(Vehicle).filter(Vehicle.id == vehicle_id).first()
    if not vehicle:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Vehicle not found")

    now = datetime.now(timezone.utc).replace(tzinfo=None)
    vehicle.approval_status = "APPROVED"
    vehicle.operational_status = "ACTIVE"
    vehicle.approved_by_user_id = actor.id
    vehicle.approved_at = now

    db.add(
        AuditLog(
            actor_user_id=actor.id,
            action="VEHICLE_APPROVED",
            entity_type="VEHICLE",
            entity_id=str(vehicle.id),
            details_json={"registration_number": vehicle.registration_number},
        )
    )
    db.commit()
    db.refresh(vehicle)
    return vehicle


@router.post("/vehicles/{vehicle_id}/revoke", response_model=VehicleResponse)
def revoke_vehicle(
    vehicle_id: int,
    payload: VehicleRevokeRequest,
    db: Session = Depends(get_db),
    current: tuple[User, list[str]] = admin_only,
):
    actor, _ = current
    vehicle = db.query(Vehicle).filter(Vehicle.id == vehicle_id).first()
    if not vehicle:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Vehicle not found")

    now = datetime.now(timezone.utc).replace(tzinfo=None)
    vehicle.operational_status = "REVOKED"

    active_tokens = (
        db.query(QRToken)
        .filter(QRToken.vehicle_id == vehicle.id, QRToken.status == "ACTIVE")
        .all()
    )
    revoked_token_count = 0
    for token in active_tokens:
        token.status = "REVOKED"
        token.revoked_at = now
        token.revoked_reason = payload.reason or "Vehicle revoked"
        revoked_token_count += 1

    db.add(
        AuditLog(
            actor_user_id=actor.id,
            action="VEHICLE_REVOKED",
            entity_type="VEHICLE",
            entity_id=str(vehicle.id),
            details_json={
                "registration_number": vehicle.registration_number,
                "reason": payload.reason,
                "revoked_qr_tokens": revoked_token_count,
            },
        )
    )
    db.commit()
    db.refresh(vehicle)
    return vehicle
