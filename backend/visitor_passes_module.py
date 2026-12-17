import secrets
from datetime import datetime, timedelta
from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, Session, mapped_column

from app.core.security import get_db, require_roles
from app.models.zsecurity_models import Base, Flat, User

admin_only = Depends(require_roles("ADMIN"))


class VisitorPass(Base):
    __tablename__ = "visitor_passes"
    __table_args__ = {"schema": "app"}

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    flat_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("app.flats.id", ondelete="CASCADE"), nullable=False, index=True
    )
    visitor_name: Mapped[str] = mapped_column(String(120), nullable=False)
    visitor_phone: Mapped[str | None] = mapped_column(String(30), nullable=True)
    registration_number: Mapped[str] = mapped_column(String(30), nullable=False, index=True)
    vehicle_type: Mapped[str] = mapped_column(String(20), nullable=False, default="FOUR_WHEELER")
    purpose: Mapped[str | None] = mapped_column(String(120), nullable=True)
    qr_token: Mapped[str] = mapped_column(String(128), unique=True, nullable=False, index=True)
    valid_from: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    valid_until: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="ACTIVE")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)


class VisitorPassCreate(BaseModel):
    flat_id: int
    visitor_name: str = Field(min_length=1, max_length=120)
    visitor_phone: Optional[str] = Field(default=None, max_length=30)
    registration_number: str = Field(min_length=3, max_length=30)
    vehicle_type: Literal["FOUR_WHEELER", "TWO_WHEELER"] = "FOUR_WHEELER"
    purpose: Optional[str] = Field(default="Guest Visit", max_length=120)
    duration_hours: int = Field(default=12, ge=1, le=168)


class VisitorPassOut(BaseModel):
    id: int
    flat_id: int
    visitor_name: str
    visitor_phone: Optional[str]
    registration_number: str
    vehicle_type: str
    purpose: Optional[str]
    qr_token: str
    valid_from: datetime
    valid_until: datetime
    status: str

    model_config = {"from_attributes": True}


router = APIRouter(prefix="/visitor-passes", tags=["Visitor Passes"])


def ensure_visitor_passes_table() -> None:
    from app.core.database import engine

    VisitorPass.__table__.create(bind=engine, checkfirst=True)


@router.get("", response_model=list[VisitorPassOut])
def list_visitor_passes(
    db: Session = Depends(get_db),
    _current: tuple[User, list[str]] = admin_only,
):
    return db.query(VisitorPass).order_by(VisitorPass.id.desc()).all()


@router.post("", response_model=VisitorPassOut, status_code=status.HTTP_201_CREATED)
def create_visitor_pass(
    payload: VisitorPassCreate,
    db: Session = Depends(get_db),
    _current: tuple[User, list[str]] = admin_only,
):
    if not db.get(Flat, payload.flat_id):
        raise HTTPException(status_code=404, detail="Host flat not found")

    now = datetime.utcnow()
    vpass = VisitorPass(
        flat_id=payload.flat_id,
        visitor_name=payload.visitor_name.strip(),
        visitor_phone=payload.visitor_phone.strip() if payload.visitor_phone else None,
        registration_number=payload.registration_number.strip().upper(),
        vehicle_type=payload.vehicle_type,
        purpose=payload.purpose.strip() if payload.purpose else None,
        qr_token=f"VPASS_{secrets.token_urlsafe(24)}",
        valid_from=now,
        valid_until=now + timedelta(hours=payload.duration_hours),
        status="ACTIVE",
    )
    db.add(vpass)
    db.commit()
    db.refresh(vpass)
    return vpass


@router.post("/{pass_id}/revoke", response_model=VisitorPassOut)
def revoke_visitor_pass(
    pass_id: int,
    db: Session = Depends(get_db),
    _current: tuple[User, list[str]] = admin_only,
):
    vpass = db.get(VisitorPass, pass_id)
    if not vpass:
        raise HTTPException(status_code=404, detail="Visitor pass not found")
    vpass.status = "REVOKED"
    db.commit()
    db.refresh(vpass)
    return vpass
