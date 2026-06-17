from fastapi import APIRouter, Depends, HTTPException, Query, Header
from sqlalchemy.orm import Session
from sqlalchemy import or_, and_
from typing import List, Optional
from datetime import date, datetime
from ..database import get_db
from ..models import models
from ..schemas import schemas
from .auth import get_current_staff, get_admin_staff

router = APIRouter(prefix="/meal-plans", tags=["备餐计划管理"])

STATUS_MAP = {
    "pending": "待备料",
    "preparing": "备料中",
    "reviewing": "待复核",
    "replenishment": "需补配",
    "ready": "可出品",
    "completed": "已结束"
}

PREPARER_STATUSES = ["pending", "preparing", "replenishment"]
REVIEWER_STATUSES = ["reviewing", "replenishment", "ready", "completed"]


def check_store_permission(plan_store_id: int, current_staff: models.Staff):
    if current_staff.role != "admin" and plan_store_id != current_staff.store_id:
        raise HTTPException(status_code=403, detail="无权操作其他门店的任务")


@router.get("/", response_model=List[schemas.MealPlan])
def get_meal_plans(
    store_id: Optional[int] = None,
    meal_id: Optional[int] = None,
    time_slot_id: Optional[int] = None,
    preparer_id: Optional[int] = None,
    reviewer_id: Optional[int] = None,
    status: Optional[str] = None,
    statuses: Optional[str] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    my_preparation: bool = False,
    my_review: bool = False,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_staff: models.Staff = Depends(get_current_staff)
):
    query = db.query(models.MealPlan).filter(models.MealPlan.is_valid == True)
    
    if current_staff.role != "admin":
        query = query.filter(models.MealPlan.store_id == current_staff.store_id)
    else:
        if store_id:
            query = query.filter(models.MealPlan.store_id == store_id)
    
    if current_staff.role == "preparer":
        if statuses:
            status_list = [s.strip() for s in statuses.split(',') if s.strip()]
            if status_list:
                allowed = [s for s in status_list if s in PREPARER_STATUSES]
                if allowed:
                    query = query.filter(models.MealPlan.status.in_(allowed))
                else:
                    query = query.filter(models.MealPlan.status.in_(PREPARER_STATUSES))
        else:
            query = query.filter(models.MealPlan.status.in_(PREPARER_STATUSES))
    elif current_staff.role == "reviewer":
        if statuses:
            status_list = [s.strip() for s in statuses.split(',') if s.strip()]
            if status_list:
                allowed = [s for s in status_list if s in REVIEWER_STATUSES]
                if allowed:
                    query = query.filter(models.MealPlan.status.in_(allowed))
                else:
                    query = query.filter(models.MealPlan.status.in_(REVIEWER_STATUSES))
        else:
            query = query.filter(models.MealPlan.status.in_(REVIEWER_STATUSES))
    else:
        if statuses:
            status_list = [s.strip() for s in statuses.split(',') if s.strip()]
            if status_list:
                query = query.filter(models.MealPlan.status.in_(status_list))
    
    if my_preparation and current_staff.role in ["preparer", "admin"]:
        query = query.filter(models.MealPlan.preparer_id == current_staff.id)
    elif my_review and current_staff.role in ["reviewer", "admin"]:
        query = query.filter(
            or_(
                models.MealPlan.reviewer_id == current_staff.id,
                and_(
                    models.MealPlan.status.in_(["reviewing", "ready"]),
                    models.MealPlan.reviewer_id.is_(None)
                )
            )
        )
    
    if meal_id:
        query = query.filter(models.MealPlan.meal_id == meal_id)
    if time_slot_id:
        query = query.filter(models.MealPlan.time_slot_id == time_slot_id)
    if preparer_id and current_staff.role == "admin":
        query = query.filter(models.MealPlan.preparer_id == preparer_id)
    if reviewer_id and current_staff.role == "admin":
        query = query.filter(models.MealPlan.reviewer_id == reviewer_id)
    if status:
        query = query.filter(models.MealPlan.status == status)
    if start_date:
        query = query.filter(models.MealPlan.plan_date >= start_date)
    if end_date:
        query = query.filter(models.MealPlan.plan_date <= end_date)
    
    plans = query.order_by(models.MealPlan.plan_date.desc(), models.MealPlan.created_at.desc())\
                 .offset(skip).limit(limit).all()
    return plans


