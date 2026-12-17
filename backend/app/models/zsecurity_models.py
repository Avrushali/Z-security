from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import DeclarativeBase, relationship


class Base(DeclarativeBase):
    pass


class Role(Base):
    __tablename__ = "roles"
    __table_args__ = {"schema": "app"}

    id = Column(Integer, primary_key=True, autoincrement=True)
    code = Column(String(32), unique=True, nullable=False)
    name = Column(String(64), nullable=False)
    created_at = Column(DateTime, server_default=func.now(), nullable=False)

    users = relationship("UserRole", back_populates="role", cascade="all, delete-orphan")


class User(Base):
    __tablename__ = "users"
    __table_args__ = {"schema": "app"}

    id = Column(Integer, primary_key=True, autoincrement=True)
    full_name = Column(String(120), nullable=False)
    email = Column(String(150), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, server_default=func.now(), nullable=False)
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now(), nullable=False)

    roles = relationship("UserRole", back_populates="user", cascade="all, delete-orphan")


class UserRole(Base):
    __tablename__ = "user_roles"
    __table_args__ = (
        UniqueConstraint("user_id", "role_id", name="uq_user_role"),
        {"schema": "app"},
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("app.users.id", ondelete="CASCADE"), nullable=False)
    role_id = Column(Integer, ForeignKey("app.roles.id", ondelete="CASCADE"), nullable=False)

    user = relationship("User", back_populates="roles")
    role = relationship("Role", back_populates="users")


class Flat(Base):
    __tablename__ = "flats"
    __table_args__ = (
        UniqueConstraint("wing", "flat_number", name="uq_wing_flat"),
        {"schema": "app"},
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    wing = Column(String(16), nullable=False, index=True)
    flat_number = Column(String(24), nullable=False)
    floor_number = Column(Integer, nullable=True)
    is_occupied = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, server_default=func.now(), nullable=False)

    residents = relationship("Resident", back_populates="flat")
    vehicles = relationship("Vehicle", back_populates="flat")


class Resident(Base):
    __tablename__ = "residents"
    __table_args__ = {"schema": "app"}

    id = Column(Integer, primary_key=True, autoincrement=True)
    flat_id = Column(Integer, ForeignKey("app.flats.id", ondelete="RESTRICT"), nullable=False, index=True)
    full_name = Column(String(150), nullable=False)
    phone_number = Column(String(24), nullable=True)
    email = Column(String(150), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, server_default=func.now(), nullable=False)
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now(), nullable=False)

    flat = relationship("Flat", back_populates="residents")
    vehicles = relationship("Vehicle", back_populates="resident")


class Vehicle(Base):
    __tablename__ = "vehicles"
    __table_args__ = (
        Index("ix_vehicles_status", "approval_status", "operational_status"),
        {"schema": "app"},
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    resident_id = Column(Integer, ForeignKey("app.residents.id", ondelete="RESTRICT"), nullable=False, index=True)
    flat_id = Column(Integer, ForeignKey("app.flats.id", ondelete="RESTRICT"), nullable=False, index=True)
    registration_number = Column(String(24), unique=True, nullable=False, index=True)
    vehicle_type = Column(String(24), nullable=False)
    make_model = Column(String(100), nullable=True)
    color = Column(String(40), nullable=True)
    approval_status = Column(String(20), default="PENDING", nullable=False)
    operational_status = Column(String(20), default="INACTIVE", nullable=False)
    approved_by_user_id = Column(Integer, ForeignKey("app.users.id", ondelete="SET NULL"), nullable=True)
    approved_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, server_default=func.now(), nullable=False)
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now(), nullable=False)

    resident = relationship("Resident", back_populates="vehicles")
    flat = relationship("Flat", back_populates="vehicles")
    qr_tokens = relationship("QRToken", back_populates="vehicle", cascade="all, delete-orphan")


class QRToken(Base):
    __tablename__ = "qr_tokens"
    __table_args__ = {"schema": "app"}

    id = Column(Integer, primary_key=True, autoincrement=True)
    vehicle_id = Column(Integer, ForeignKey("app.vehicles.id", ondelete="CASCADE"), nullable=False, index=True)
    token_hash = Column(String(64), unique=True, nullable=False, index=True)
    token_prefix = Column(String(16), nullable=False)
    status = Column(String(20), default="ACTIVE", nullable=False)
    issued_at = Column(DateTime, server_default=func.now(), nullable=False)
    revoked_at = Column(DateTime, nullable=True)
    revoked_reason = Column(String(255), nullable=True)

    vehicle = relationship("Vehicle", back_populates="qr_tokens")


