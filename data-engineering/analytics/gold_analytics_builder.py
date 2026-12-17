from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
from typing import Any

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

BACKEND_DIR = Path(__file__).resolve().parents[2] / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.database import SessionLocal

GOLD_DDL_STATEMENTS: list[str] = [
    """
    CREATE TABLE IF NOT EXISTS `gold`.`dim_vehicle_status` (
        `vehicle_id` INT NOT NULL PRIMARY KEY,
        `registration_number` VARCHAR(24) NOT NULL,
        `vehicle_type` VARCHAR(24) NOT NULL,
        `wing` VARCHAR(16) NOT NULL,
        `flat_number` VARCHAR(24) NOT NULL,
        `resident_name` VARCHAR(150) NOT NULL,
        `approval_status` VARCHAR(20) NOT NULL,
        `operational_status` VARCHAR(20) NOT NULL,
        `active_qr_token_count` INT NOT NULL DEFAULT 0,
        `revoked_qr_token_count` INT NOT NULL DEFAULT 0,
        `refreshed_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
        KEY `ix_gold_dim_vehicle_wing_type` (`wing`, `vehicle_type`),
        KEY `ix_gold_dim_vehicle_op_status` (`operational_status`)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
    """,
    """
    CREATE TABLE IF NOT EXISTS `gold`.`fact_etl_batch_health` (
        `batch_id` CHAR(36) NOT NULL PRIMARY KEY,
        `source_filename` VARCHAR(255) NULL,
        `batch_status` VARCHAR(20) NOT NULL,
        `input_row_count` INT NOT NULL DEFAULT 0,
        `valid_row_count` INT NOT NULL DEFAULT 0,
        `quarantined_row_count` INT NOT NULL DEFAULT 0,
        `duplicate_row_count` INT NOT NULL DEFAULT 0,
        `started_at` DATETIME NULL,
        `completed_at` DATETIME NULL,
        `refreshed_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
    """,
    """
    CREATE OR REPLACE VIEW `gold`.`vw_vehicles_by_wing_and_type` AS
    SELECT
        `wing`,
        `vehicle_type`,
        `approval_status`,
        `operational_status`,
        COUNT(*) AS `vehicle_count`
    FROM `gold`.`dim_vehicle_status`
    GROUP BY
        `wing`,
        `vehicle_type`,
        `approval_status`,
        `operational_status`;
    """,
    """
    CREATE OR REPLACE VIEW `gold`.`vw_revoked_and_inactive_vehicles` AS
    SELECT
        `wing`,
        `vehicle_type`,
        `operational_status`,
        COUNT(*) AS `vehicle_count`,
        SUM(`revoked_qr_token_count`) AS `total_revoked_qr_tokens`
    FROM `gold`.`dim_vehicle_status`
    WHERE `operational_status` IN ('REVOKED', 'INACTIVE')
       OR `revoked_qr_token_count` > 0
    GROUP BY
        `wing`,
        `vehicle_type`,
        `operational_status`;
    """,
    """
    CREATE OR REPLACE VIEW `gold`.`vw_failed_verification_summary` AS
    SELECT
        `scan_date`,
        `wing`,
        `vehicle_type`,
        `outcome`,
        SUM(`scan_count`) AS `failed_scan_count`
    FROM `gold`.`fact_daily_scans`
    WHERE `outcome` <> 'VALID_ACTIVE'
    GROUP BY
        `scan_date`,
        `wing`,
        `vehicle_type`,
        `outcome`;
    """,
    """
    CREATE OR REPLACE VIEW `gold`.`vw_security_guard_activity` AS
    SELECT
        COALESCE(se.`scanned_by_user_id`, 0) AS `scanner_user_id`,
        COALESCE(u.`full_name`, 'UNKNOWN_USER') AS `scanner_name`,
        COUNT(*) AS `total_scans`,
        SUM(CASE WHEN se.`outcome` = 'VALID_ACTIVE' THEN 1 ELSE 0 END) AS `valid_scans`,
        SUM(CASE WHEN se.`outcome` <> 'VALID_ACTIVE' THEN 1 ELSE 0 END) AS `failed_or_flagged_scans`,
        MAX(se.`scanned_at`) AS `last_scan_at`
    FROM `app`.`scan_events` se
    LEFT JOIN `app`.`users` u ON u.`id` = se.`scanned_by_user_id`
    GROUP BY
        COALESCE(se.`scanned_by_user_id`, 0),
        COALESCE(u.`full_name`, 'UNKNOWN_USER');
    """,
    """
    CREATE OR REPLACE VIEW `gold`.`vw_data_quality_overview` AS
    SELECT
        `batch_id`,
        `source_filename`,
        `batch_status`,
        `input_row_count`,
        `valid_row_count`,
        `quarantined_row_count`,
        `duplicate_row_count`,
        CASE
            WHEN `input_row_count` > 0
            THEN ROUND((`valid_row_count` / `input_row_count`) * 100, 2)
            ELSE 0.00
        END AS `valid_row_pct`,
        `started_at`,
        `completed_at`,
        `refreshed_at`
    FROM `gold`.`fact_etl_batch_health`;
    """,
]


