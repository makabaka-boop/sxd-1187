from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import date, datetime
from ..database import get_db
from ..models import models
from ..schemas import schemas

router = APIRouter(prefix="/meal-plans", tags=["备餐计划管理"])

STATUS_MAP = {
    "pending": "待备料",
    "preparing": "备料中",
    "reviewing": "待复核",
    "replenishment": "需补配",
    "ready": "可出品",
    "completed": "已结束"
}


@router.get("/", response_model=List[schemas.MealPlan])
def get_meal_plans(
    store_id: Optional[int] = None,
    meal_id: Optional[int] = None,
    time_slot_id: Optional[int] = None,
    preparer_id: Optional[int] = None,
    status: Optional[str] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    query = db.query(models.MealPlan).filter(models.MealPlan.is_valid == True)
    
    if store_id:
        query = query.filter(models.MealPlan.store_id == store_id)
    if meal_id:
        query = query.filter(models.MealPlan.meal_id == meal_id)
    if time_slot_id:
        query = query.filter(models.MealPlan.time_slot_id == time_slot_id)
    if preparer_id:
        query = query.filter(models.MealPlan.preparer_id == preparer_id)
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
def get_meal_plan(plan_id: int, db: Session = Depends(get_db)):
    plan = db.query(models.MealPlan).filter(
        models.MealPlan.id == plan_id,
        models.MealPlan.is_valid == True
    ).first()
    if plan is None:
        raise HTTPException(status_code=404, detail="备餐计划不存在")
    return plan


@router.post("/", response_model=schemas.MealPlan)
def create_meal_plan(plan: schemas.MealPlanCreate, db: Session = Depends(get_db)):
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
def update_meal_plan(plan_id: int, plan_update: schemas.MealPlanUpdate, db: Session = Depends(get_db)):
    db_plan = db.query(models.MealPlan).filter(
        models.MealPlan.id == plan_id,
        models.MealPlan.is_valid == True
    ).first()
    
    if db_plan is None:
        raise HTTPException(status_code=404, detail="备餐计划不存在")
    
    update_data = plan_update.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_plan, key, value)
    
    db.commit()
    db.refresh(db_plan)
    return db_plan


@router.post("/{plan_id}/start-prepare")
def start_preparation(plan_id: int, db: Session = Depends(get_db)):
    db_plan = db.query(models.MealPlan).filter(
        models.MealPlan.id == plan_id,
        models.MealPlan.is_valid == True
    ).first()
    
    if db_plan is None:
        raise HTTPException(status_code=404, detail="备餐计划不存在")
    
    if db_plan.status not in ["pending", "replenishment"]:
        raise HTTPException(status_code=400, detail="当前状态不允许开始备料")
    
    db_plan.status = "preparing"
    db.commit()
    db.refresh(db_plan)
    return {"message": "已开始备料", "status": db_plan.status}


@router.post("/{plan_id}/finish-prepare")
def finish_preparation(
    plan_id: int,
    record: schemas.PreparationRecordCreate,
    db: Session = Depends(get_db)
):
    db_plan = db.query(models.MealPlan).filter(
        models.MealPlan.id == plan_id,
        models.MealPlan.is_valid == True
    ).first()
    
    if db_plan is None:
        raise HTTPException(status_code=404, detail="备餐计划不存在")
    
    if db_plan.status != "preparing":
        raise HTTPException(status_code=400, detail="当前状态不允许完成备料")
    
    db_record = models.PreparationRecord(**record.model_dump())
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
def confirm_replacement(plan_id: int, db: Session = Depends(get_db)):
    db_plan = db.query(models.MealPlan).filter(
        models.MealPlan.id == plan_id,
        models.MealPlan.is_valid == True
    ).first()
    
    if db_plan is None:
        raise HTTPException(status_code=404, detail="备餐计划不存在")
    
    if db_plan.status != "replenishment":
        raise HTTPException(status_code=400, detail="当前状态无需确认替代处理")
    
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
    db: Session = Depends(get_db)
):
    db_plan = db.query(models.MealPlan).filter(
        models.MealPlan.id == plan_id,
        models.MealPlan.is_valid == True
    ).first()
    
    if db_plan is None:
        raise HTTPException(status_code=404, detail="备餐计划不存在")
    
    if db_plan.status != "reviewing":
        raise HTTPException(status_code=400, detail="当前状态不允许复核")
    
    db_review = models.ReviewRecord(**review.model_dump())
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
def complete_plan(plan_id: int, db: Session = Depends(get_db)):
    db_plan = db.query(models.MealPlan).filter(
        models.MealPlan.id == plan_id,
        models.MealPlan.is_valid == True
    ).first()
    
    if db_plan is None:
        raise HTTPException(status_code=404, detail="备餐计划不存在")
    
    if db_plan.status != "ready":
        raise HTTPException(status_code=400, detail="当前状态不允许结束")
    
    db_plan.status = "completed"
    db.commit()
    db.refresh(db_plan)
    
    return {"message": "计划已结束", "status": db_plan.status}


@router.delete("/{plan_id}")
def delete_meal_plan(plan_id: int, db: Session = Depends(get_db)):
    db_plan = db.query(models.MealPlan).filter(
        models.MealPlan.id == plan_id,
        models.MealPlan.is_valid == True
    ).first()
    
    if db_plan is None:
        raise HTTPException(status_code=404, detail="备餐计划不存在")
    
    db_plan.is_valid = False
    db.commit()
    return {"message": "备餐计划已作废"}
