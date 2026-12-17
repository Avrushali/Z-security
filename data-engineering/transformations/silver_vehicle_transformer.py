from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import sys
from typing import Any

from sqlalchemy.exc import SQLAlchemyError

BACKEND_DIR = Path(__file__).resolve().parents[2] / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.database import SessionLocal
from app.models import (
    DataQualityError,
    DataQualityMetric,
    IngestionBatch,
    RawVehicleRegistration,
    StagedVehicleRegistration,
)

PLATE_PATTERN = re.compile(r"^[A-Z]{2}[0-9]{1,2}[A-Z]{1,3}[0-9]{3,4}$")

VEHICLE_TYPE_MAP = {
    "TWO_WHEELER": "TWO_WHEELER",
    "TWO WHEELER": "TWO_WHEELER",
    "2W": "TWO_WHEELER",
    "BIKE": "TWO_WHEELER",
    "MOTORCYCLE": "TWO_WHEELER",
    "SCOOTER": "TWO_WHEELER",
    "FOUR_WHEELER": "FOUR_WHEELER",
    "FOUR WHEELER": "FOUR_WHEELER",
    "4W": "FOUR_WHEELER",
    "CAR": "FOUR_WHEELER",
    "SUV": "FOUR_WHEELER",
    "SEDAN": "FOUR_WHEELER",
    "HATCHBACK": "FOUR_WHEELER",
}


def normalize_plate(raw_plate: str | None) -> str | None:
    if not raw_plate:
        return None
    cleaned = re.sub(r"[^A-Za-z0-9]", "", raw_plate).upper()
    return cleaned or None


def normalize_vehicle_type(raw_type: str | None) -> str | None:
    if not raw_type:
        return None
    key = re.sub(r"[\s\-]+", " ", raw_type.strip().upper())
    return VEHICLE_TYPE_MAP.get(key)


def normalize_wing(raw_wing: str | None) -> str | None:
    if not raw_wing:
        return None
    cleaned = raw_wing.strip().upper()
    return cleaned or None


def normalize_text(raw_val: str | None) -> str | None:
    if not raw_val:
        return None
    cleaned = " ".join(raw_val.strip().split())
    return cleaned or None


