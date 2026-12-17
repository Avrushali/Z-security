from datetime import datetime, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.security import get_db, require_roles
from app.models import Flat, Resident, ScanEvent, User, Vehicle

router = APIRouter(prefix="/analytics", tags=["Analytics"])
admin_only = Depends(require_roles("ADMIN"))


@router.get("/entries")
def list_vehicle_entries(
    search: Optional[str] = Query(default=None, description="Plate, resident, or flat"),
    outcome: Optional[str] = Query(default=None, description="ALL or exact outcome"),
    access_granted: Optional[bool] = Query(default=None),
    scan_method: Optional[str] = Query(default=None),
    date_from: Optional[str] = Query(default=None, description="YYYY-MM-DD"),
    date_to: Optional[str] = Query(default=None, description="YYYY-MM-DD"),
    limit: int = Query(default=200, ge=1, le=1000),
    db: Session = Depends(get_db),
    _current: tuple[User, list[str]] = admin_only,
):
    query = (
        db.query(ScanEvent, Vehicle, Flat, Resident, User)
        .outerjoin(Vehicle, ScanEvent.vehicle_id == Vehicle.id)
        .outerjoin(Flat, Vehicle.flat_id == Flat.id)
        .outerjoin(Resident, Vehicle.resident_id == Resident.id)
        .outerjoin(User, ScanEvent.scanned_by_user_id == User.id)
    )

    if outcome and outcome.upper() != "ALL":
        query = query.filter(ScanEvent.outcome == outcome.upper())

    if access_granted is True:
        query = query.filter(ScanEvent.outcome.in_(["VALID_ACTIVE", "VISITOR_GRANTED"]))
    elif access_granted is False:
        query = query.filter(~ScanEvent.outcome.in_(["VALID_ACTIVE", "VISITOR_GRANTED"]))

    if scan_method and scan_method.upper() != "ALL":
        query = query.filter(ScanEvent.scan_method == scan_method.upper())

    if date_from:
        try:
            start_dt = datetime.strptime(date_from, "%Y-%m-%d")
            query = query.filter(ScanEvent.scanned_at >= start_dt)
        except ValueError:
            pass

    if date_to:
        try:
            end_dt = datetime.strptime(date_to, "%Y-%m-%d") + timedelta(days=1)
            query = query.filter(ScanEvent.scanned_at < end_dt)
        except ValueError:
            pass

    if search and search.strip():
        like = f"%{search.strip()}%"
        query = query.filter(
            or_(
                ScanEvent.attempted_plate.ilike(like),
                Vehicle.registration_number.ilike(like),
                Resident.full_name.ilike(like),
                Flat.flat_number.ilike(like),
                Flat.wing.ilike(like),
            )
        )

    rows = query.order_by(ScanEvent.scanned_at.desc()).limit(limit).all()

    items = []
    for scan, vehicle, flat, resident, scanner in rows:
        granted = scan.outcome in ("VALID_ACTIVE", "VISITOR_GRANTED")
        items.append(
            {
                "scan_id": scan.id,
                "scanned_at": scan.scanned_at.isoformat() if scan.scanned_at else None,
                "plate": (vehicle.registration_number if vehicle else None)
                or scan.attempted_plate
                or "—",
                "vehicle_type": vehicle.vehicle_type if vehicle else "VISITOR / UNKNOWN",
                "wing": flat.wing if flat else None,
                "flat_number": flat.flat_number if flat else None,
                "resident_name": resident.full_name if resident else None,
                "scan_method": scan.scan_method,
                "outcome": scan.outcome,
                "access_granted": granted,
                "scanned_by": scanner.full_name if scanner else None,
            }
        )

    total = len(items)
    granted_count = sum(1 for i in items if i["access_granted"])
    denied_count = total - granted_count

    return {
        "summary": {
            "total": total,
            "granted": granted_count,
            "denied": denied_count,
        },
        "entries": items,
    }
