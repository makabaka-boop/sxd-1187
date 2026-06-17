from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from ..database import get_db
from ..models import models
from ..schemas import schemas
from .auth import get_admin_staff

router = APIRouter(prefix="/staff", tags=["人员管理"])


@router.get("/", response_model=List[schemas.Staff])
def get_staff(role: str = None, store_id: int = None, skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    query = db.query(models.Staff)
    if role:
        query = query.filter(models.Staff.role == role)
    if store_id:
        query = query.filter(models.Staff.store_id == store_id)
    staff_list = query.offset(skip).limit(limit).all()
    return staff_list


@router.get("/{staff_id}", response_model=schemas.Staff)
def get_staff_member(staff_id: int, db: Session = Depends(get_db)):
    staff = db.query(models.Staff).filter(models.Staff.id == staff_id).first()
    if staff is None:
        raise HTTPException(status_code=404, detail="人员不存在")
    return staff


@router.post("/", response_model=schemas.Staff)
def create_staff(
    staff: schemas.StaffCreate,
    db: Session = Depends(get_db),
    admin: models.Staff = Depends(get_admin_staff)
):
    db_staff = models.Staff(**staff.model_dump())
    db.add(db_staff)
    db.commit()
    db.refresh(db_staff)
    return db_staff


@router.put("/{staff_id}", response_model=schemas.Staff)
def update_staff(
    staff_id: int,
    staff: schemas.StaffCreate,
    db: Session = Depends(get_db),
    admin: models.Staff = Depends(get_admin_staff)
):
    db_staff = db.query(models.Staff).filter(models.Staff.id == staff_id).first()
    if db_staff is None:
        raise HTTPException(status_code=404, detail="人员不存在")
    for key, value in staff.model_dump().items():
        setattr(db_staff, key, value)
    db.commit()
    db.refresh(db_staff)
    return db_staff


@router.delete("/{staff_id}")
def delete_staff(
    staff_id: int,
    db: Session = Depends(get_db),
    admin: models.Staff = Depends(get_admin_staff)
):
    db_staff = db.query(models.Staff).filter(models.Staff.id == staff_id).first()
    if db_staff is None:
        raise HTTPException(status_code=404, detail="人员不存在")
    db_staff.is_active = False
    db.commit()
    return {"message": "人员已停用"}
