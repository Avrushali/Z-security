from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import re
import secrets

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.security import get_db, require_roles
from app.models import AuditLog, Flat, QRToken, Resident, ScanEvent, User, Vehicle
from app.schemas.qr_scan import (
    QRTokenIssueRequest,
    QRTokenIssueResponse,
    QRTokenStatusResponse,
    ScanVerifyRequest,
    ScanVerifyResponse,
)

try:
    from visitor_passes_module import VisitorPass
except Exception:  # Fallback if VisitorPass is defined in app.models
    from app.models import VisitorPass  # type: ignore

router = APIRouter(tags=["QR Tokens & Gate Verification"])
admin_only = Depends(require_roles("ADMIN"))
scanner_allowed = Depends(require_roles("ADMIN", "SECURITY"))


def _hash_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.strip().encode("utf-8")).hexdigest()


def _normalize_plate(raw_plate: str | None) -> str | None:
    if not raw_plate:
        return None
    cleaned = re.sub(r"[^A-Za-z0-9]", "", raw_plate).upper()
    return cleaned or None


def _utc_naive_now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


@router.post("/qr/issue", response_model=QRTokenIssueResponse, status_code=status.HTTP_201_CREATED)
def issue_qr_token(
    payload: QRTokenIssueRequest,
    db: Session = Depends(get_db),
    current: tuple[User, list[str]] = admin_only,
):
    actor, _ = current
    vehicle = db.query(Vehicle).filter(Vehicle.id == payload.vehicle_id).first()
    if not vehicle:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Vehicle not found")

    if vehicle.approval_status != "APPROVED" or vehicle.operational_status != "ACTIVE":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="QR token can only be issued for APPROVED and ACTIVE vehicles",
        )

    now = _utc_naive_now()

    prior_active = (
        db.query(QRToken)
        .filter(QRToken.vehicle_id == vehicle.id, QRToken.status == "ACTIVE")
        .all()
    )
    for prior in prior_active:
        prior.status = "REVOKED"
        prior.revoked_at = now
        prior.revoked_reason = "Superseded by newly issued QR token"

    raw_token = secrets.token_urlsafe(32)
    token_hash = _hash_token(raw_token)
    token_prefix = raw_token[:10]

    qr_record = QRToken(
        vehicle_id=vehicle.id,
        token_hash=token_hash,
        token_prefix=token_prefix,
        status="ACTIVE",
        issued_at=now,
    )
    db.add(qr_record)
    db.flush()

    db.add(
        AuditLog(
            actor_user_id=actor.id,
            action="QR_TOKEN_ISSUED",
            entity_type="QR_TOKEN",
            entity_id=str(qr_record.id),
            details_json={
                "vehicle_id": vehicle.id,
                "registration_number": vehicle.registration_number,
                "token_prefix": token_prefix,
            },
        )
    )
    db.commit()
    db.refresh(qr_record)

    return QRTokenIssueResponse(
        token_id=qr_record.id,
        vehicle_id=vehicle.id,
        registration_number=vehicle.registration_number,
        token_prefix=qr_record.token_prefix,
        qr_token=raw_token,
        status=qr_record.status,
        issued_at=qr_record.issued_at,
    )


@router.get("/qr/vehicle/{vehicle_id}", response_model=list[QRTokenStatusResponse])
def list_vehicle_qr_tokens(
    vehicle_id: int,
    db: Session = Depends(get_db),
    _: tuple[User, list[str]] = admin_only,
):
    vehicle = db.query(Vehicle).filter(Vehicle.id == vehicle_id).first()
    if not vehicle:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Vehicle not found")

    return (
        db.query(QRToken)
        .filter(QRToken.vehicle_id == vehicle_id)
        .order_by(QRToken.id.desc())
        .all()
    )


@router.post("/qr/{token_id}/revoke", response_model=QRTokenStatusResponse)
def revoke_qr_token(
    token_id: int,
    reason: str = Query(default="Revoked by administrator", max_length=255),
    db: Session = Depends(get_db),
    current: tuple[User, list[str]] = admin_only,
):
    actor, _ = current
    token = db.query(QRToken).filter(QRToken.id == token_id).first()
    if not token:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="QR token not found")

    now = _utc_naive_now()
    token.status = "REVOKED"
    token.revoked_at = now
    token.revoked_reason = reason

    db.add(
        AuditLog(
            actor_user_id=actor.id,
            action="QR_TOKEN_REVOKED",
            entity_type="QR_TOKEN",
            entity_id=str(token.id),
            details_json={"vehicle_id": token.vehicle_id, "reason": reason},
        )
    )
    db.commit()
    db.refresh(token)
    return token