@router.get("/{plan_id}", response_model=schemas.MealPlan)
def get_meal_plan(
    plan_id: int,
    db: Session = Depends(get_db),
    current_staff: models.Staff = Depends(get_current_staff)
):
    plan = db.query(models.MealPlan).filter(
        models.MealPlan.id == plan_id,
        models.MealPlan.is_valid == True
    ).first()
    if plan is None:
        raise HTTPException(status_code=404, detail="备餐计划不存在")
    check_store_permission(plan.store_id, current_staff)
    return plan


@router.post("/", response_model=schemas.MealPlan)
def create_meal_plan(
    plan: schemas.MealPlanCreate,
    db: Session = Depends(get_db),
    admin: models.Staff = Depends(get_admin_staff)
):
    store = db.query(models.Store).filter(models.Store.id == plan.store_id).first()
    if not store or not store.is_active:
        raise HTTPException(status_code=400, detail="所选门店不存在或已停用")
    
    meal = db.query(models.Meal).filter(models.Meal.id == plan.meal_id).first()
    if not meal or not meal.is_active:
        raise HTTPException(status_code=400, detail="所选餐品不存在或已停用")
    
    slot = db.query(models.TimeSlot).filter(models.TimeSlot.id == plan.time_slot_id).first()
    if not slot or not slot.is_active:
        raise HTTPException(status_code=400, detail="所选时段不存在或已停用")
    
    if plan.preparer_id:
        preparer = db.query(models.Staff).filter(models.Staff.id == plan.preparer_id).first()
        if not preparer or not preparer.is_active:
            raise HTTPException(status_code=400, detail="所选备餐人员不存在或已停用")
    
    existing = db.query(models.MealPlan).filter(
        models.MealPlan.store_id == plan.store_id,
        models.MealPlan.meal_id == plan.meal_id,
        models.MealPlan.time_slot_id == plan.time_slot_id,
        models.MealPlan.plan_date == plan.plan_date,
        models.MealPlan.is_valid == True
    ).first()
    
    if existing:
        raise HTTPException(
            status_code=400,
            detail="同一门店同一时段同一餐品已有有效计划，请勿重复生成"
        )
    
    db_plan = models.MealPlan(
        **plan.model_dump(),
        status="pending"
    )
    db.add(db_plan)
    db.commit()
    db.refresh(db_plan)
    return db_plan


@router.put("/{plan_id}", response_model=schemas.MealPlan)
def update_meal_plan(
    plan_id: int,
    plan_update: schemas.MealPlanUpdate,
    db: Session = Depends(get_db),
    admin: models.Staff = Depends(get_admin_staff)
):
    db_plan = db.query(models.MealPlan).filter(
        models.MealPlan.id == plan_id,
        models.MealPlan.is_valid == True
    ).first()
    
    if db_plan is None:
        raise HTTPException(status_code=404, detail="备餐计划不存在")
    
    update_data = plan_update.model_dump(exclude_unset=True)
    
    if "preparer_id" in update_data and update_data["preparer_id"] is not None:
        preparer = db.query(models.Staff).filter(models.Staff.id == update_data["preparer_id"]).first()
        if not preparer or not preparer.is_active:
            raise HTTPException(status_code=400, detail="所选备餐人员不存在或已停用")
    
    if "reviewer_id" in update_data and update_data["reviewer_id"] is not None:
        reviewer = db.query(models.Staff).filter(models.Staff.id == update_data["reviewer_id"]).first()
        if not reviewer or not reviewer.is_active:
            raise HTTPException(status_code=400, detail="所选复核人员不存在或已停用")
    
    for key, value in update_data.items():
        setattr(db_plan, key, value)
    
    db.commit()
    db.refresh(db_plan)
    return db_plan


