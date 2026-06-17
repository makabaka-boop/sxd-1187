from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from ..database import get_db
from ..models import models
from ..schemas import schemas
from .auth import get_admin_staff

router = APIRouter(prefix="/time-slots", tags=["备餐时段管理"])


@router.get("/", response_model=List[schemas.TimeSlot])
def get_time_slots(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    time_slots = db.query(models.TimeSlot).offset(skip).limit(limit).all()
    return time_slots


@router.get("/{slot_id}", response_model=schemas.TimeSlot)
def get_time_slot(slot_id: int, db: Session = Depends(get_db)):
    slot = db.query(models.TimeSlot).filter(models.TimeSlot.id == slot_id).first()
    if slot is None:
        raise HTTPException(status_code=404, detail="时段不存在")
    return slot


@router.post("/", response_model=schemas.TimeSlot)
def create_time_slot(
    slot: schemas.TimeSlotCreate,
    db: Session = Depends(get_db),
    admin: models.Staff = Depends(get_admin_staff)
):
    db_slot = models.TimeSlot(**slot.model_dump())
    db.add(db_slot)
    db.commit()
    db.refresh(db_slot)
    return db_slot


@router.put("/{slot_id}", response_model=schemas.TimeSlot)
def update_time_slot(
    slot_id: int,
    slot: schemas.TimeSlotCreate,
    db: Session = Depends(get_db),
    admin: models.Staff = Depends(get_admin_staff)
):
    db_slot = db.query(models.TimeSlot).filter(models.TimeSlot.id == slot_id).first()
    if db_slot is None:
        raise HTTPException(status_code=404, detail="时段不存在")
    for key, value in slot.model_dump().items():
        setattr(db_slot, key, value)
    db.commit()
    db.refresh(db_slot)
    return db_slot


@router.delete("/{slot_id}")
def delete_time_slot(
    slot_id: int,
    db: Session = Depends(get_db),
    admin: models.Staff = Depends(get_admin_staff)
):
    db_slot = db.query(models.TimeSlot).filter(models.TimeSlot.id == slot_id).first()
    if db_slot is None:
        raise HTTPException(status_code=404, detail="时段不存在")
    db_slot.is_active = False
    db.commit()
    return {"message": "时段已停用"}
