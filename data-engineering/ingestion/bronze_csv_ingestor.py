from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
from typing import Any
import uuid

import pandas as pd
from sqlalchemy.exc import SQLAlchemyError

BACKEND_DIR = Path(__file__).resolve().parents[2] / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.database import SessionLocal
from app.models import IngestionBatch, RawVehicleRegistration


def compute_file_sha256(file_path: Path) -> str:
    hasher = hashlib.sha256()
    with file_path.open("rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def _clean_raw_value(val: Any) -> str | None:
    if pd.isna(val):
        return None
    text_val = str(val)
    return text_val if text_val.strip() != "" else None


def _pick_first_column(row: dict[str, Any], candidates: list[str]) -> str | None:
    lowered_map = {str(k).strip().lower(): v for k, v in row.items()}
    for col in candidates:
        if col.lower() in lowered_map:
            return _clean_raw_value(lowered_map[col.lower()])
    return None


def ingest_vehicle_csv(csv_path: Path, source_type: str = "CSV_UPLOAD") -> dict[str, Any]:
    if not csv_path.exists() or not csv_path.is_file():
        raise FileNotFoundError(f"CSV file not found: {csv_path}")

    batch_id = str(uuid.uuid4())
    checksum = compute_file_sha256(csv_path)

    db = SessionLocal()
    try:
        batch = IngestionBatch(
            batch_id=batch_id,
            source_type=source_type,
            source_filename=csv_path.name,
            source_checksum_sha256=checksum,
            status="STARTED",
            total_rows=0,
            quarantined_rows=0,
        )
        db.add(batch)
        db.commit()

        df = pd.read_csv(csv_path, dtype=str, keep_default_na=True)
        total_rows = len(df)

        raw_records: list[RawVehicleRegistration] = []
        for idx, series in df.iterrows():
            row_dict = {
                str(k): (None if pd.isna(v) else str(v))
                for k, v in series.to_dict().items()
            }
            raw_records.append(
                RawVehicleRegistration(
                    batch_id=batch_id,
                    row_number=int(idx) + 1,
                    raw_registration_number=_pick_first_column(
                        row_dict,
                        ["registration_number", "vehicle_number", "plate_number", "reg_no"],
                    ),
                    raw_vehicle_type=_pick_first_column(
                        row_dict,
                        ["vehicle_type", "category", "type"],
                    ),
                    raw_resident_name=_pick_first_column(
                        row_dict,
                        ["resident_name", "owner_name", "name"],
                    ),
                    raw_wing=_pick_first_column(
                        row_dict,
                        ["wing", "building", "tower"],
                    ),
                    raw_flat_number=_pick_first_column(
                        row_dict,
                        ["flat_number", "flat_no", "flat", "unit_no"],
                    ),
                    raw_phone_number=_pick_first_column(
                        row_dict,
                        ["phone_number", "phone", "mobile", "contact_number"],
                    ),
                    raw_payload_json=json.loads(json.dumps(row_dict, ensure_ascii=False)),
                )
            )

        if raw_records:
            db.bulk_save_objects(raw_records)

        batch.total_rows = total_rows
        batch.status = "SUCCEEDED"
        batch.completed_at = datetime.now(timezone.utc).replace(tzinfo=None)
        db.commit()

        return {
            "batch_id": batch_id,
            "filename": csv_path.name,
            "sha256": checksum,
            "total_rows": total_rows,
            "status": batch.status,
        }

    except (SQLAlchemyError, Exception) as exc:
        db.rollback()
        try:
            failed_batch = db.query(IngestionBatch).filter(IngestionBatch.batch_id == batch_id).first()
            if failed_batch:
                failed_batch.status = "FAILED"
                failed_batch.error_message = str(exc)[:1000]
                failed_batch.completed_at = datetime.now(timezone.utc).replace(tzinfo=None)
                db.commit()
        except Exception:
            db.rollback()
        raise
    finally:
        db.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest society vehicle CSV into Bronze layer.")
    parser.add_argument("--file", required=True, help="Path to input CSV file")
    parser.add_argument("--source-type", default="CSV_UPLOAD", help="Ingestion source type")
    args = parser.parse_args()

    result = ingest_vehicle_csv(Path(args.file), source_type=args.source_type)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
