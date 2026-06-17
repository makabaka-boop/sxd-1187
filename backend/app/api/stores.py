from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from ..database import get_db
from ..models import models
from ..schemas import schemas
from .auth import get_admin_staff

router = APIRouter(prefix="/stores", tags=["门店管理"])


@router.get("/", response_model=List[schemas.Store])
def get_stores(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    stores = db.query(models.Store).offset(skip).limit(limit).all()
    return stores


@router.get("/{store_id}", response_model=schemas.Store)
def get_store(store_id: int, db: Session = Depends(get_db)):
    store = db.query(models.Store).filter(models.Store.id == store_id).first()
    if store is None:
        raise HTTPException(status_code=404, detail="门店不存在")
    return store


@router.post("/", response_model=schemas.Store)
def create_store(
    store: schemas.StoreCreate,
    db: Session = Depends(get_db),
    admin: models.Staff = Depends(get_admin_staff)
):
    db_store = db.query(models.Store).filter(models.Store.name == store.name).first()
    if db_store:
        raise HTTPException(status_code=400, detail="门店名称已存在")
    db_store = models.Store(**store.model_dump())
    db.add(db_store)
    db.commit()
    db.refresh(db_store)
    return db_store


@router.put("/{store_id}", response_model=schemas.Store)
def update_store(
    store_id: int,
    store: schemas.StoreCreate,
    db: Session = Depends(get_db),
    admin: models.Staff = Depends(get_admin_staff)
):
    db_store = db.query(models.Store).filter(models.Store.id == store_id).first()
    if db_store is None:
        raise HTTPException(status_code=404, detail="门店不存在")
    for key, value in store.model_dump().items():
        setattr(db_store, key, value)
    db.commit()
    db.refresh(db_store)
    return db_store


@router.delete("/{store_id}")
def delete_store(
    store_id: int,
    db: Session = Depends(get_db),
    admin: models.Staff = Depends(get_admin_staff)
):
    db_store = db.query(models.Store).filter(models.Store.id == store_id).first()
    if db_store is None:
        raise HTTPException(status_code=404, detail="门店不存在")
    db_store.is_active = False
    db.commit()
    return {"message": "门店已停用"}