def refresh_gold_layer() -> dict[str, Any]:
    db = SessionLocal()
    try:
        for ddl in GOLD_DDL_STATEMENTS:
            db.execute(text(ddl))

        # Refresh dim_vehicle_status idempotently
        db.execute(text("TRUNCATE TABLE `gold`.`dim_vehicle_status`;"))
        db.execute(
            text(
                """
                INSERT INTO `gold`.`dim_vehicle_status` (
                    `vehicle_id`,
                    `registration_number`,
                    `vehicle_type`,
                    `wing`,
                    `flat_number`,
                    `resident_name`,
                    `approval_status`,
                    `operational_status`,
                    `active_qr_token_count`,
                    `revoked_qr_token_count`
                )
                SELECT
                    v.`id` AS `vehicle_id`,
                    v.`registration_number`,
                    v.`vehicle_type`,
                    f.`wing`,
                    f.`flat_number`,
                    r.`full_name` AS `resident_name`,
                    v.`approval_status`,
                    v.`operational_status`,
                    COALESCE(SUM(CASE WHEN qt.`status` = 'ACTIVE' THEN 1 ELSE 0 END), 0) AS `active_qr_token_count`,
                    COALESCE(SUM(CASE WHEN qt.`status` = 'REVOKED' THEN 1 ELSE 0 END), 0) AS `revoked_qr_token_count`
                FROM `app`.`vehicles` v
                INNER JOIN `app`.`flats` f ON f.`id` = v.`flat_id`
                INNER JOIN `app`.`residents` r ON r.`id` = v.`resident_id`
                LEFT JOIN `app`.`qr_tokens` qt ON qt.`vehicle_id` = v.`id`
                GROUP BY
                    v.`id`,
                    v.`registration_number`,
                    v.`vehicle_type`,
                    f.`wing`,
                    f.`flat_number`,
                    r.`full_name`,
                    v.`approval_status`,
                    v.`operational_status`;
                """
            )
        )

        # Refresh fact_etl_batch_health idempotently
        db.execute(text("TRUNCATE TABLE `gold`.`fact_etl_batch_health`;"))
        db.execute(
            text(
                """
                INSERT INTO `gold`.`fact_etl_batch_health` (
                    `batch_id`,
                    `source_filename`,
                    `batch_status`,
                    `input_row_count`,
                    `valid_row_count`,
                    `quarantined_row_count`,
                    `duplicate_row_count`,
                    `started_at`,
                    `completed_at`
                )
                SELECT
                    b.`batch_id`,
                    b.`source_filename`,
                    b.`status` AS `batch_status`,
                    COALESCE(m.`input_row_count`, b.`total_rows`, 0) AS `input_row_count`,
                    COALESCE(m.`valid_row_count`, 0) AS `valid_row_count`,
                    COALESCE(m.`quarantined_row_count`, b.`quarantined_rows`, 0) AS `quarantined_row_count`,
                    COALESCE(m.`duplicate_row_count`, 0) AS `duplicate_row_count`,
                    b.`started_at`,
                    b.`completed_at`
                FROM `bronze`.`ingestion_batches` b
                LEFT JOIN `silver`.`data_quality_metrics` m ON m.`batch_id` = b.`batch_id`;
                """
            )
        )

        # Refresh fact_daily_scans idempotently from app.scan_events
        db.execute(text("TRUNCATE TABLE `gold`.`fact_daily_scans`;"))
        db.execute(
            text(
                """
                INSERT INTO `gold`.`fact_daily_scans` (
                    `scan_date`,
                    `wing`,
                    `vehicle_type`,
                    `outcome`,
                    `scan_count`
                )
                SELECT
                    DATE(se.`scanned_at`) AS `scan_date`,
                    COALESCE(f.`wing`, 'UNKNOWN') AS `wing`,
                    COALESCE(v.`vehicle_type`, 'UNKNOWN') AS `vehicle_type`,
                    se.`outcome`,
                    COUNT(*) AS `scan_count`
                FROM `app`.`scan_events` se
                LEFT JOIN `app`.`vehicles` v ON v.`id` = se.`vehicle_id`
                LEFT JOIN `app`.`flats` f ON f.`id` = v.`flat_id`
                GROUP BY
                    DATE(se.`scanned_at`),
                    COALESCE(f.`wing`, 'UNKNOWN'),
                    COALESCE(v.`vehicle_type`, 'UNKNOWN'),
                    se.`outcome`;
                """
            )
        )

        db.commit()

        dim_count = db.execute(text("SELECT COUNT(*) FROM `gold`.`dim_vehicle_status`;")).scalar()
        batch_count = db.execute(text("SELECT COUNT(*) FROM `gold`.`fact_etl_batch_health`;")).scalar()
        scan_rows = db.execute(text("SELECT COUNT(*) FROM `gold`.`fact_daily_scans`;")).scalar()

        return {
            "refreshed_at_utc": datetime.now(timezone.utc).isoformat(),
            "dim_vehicle_status_rows": int(dim_count or 0),
            "fact_etl_batch_health_rows": int(batch_count or 0),
            "fact_daily_scans_rows": int(scan_rows or 0),
            "views_created": [
                "gold.vw_vehicles_by_wing_and_type",
                "gold.vw_revoked_and_inactive_vehicles",
                "gold.vw_failed_verification_summary",
                "gold.vw_security_guard_activity",
                "gold.vw_data_quality_overview",
            ],
        }
    except SQLAlchemyError:
        db.rollback()
        raise
    finally:
        db.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Build and refresh Gold analytical tables and views.")
    parser.add_argument("--refresh", action="store_true", help="Refresh Gold tables and views")
    args = parser.parse_args()

    result = refresh_gold_layer()
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
