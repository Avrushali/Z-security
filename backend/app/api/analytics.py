from __future__ import annotations

from pathlib import Path
import sys

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.security import get_db, require_roles
from app.models import User
from app.schemas.analytics import (
    AnalyticsOverviewResponse,
    DataQualityBatchItem,
    FailedVerificationItem,
    GuardActivityItem,
    RevokedInactiveVehicleItem,
    WingVehicleSummaryItem,
)

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

router = APIRouter(prefix="/analytics", tags=["Gold Analytics"])
admin_only = Depends(require_roles("ADMIN"))


@router.post("/refresh")
def trigger_gold_refresh(_: tuple[User, list[str]] = admin_only):
    try:
        from data_engineering.analytics.gold_analytics_builder import refresh_gold_layer
    except ImportError:
        analytics_dir = REPO_ROOT / "data-engineering" / "analytics"
        if str(analytics_dir) not in sys.path:
            sys.path.insert(0, str(analytics_dir))
        from gold_analytics_builder import refresh_gold_layer

    try:
        return refresh_gold_layer()
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Gold refresh failed: {exc}",
        )


@router.get("/overview", response_model=AnalyticsOverviewResponse)
def get_analytics_overview(
    db: Session = Depends(get_db),
    _: tuple[User, list[str]] = admin_only,
):
    total_vehicles = int(
        db.execute(text("SELECT COUNT(*) FROM `gold`.`dim_vehicle_status`;")).scalar() or 0
    )
    active_vehicles = int(
        db.execute(
            text(
                "SELECT COUNT(*) FROM `gold`.`dim_vehicle_status` "
                "WHERE `approval_status` = 'APPROVED' AND `operational_status` = 'ACTIVE';"
            )
        ).scalar()
        or 0
    )
    revoked_or_inactive = max(total_vehicles - active_vehicles, 0)

    total_scans = int(
        db.execute(text("SELECT COALESCE(SUM(`scan_count`), 0) FROM `gold`.`fact_daily_scans`;")).scalar()
        or 0
    )
    valid_scans = int(
        db.execute(
            text(
                "SELECT COALESCE(SUM(`scan_count`), 0) FROM `gold`.`fact_daily_scans` "
                "WHERE `outcome` = 'VALID_ACTIVE';"
            )
        ).scalar()
        or 0
    )
    failed_scans = max(total_scans - valid_scans, 0)

    batch_rows = db.execute(
        text(
            "SELECT `batch_id`, `source_filename`, `batch_status`, `input_row_count`, "
            "`valid_row_count`, `quarantined_row_count`, `duplicate_row_count`, `valid_row_pct`, "
            "`started_at`, `completed_at`, `refreshed_at` "
            "FROM `gold`.`vw_data_quality_overview` "
            "ORDER BY `refreshed_at` DESC LIMIT 10;"
        )
    ).mappings().all()

    return AnalyticsOverviewResponse(
        total_vehicles=total_vehicles,
        active_vehicles=active_vehicles,
        revoked_or_inactive_vehicles=revoked_or_inactive,
        total_scans=total_scans,
        valid_scans=valid_scans,
        failed_scans=failed_scans,
        latest_batches=[DataQualityBatchItem(**dict(r)) for r in batch_rows],
    )


@router.get("/vehicles-by-wing", response_model=list[WingVehicleSummaryItem])
def get_vehicles_by_wing(
    db: Session = Depends(get_db),
    _: tuple[User, list[str]] = admin_only,
):
    rows = db.execute(
        text(
            "SELECT `wing`, `vehicle_type`, `approval_status`, `operational_status`, `vehicle_count` "
            "FROM `gold`.`vw_vehicles_by_wing_and_type` "
            "ORDER BY `wing` ASC, `vehicle_type` ASC;"
        )
    ).mappings().all()
    return [WingVehicleSummaryItem(**dict(r)) for r in rows]


@router.get("/revoked-inactive-vehicles", response_model=list[RevokedInactiveVehicleItem])
def get_revoked_inactive_vehicles(
    db: Session = Depends(get_db),
    _: tuple[User, list[str]] = admin_only,
):
    rows = db.execute(
        text(
            "SELECT `wing`, `vehicle_type`, `operational_status`, `vehicle_count`, `total_revoked_qr_tokens` "
            "FROM `gold`.`vw_revoked_and_inactive_vehicles` "
            "ORDER BY `wing` ASC, `vehicle_type` ASC;"
        )
    ).mappings().all()
    return [RevokedInactiveVehicleItem(**dict(r)) for r in rows]


@router.get("/failed-verifications", response_model=list[FailedVerificationItem])
def get_failed_verifications(
    db: Session = Depends(get_db),
    _: tuple[User, list[str]] = admin_only,
):
    rows = db.execute(
        text(
            "SELECT `scan_date`, `wing`, `vehicle_type`, `outcome`, `failed_scan_count` "
            "FROM `gold`.`vw_failed_verification_summary` "
            "ORDER BY `scan_date` DESC, `failed_scan_count` DESC;"
        )
    ).mappings().all()
    return [FailedVerificationItem(**dict(r)) for r in rows]


@router.get("/guard-activity", response_model=list[GuardActivityItem])
def get_guard_activity(
    db: Session = Depends(get_db),
    _: tuple[User, list[str]] = admin_only,
):
    rows = db.execute(
        text(
            "SELECT `scanner_user_id`, `scanner_name`, `total_scans`, `valid_scans`, "
            "`failed_or_flagged_scans`, `last_scan_at` "
            "FROM `gold`.`vw_security_guard_activity` "
            "ORDER BY `total_scans` DESC;"
        )
    ).mappings().all()
    return [GuardActivityItem(**dict(r)) for r in rows]


@router.get("/data-quality", response_model=list[DataQualityBatchItem])
def get_data_quality(
    db: Session = Depends(get_db),
    _: tuple[User, list[str]] = admin_only,
):
    rows = db.execute(
        text(
            "SELECT `batch_id`, `source_filename`, `batch_status`, `input_row_count`, "
            "`valid_row_count`, `quarantined_row_count`, `duplicate_row_count`, `valid_row_pct`, "
            "`started_at`, `completed_at`, `refreshed_at` "
            "FROM `gold`.`vw_data_quality_overview` "
            "ORDER BY `refreshed_at` DESC;"
        )
    ).mappings().all()
    return [DataQualityBatchItem(**dict(r)) for r in rows]
