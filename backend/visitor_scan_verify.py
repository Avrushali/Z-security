import re
from datetime import datetime, timezone
from sqlalchemy.orm import Session


def normalize_plate(plate: str | None) -> str | None:
    if not plate:
        return None
    cleaned = re.sub(r"[^A-Za-z0-9]", "", plate).upper()
    return cleaned or None


def verify_visitor_pass_token(
    qr_token: str,
    attempted_plate: str | None,
    db: Session,
    visitor_pass_model,
    flat_model,
    now: datetime | None = None,
) -> dict:
    ts = now or datetime.now(timezone.utc)
    if ts.tzinfo is None:
        ts = ts.replace(tzinfo=timezone.utc)

    vpass = (
        db.query(visitor_pass_model)
        .filter(visitor_pass_model.qr_token == qr_token.strip())
        .first()
    )
    attempted = normalize_plate(attempted_plate)

    if not vpass:
        return {
            "scan_id": None,
            "access_granted": False,
            "outcome": "INVALID_VISITOR_PASS",
            "registration_number": attempted,
            "vehicle_type": None,
            "wing": None,
            "flat_number": None,
            "resident_name": None,
            "plate_matches": False if attempted else None,
            "scanned_at": ts.isoformat(),
        }

    registered_plate = normalize_plate(vpass.registration_number)
    plate_matches = (attempted == registered_plate) if attempted else None
    flat = db.get(flat_model, vpass.flat_id)

    valid_until = vpass.valid_until
    if valid_until.tzinfo is None:
        valid_until = valid_until.replace(tzinfo=timezone.utc)

    if vpass.status != "ACTIVE":
        outcome = "VISITOR_PASS_REVOKED"
        granted = False
    elif ts > valid_until:
        outcome = "VISITOR_PASS_EXPIRED"
        granted = False
        if vpass.status == "ACTIVE":
            vpass.status = "EXPIRED"
            db.commit()
    elif attempted and not plate_matches:
        outcome = "PLATE_MISMATCH"
        granted = False
    else:
        outcome = "VISITOR_GRANTED"
        granted = True

    return {
        "scan_id": None,
        "access_granted": granted,
        "outcome": outcome,
        "registration_number": vpass.registration_number,
        "vehicle_type": vpass.vehicle_type,
        "wing": flat.wing if flat else None,
        "flat_number": flat.flat_number if flat else None,
        "resident_name": f"Visitor: {vpass.visitor_name}",
        "plate_matches": plate_matches,
        "scanned_at": ts.isoformat(),
    }