@router.post("/{plan_id}/start-prepare")
def start_preparation(
    plan_id: int,
    db: Session = Depends(get_db),
    current_staff: models.Staff = Depends(get_current_staff)
):
    db_plan = db.query(models.MealPlan).filter(
        models.MealPlan.id == plan_id,
        models.MealPlan.is_valid == True
    ).first()
    
    if db_plan is None:
        raise HTTPException(status_code=404, detail="备餐计划不存在")
    
    if db_plan.status not in ["pending", "replenishment"]:
        raise HTTPException(status_code=400, detail="当前状态不允许开始备料")
    
    check_store_permission(db_plan.store_id, current_staff)
    
    if current_staff.role not in ["preparer", "admin"]:
        raise HTTPException(status_code=403, detail="只有备餐人员或管理员可以开始备料")
    
    if db_plan.preparer_id is not None and db_plan.preparer_id != current_staff.id and current_staff.role != "admin":
        raise HTTPException(status_code=403, detail="该任务已分配给其他备餐人员")
    
    db_plan.preparer_id = current_staff.id
    db_plan.status = "preparing"
    db.commit()
    db.refresh(db_plan)
    return {"message": "已开始备料", "status": db_plan.status}


@router.post("/{plan_id}/finish-prepare")
def finish_preparation(
    plan_id: int,
    record: schemas.PreparationRecordCreate,
    db: Session = Depends(get_db),
    current_staff: models.Staff = Depends(get_current_staff)
):
    db_plan = db.query(models.MealPlan).filter(
        models.MealPlan.id == plan_id,
        models.MealPlan.is_valid == True
    ).first()
    
    if db_plan is None:
        raise HTTPException(status_code=404, detail="备餐计划不存在")
    
    if db_plan.status != "preparing":
        raise HTTPException(status_code=400, detail="当前状态不允许完成备料")
    
    check_store_permission(db_plan.store_id, current_staff)
    
    if current_staff.role not in ["preparer", "admin"]:
        raise HTTPException(status_code=403, detail="只有备餐人员或管理员可以完成备料")
    
    if db_plan.preparer_id is not None and db_plan.preparer_id != current_staff.id and current_staff.role != "admin":
        raise HTTPException(status_code=403, detail="该任务由其他备餐人员负责，您无法完成")
    
    record_data = record.model_dump()
    record_data["meal_plan_id"] = plan_id
    record_data["preparer_id"] = current_staff.id
    db_record = models.PreparationRecord(**record_data)
    db.add(db_record)
    
    if record.missing_ingredients and not record.replacement_confirmed:
        db_plan.status = "replenishment"
    else:
        db_plan.status = "reviewing"
    
    db_plan.prepared_at = datetime.now()
    db.commit()
    db.refresh(db_plan)
    
    return {"message": "备料已完成", "status": db_plan.status, "record_id": db_record.id}


@router.post("/{plan_id}/confirm-replacement")
def confirm_replacement(
    plan_id: int,
    db: Session = Depends(get_db),
    current_staff: models.Staff = Depends(get_current_staff)
):
    db_plan = db.query(models.MealPlan).filter(
        models.MealPlan.id == plan_id,
        models.MealPlan.is_valid == True
    ).first()
    
    if db_plan is None:
        raise HTTPException(status_code=404, detail="备餐计划不存在")
    
    if db_plan.status != "replenishment":
        raise HTTPException(status_code=400, detail="当前状态无需确认替代处理")
    
    check_store_permission(db_plan.store_id, current_staff)
    
    if current_staff.role not in ["preparer", "admin"]:
        raise HTTPException(status_code=403, detail="只有备餐人员或管理员可以确认替代处理")
    
    if db_plan.preparer_id is not None and db_plan.preparer_id != current_staff.id and current_staff.role != "admin":
        raise HTTPException(status_code=403, detail="该任务由其他备餐人员负责，您无法操作")
    
    latest_record = db.query(models.PreparationRecord).filter(
        models.PreparationRecord.meal_plan_id == plan_id
    ).order_by(models.PreparationRecord.created_at.desc()).first()
    
    if latest_record:
        latest_record.replacement_confirmed = True
    
    db_plan.status = "reviewing"
    db.commit()
    db.refresh(db_plan)
    
    return {"message": "替代处理已确认", "status": db_plan.status}