class ScanEvent(Base):
    __tablename__ = "scan_events"
    __table_args__ = (
        Index("ix_scan_events_scanned_at", "scanned_at"),
        {"schema": "app"},
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    qr_token_id = Column(Integer, ForeignKey("app.qr_tokens.id", ondelete="SET NULL"), nullable=True)
    vehicle_id = Column(Integer, ForeignKey("app.vehicles.id", ondelete="SET NULL"), nullable=True)
    scanned_by_user_id = Column(Integer, ForeignKey("app.users.id", ondelete="SET NULL"), nullable=True)
    scan_method = Column(String(24), nullable=False)
    outcome = Column(String(32), nullable=False)
    attempted_plate = Column(String(24), nullable=True)
    scanned_at = Column(DateTime, server_default=func.now(), nullable=False)


class AuditLog(Base):
    __tablename__ = "audit_logs"
    __table_args__ = {"schema": "app"}

    id = Column(Integer, primary_key=True, autoincrement=True)
    actor_user_id = Column(Integer, ForeignKey("app.users.id", ondelete="SET NULL"), nullable=True)
    action = Column(String(64), nullable=False)
    entity_type = Column(String(64), nullable=False)
    entity_id = Column(String(64), nullable=True)
    details_json = Column(JSON, nullable=True)
    created_at = Column(DateTime, server_default=func.now(), nullable=False)


class IngestionBatch(Base):
    __tablename__ = "ingestion_batches"
    __table_args__ = {"schema": "bronze"}

    batch_id = Column(String(36), primary_key=True)
    source_type = Column(String(32), nullable=False)
    source_filename = Column(String(255), nullable=True)
    source_checksum_sha256 = Column(String(64), nullable=True)
    status = Column(String(20), default="STARTED", nullable=False)
    total_rows = Column(Integer, default=0, nullable=False)
    quarantined_rows = Column(Integer, default=0, nullable=False)
    error_message = Column(Text, nullable=True)
    started_at = Column(DateTime, server_default=func.now(), nullable=False)
    completed_at = Column(DateTime, nullable=True)


class RawVehicleRegistration(Base):
    __tablename__ = "raw_vehicle_registrations"
    __table_args__ = {"schema": "bronze"}

    id = Column(Integer, primary_key=True, autoincrement=True)
    batch_id = Column(
        String(36),
        ForeignKey("bronze.ingestion_batches.batch_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    row_number = Column(Integer, nullable=False)
    raw_registration_number = Column(String(100), nullable=True)
    raw_vehicle_type = Column(String(100), nullable=True)
    raw_resident_name = Column(String(200), nullable=True)
    raw_wing = Column(String(50), nullable=True)
    raw_flat_number = Column(String(50), nullable=True)
    raw_phone_number = Column(String(50), nullable=True)
    raw_payload_json = Column(JSON, nullable=True)
    ingested_at = Column(DateTime, server_default=func.now(), nullable=False)


class StagedVehicleRegistration(Base):
    __tablename__ = "staged_vehicle_registrations"
    __table_args__ = (
        UniqueConstraint("bronze_row_id", name="uq_silver_bronze_row"),
        {"schema": "silver"},
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    batch_id = Column(String(36), nullable=False, index=True)
    bronze_row_id = Column(Integer, nullable=False)
    normalized_registration_number = Column(String(24), nullable=False, index=True)
    vehicle_type = Column(String(24), nullable=False)
    resident_name = Column(String(150), nullable=False)
    wing = Column(String(16), nullable=False)
    flat_number = Column(String(24), nullable=False)
    phone_number = Column(String(24), nullable=True)
    is_duplicate = Column(Boolean, default=False, nullable=False)
    promotion_status = Column(String(20), default="STAGED", nullable=False)
    promoted_vehicle_id = Column(Integer, nullable=True)
    transformed_at = Column(DateTime, server_default=func.now(), nullable=False)


class DataQualityError(Base):
    __tablename__ = "data_quality_errors"
    __table_args__ = {"schema": "silver"}

    id = Column(Integer, primary_key=True, autoincrement=True)
    batch_id = Column(String(36), nullable=False, index=True)
    bronze_row_id = Column(Integer, nullable=True)
    rule_code = Column(String(64), nullable=False)
    field_name = Column(String(64), nullable=True)
    raw_value = Column(Text, nullable=True)
    error_message = Column(String(500), nullable=False)
    quarantined_at = Column(DateTime, server_default=func.now(), nullable=False)


class DataQualityMetric(Base):
    __tablename__ = "data_quality_metrics"
    __table_args__ = {"schema": "silver"}

    id = Column(Integer, primary_key=True, autoincrement=True)
    batch_id = Column(String(36), unique=True, nullable=False)
    input_row_count = Column(Integer, nullable=False)
    valid_row_count = Column(Integer, nullable=False)
    quarantined_row_count = Column(Integer, nullable=False)
    duplicate_row_count = Column(Integer, nullable=False)
    computed_at = Column(DateTime, server_default=func.now(), nullable=False)


class FactDailyScan(Base):
    __tablename__ = "fact_daily_scans"
    __table_args__ = (
        UniqueConstraint("scan_date", "wing", "vehicle_type", "outcome", name="uq_gold_daily_scan"),
        {"schema": "gold"},
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    scan_date = Column(Date, nullable=False)
    wing = Column(String(16), nullable=False)
    vehicle_type = Column(String(24), nullable=False)
    outcome = Column(String(32), nullable=False)
    scan_count = Column(Integer, default=0, nullable=False)
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now(), nullable=False)