def transform_bronze_batch(batch_id: str) -> dict[str, Any]:
    db = SessionLocal()
    try:
        batch = db.query(IngestionBatch).filter(IngestionBatch.batch_id == batch_id).first()
        if not batch:
            raise ValueError(f"Ingestion batch not found in bronze: {batch_id}")

        raw_rows = (
            db.query(RawVehicleRegistration)
            .filter(RawVehicleRegistration.batch_id == batch_id)
            .order_by(RawVehicleRegistration.row_number.asc())
            .all()
        )

        # Clear prior silver rows/errors for this batch so re-runs are idempotent
        db.query(DataQualityError).filter(DataQualityError.batch_id == batch_id).delete(
            synchronize_session=False
        )
        db.query(StagedVehicleRegistration).filter(
            StagedVehicleRegistration.batch_id == batch_id
        ).delete(synchronize_session=False)

        existing_plates = {
            row[0]
            for row in db.query(StagedVehicleRegistration.normalized_registration_number)
            .filter(StagedVehicleRegistration.batch_id != batch_id)
            .all()
            if row[0]
        }
        seen_in_batch: set[str] = set()

        valid_count = 0
        quarantined_count = 0
        duplicate_count = 0

        for raw in raw_rows:
            errors: list[tuple[str, str, str | None, str]] = []

            plate = normalize_plate(raw.raw_registration_number)
            v_type = normalize_vehicle_type(raw.raw_vehicle_type)
            resident = normalize_text(raw.raw_resident_name)
            wing = normalize_wing(raw.raw_wing)
            flat_no = normalize_text(raw.raw_flat_number)
            phone = normalize_text(raw.raw_phone_number)

            if not plate:
                errors.append((
                    "MISSING_PLATE",
                    "raw_registration_number",
                    raw.raw_registration_number,
                    "Vehicle registration number is required.",
                ))
            elif not PLATE_PATTERN.match(plate):
                errors.append((
                    "INVALID_PLATE_FORMAT",
                    "raw_registration_number",
                    raw.raw_registration_number,
                    f"Normalized plate '{plate}' does not match expected format.",
                ))

            if not v_type:
                errors.append((
                    "INVALID_VEHICLE_TYPE",
                    "raw_vehicle_type",
                    raw.raw_vehicle_type,
                    f"Unsupported vehicle type '{raw.raw_vehicle_type}'. Expected TWO_WHEELER or FOUR_WHEELER.",
                ))

            if not resident:
                errors.append((
                    "MISSING_RESIDENT_NAME",
                    "raw_resident_name",
                    raw.raw_resident_name,
                    "Resident name is required.",
                ))

            if not wing:
                errors.append((
                    "MISSING_WING",
                    "raw_wing",
                    raw.raw_wing,
                    "Wing is required.",
                ))

            if not flat_no:
                errors.append((
                    "MISSING_FLAT_NUMBER",
                    "raw_flat_number",
                    raw.raw_flat_number,
                    "Flat number is required.",
                ))

            if errors:
                quarantined_count += 1
                for rule_code, field_name, raw_val, msg in errors:
                    db.add(
                        DataQualityError(
                            batch_id=batch_id,
                            bronze_row_id=raw.id,
                            rule_code=rule_code,
                            field_name=field_name,
                            raw_value=raw_val,
                            error_message=msg,
                        )
                    )
                continue

            is_dup = False
            if plate in seen_in_batch or plate in existing_plates:
                is_dup = True
                duplicate_count += 1
                db.add(
                    DataQualityError(
                        batch_id=batch_id,
                        bronze_row_id=raw.id,
                        rule_code="DUPLICATE_REGISTRATION_NUMBER",
                        field_name="raw_registration_number",
                        raw_value=raw.raw_registration_number,
                        error_message=f"Duplicate vehicle registration number '{plate}' detected.",
                    )
                )
            else:
                seen_in_batch.add(plate)

            staged = StagedVehicleRegistration(
                batch_id=batch_id,
                bronze_row_id=raw.id,
                normalized_registration_number=plate,
                vehicle_type=v_type,
                resident_name=resident,
                wing=wing,
                flat_number=flat_no,
                phone_number=phone,
                is_duplicate=is_dup,
                promotion_status="STAGED",
                promoted_vehicle_id=None,
            )
            db.add(staged)
            valid_count += 1

        metric = db.query(DataQualityMetric).filter(DataQualityMetric.batch_id == batch_id).first()
        if metric:
            metric.input_row_count = len(raw_rows)
            metric.valid_row_count = valid_count
            metric.quarantined_row_count = quarantined_count
            metric.duplicate_row_count = duplicate_count
            metric.computed_at = datetime.now(timezone.utc).replace(tzinfo=None)
        else:
            db.add(
                DataQualityMetric(
                    batch_id=batch_id,
                    input_row_count=len(raw_rows),
                    valid_row_count=valid_count,
                    quarantined_row_count=quarantined_count,
                    duplicate_row_count=duplicate_count,
                )
            )

        batch.quarantined_rows = quarantined_count
        db.commit()

        return {
            "batch_id": batch_id,
            "input_rows": len(raw_rows),
            "staged_valid_rows": valid_count,
            "quarantined_rows": quarantined_count,
            "duplicate_rows": duplicate_count,
            "promotion_status": "STAGED",
        }

    except (SQLAlchemyError, ValueError, Exception):
        db.rollback()
        raise
    finally:
        db.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Transform Bronze vehicle batch into Silver layer.")
    parser.add_argument("--batch-id", required=True, help="Bronze ingestion batch_id UUID")
    args = parser.parse_args()

    result = transform_bronze_batch(args.batch_id)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