@router.post("/{plan_id}/review")
def review_plan(
    plan_id: int,
    review: schemas.ReviewRecordCreate,
    db: Session = Depends(get_db),
    current_staff: models.Staff = Depends(get_current_staff)
):
    db_plan = db.query(models.MealPlan).filter(
        models.MealPlan.id == plan_id,
        models.MealPlan.is_valid == True
    ).first()
    
    if db_plan is None:
        raise HTTPException(status_code=404, detail="备餐计划不存在")
    
    if db_plan.status != "reviewing":
        raise HTTPException(status_code=400, detail="当前状态不允许复核")
    
    check_store_permission(db_plan.store_id, current_staff)
    
    if current_staff.role not in ["reviewer", "admin"]:
        raise HTTPException(status_code=403, detail="只有复核人员或管理员可以复核")
    
    if db_plan.reviewer_id is not None and db_plan.reviewer_id != current_staff.id and current_staff.role != "admin":
        raise HTTPException(status_code=403, detail="该任务已分配给其他复核人员")
    
    db_plan.reviewer_id = current_staff.id
    
    review_data = review.model_dump()
    review_data["meal_plan_id"] = plan_id
    review_data["reviewer_id"] = current_staff.id
    db_review = models.ReviewRecord(**review_data)
    db.add(db_review)
    
    if review.is_approved:
        db_plan.status = "ready"
    else:
        db_plan.status = "replenishment"
    
    db_plan.reviewed_at = datetime.now()
    db.commit()
    db.refresh(db_plan)
    
    return {"message": "复核完成", "status": db_plan.status, "review_id": db_review.id}


@router.post("/{plan_id}/complete")
def complete_plan(
    plan_id: int,
    db: Session = Depends(get_db),
    current_staff: models.Staff = Depends(get_current_staff)
):
    db_plan = db.query(models.MealPlan).filter(
        models.MealPlan.id == plan_id,
        models.MealPlan.is_valid == True
    ).first()
    
    if db_plan is None:
        raise HTTPException(status_code=404, detail="备餐计划不存在")
    
    if db_plan.status != "ready":
        raise HTTPException(status_code=400, detail="当前状态不允许结束")
    
    check_store_permission(db_plan.store_id, current_staff)
    
    if current_staff.role not in ["reviewer", "admin"]:
        raise HTTPException(status_code=403, detail="只有复核人员或管理员可以结束任务")
    
    if db_plan.reviewer_id is not None and db_plan.reviewer_id != current_staff.id and current_staff.role != "admin":
        raise HTTPException(status_code=403, detail="该任务由其他复核人员负责，您无法操作")
    
    db_plan.status = "completed"
    db.commit()
    db.refresh(db_plan)
    
    return {"message": "计划已结束", "status": db_plan.status}


@router.delete("/{plan_id}")
def delete_meal_plan(
    plan_id: int,
    db: Session = Depends(get_db),
    admin: models.Staff = Depends(get_admin_staff)
):
    db_plan = db.query(models.MealPlan).filter(
        models.MealPlan.id == plan_id,
        models.MealPlan.is_valid == True
    ).first()
    
    if db_plan is None:
        raise HTTPException(status_code=404, detail="备餐计划不存在")
    
    db_plan.is_valid = False
    db.commit()
    return {"message": "备餐计划已作废"}
