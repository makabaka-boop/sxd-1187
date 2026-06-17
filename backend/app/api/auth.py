from fastapi import APIRouter, Depends, HTTPException, Header
from sqlalchemy.orm import Session
from typing import Dict
from ..database import get_db
from ..models import models
from ..schemas import schemas
import uuid
import time

router = APIRouter(prefix="/auth", tags=["身份认证"])

ROLE_NAMES = {
    "admin": "管理员",
    "preparer": "备餐人员",
    "reviewer": "复核人员"
}

sessions: Dict[str, Dict] = {}


def get_current_staff(
    authorization: str = Header(None),
    db: Session = Depends(get_db)
):
    if not authorization:
        raise HTTPException(status_code=401, detail="未登录")
    token = authorization.replace("Bearer ", "")
    session = sessions.get(token)
    if not session or session.get("expire_at", 0) < time.time():
        if token in sessions:
            del sessions[token]
        raise HTTPException(status_code=401, detail="登录已过期，请重新登录")
    staff = db.query(models.Staff).filter(models.Staff.id == session["staff_id"]).first()
    if not staff or not staff.is_active:
        raise HTTPException(status_code=401, detail="人员不存在或已停用")
    return staff


def get_admin_staff(
    current_staff: models.Staff = Depends(get_current_staff)
):
    if current_staff.role != "admin":
        raise HTTPException(status_code=403, detail="只有管理员可以操作基础数据")
    return current_staff


def get_current_staff_optional(
    authorization: str = Header(None),
    db: Session = Depends(get_db)
):
    if not authorization:
        return None
    try:
        return get_current_staff(authorization=authorization, db=db)
    except HTTPException:
        return None


@router.get("/staff/list", response_model=list)
def list_active_staff(db: Session = Depends(get_db)):
    staff_list = db.query(models.Staff).filter(models.Staff.is_active == True).all()
    result = []
    for staff in staff_list:
        store = db.query(models.Store).filter(models.Store.id == staff.store_id).first()
        result.append({
            "id": staff.id,
            "name": staff.name,
            "phone": staff.phone,
            "role": staff.role,
            "role_name": ROLE_NAMES.get(staff.role, staff.role),
            "store_id": staff.store_id,
            "store_name": store.name if store else None
        })
    return result


@router.post("/login", response_model=schemas.LoginResponse)
def login(request: schemas.LoginRequest, db: Session = Depends(get_db)):
    staff = db.query(models.Staff).filter(
        models.Staff.id == request.staff_id,
        models.Staff.is_active == True
    ).first()
    if not staff:
        raise HTTPException(status_code=404, detail="人员不存在或已停用")
    
    store = db.query(models.Store).filter(models.Store.id == staff.store_id).first()
    
    staff_with_store = schemas.StaffWithStore(
        id=staff.id,
        name=staff.name,
        phone=staff.phone,
        role=staff.role,
        store_id=staff.store_id,
        created_at=staff.created_at,
        is_active=staff.is_active,
        store=schemas.Store(
            id=store.id,
            name=store.name,
            address=store.address,
            phone=store.phone,
            created_at=store.created_at,
            is_active=store.is_active
        ) if store else None
    )
    
    token = str(uuid.uuid4())
    sessions[token] = {
        "staff_id": staff.id,
        "expire_at": time.time() + 86400
    }
    
    return schemas.LoginResponse(
        token=token,
        staff=staff_with_store,
        role_name=ROLE_NAMES.get(staff.role, staff.role)
    )


@router.get("/me", response_model=schemas.LoginResponse)
def get_me(current_staff: models.Staff = Depends(get_current_staff), db: Session = Depends(get_db)):
    store = db.query(models.Store).filter(models.Store.id == current_staff.store_id).first()
    
    staff_with_store = schemas.StaffWithStore(
        id=current_staff.id,
        name=current_staff.name,
        phone=current_staff.phone,
        role=current_staff.role,
        store_id=current_staff.store_id,
        created_at=current_staff.created_at,
        is_active=current_staff.is_active,
        store=schemas.Store(
            id=store.id,
            name=store.name,
            address=store.address,
            phone=store.phone,
            created_at=store.created_at,
            is_active=store.is_active
        ) if store else None
    )
    
    return schemas.LoginResponse(
        token="",
        staff=staff_with_store,
        role_name=ROLE_NAMES.get(current_staff.role, current_staff.role)
    )


@router.post("/logout")
def logout(authorization: str = Header(None)):
    if authorization:
        token = authorization.replace("Bearer ", "")
        if token in sessions:
            del sessions[token]
    return {"message": "已退出登录"}