@router.post("/scans/verify", response_model=ScanVerifyResponse)
def verify_qr_scan(
    payload: ScanVerifyRequest,
    db: Session = Depends(get_db),
    current: tuple[User, list[str]] = scanner_allowed,
):
    scanner_user, _ = current
    now = _utc_naive_now()
    raw_token = payload.qr_token.strip()
    attempted_plate_norm = _normalize_plate(payload.attempted_plate)

    if raw_token.startswith("VPASS_"):
        vpass = db.query(VisitorPass).filter(VisitorPass.qr_token == raw_token).first()
        if not vpass:
            scan_event = ScanEvent(
                qr_token_id=None,
                vehicle_id=None,
                scanned_by_user_id=scanner_user.id,
                scan_method=payload.scan_method,
                outcome="INVALID_VISITOR_PASS",
                attempted_plate=attempted_plate_norm,
                scanned_at=now,
            )
            db.add(scan_event)
            db.commit()
            db.refresh(scan_event)
            return ScanVerifyResponse(
                scan_id=scan_event.id,
                outcome="INVALID_VISITOR_PASS",
                access_granted=False,
                registration_number=attempted_plate_norm,
                vehicle_type=None,
                wing=None,
                flat_number=None,
                resident_name=None,
                plate_matches=False if attempted_plate_norm else None,
                scanned_at=scan_event.scanned_at,
            )

        flat = db.query(Flat).filter(Flat.id == vpass.flat_id).first()
        reg_norm = _normalize_plate(vpass.registration_number)
        plate_matches: bool | None = (
            attempted_plate_norm == reg_norm if attempted_plate_norm else None
        )

        valid_until = vpass.valid_until
        if getattr(valid_until, "tzinfo", None) is not None:
            valid_until = valid_until.astimezone(timezone.utc).replace(tzinfo=None)

        if vpass.status != "ACTIVE":
            outcome = "VISITOR_PASS_REVOKED"
            access_granted = False
        elif now > valid_until:
            outcome = "VISITOR_PASS_EXPIRED"
            access_granted = False
            if vpass.status == "ACTIVE":
                vpass.status = "EXPIRED"
        elif attempted_plate_norm and not plate_matches:
            outcome = "PLATE_MISMATCH"
            access_granted = False
        else:
            outcome = "VISITOR_GRANTED"
            access_granted = True

        scan_event = ScanEvent(
            qr_token_id=None,
            vehicle_id=None,
            scanned_by_user_id=scanner_user.id,
            scan_method=payload.scan_method,
            outcome=outcome,
            attempted_plate=attempted_plate_norm,
            scanned_at=now,
        )
        db.add(scan_event)
        db.commit()
        db.refresh(scan_event)

        return ScanVerifyResponse(
            scan_id=scan_event.id,
            outcome=outcome,
            access_granted=access_granted,
            registration_number=vpass.registration_number,
            vehicle_type=vpass.vehicle_type,
            wing=flat.wing if flat else None,
            flat_number=flat.flat_number if flat else None,
            resident_name=f"Visitor: {vpass.visitor_name}",
            plate_matches=plate_matches,
            scanned_at=scan_event.scanned_at,
        )

    token_hash = _hash_token(raw_token)
    qr_token = db.query(QRToken).filter(QRToken.token_hash == token_hash).first()

    if not qr_token:
        scan_event = ScanEvent(
            qr_token_id=None,
            vehicle_id=None,
            scanned_by_user_id=scanner_user.id,
            scan_method=payload.scan_method,
            outcome="UNKNOWN_QR",
            attempted_plate=attempted_plate_norm,
            scanned_at=now,
        )
        db.add(scan_event)
        db.commit()
        db.refresh(scan_event)

        return ScanVerifyResponse(
            scan_id=scan_event.id,
            outcome="UNKNOWN_QR",
            access_granted=False,
            registration_number=None,
            vehicle_type=None,
            wing=None,
            flat_number=None,
            resident_name=None,
            plate_matches=None,
            scanned_at=scan_event.scanned_at,
        )

    vehicle = db.query(Vehicle).filter(Vehicle.id == qr_token.vehicle_id).first()
    flat = db.query(Flat).filter(Flat.id == vehicle.flat_id).first() if vehicle else None
    resident = db.query(Resident).filter(Resident.id == vehicle.resident_id).first() if vehicle else None

    plate_matches = None
    if attempted_plate_norm and vehicle:
        plate_matches = attempted_plate_norm == _normalize_plate(vehicle.registration_number)

    if qr_token.status != "ACTIVE":
        outcome = "REVOKED_QR"
        access_granted = False
    elif not vehicle or vehicle.approval_status != "APPROVED" or vehicle.operational_status != "ACTIVE":
        outcome = "INACTIVE_VEHICLE"
        access_granted = False
    elif resident and not resident.is_active:
        outcome = "INACTIVE_VEHICLE"
        access_granted = False
    else:
        outcome = "VALID_ACTIVE"
        access_granted = True

    scan_event = ScanEvent(
        qr_token_id=qr_token.id,
        vehicle_id=vehicle.id if vehicle else None,
        scanned_by_user_id=scanner_user.id,
        scan_method=payload.scan_method,
        outcome=outcome,
        attempted_plate=attempted_plate_norm,
        scanned_at=now,
    )
    db.add(scan_event)
    db.commit()
    db.refresh(scan_event)

    return ScanVerifyResponse(
        scan_id=scan_event.id,
        outcome=outcome,
        access_granted=access_granted,
        registration_number=vehicle.registration_number if vehicle else None,
        vehicle_type=vehicle.vehicle_type if vehicle else None,
        wing=flat.wing if flat else None,
        flat_number=flat.flat_number if flat else None,
        resident_name=resident.full_name if resident else None,
        plate_matches=plate_matches,
        scanned_at=scan_event.scanned_at,
    )
