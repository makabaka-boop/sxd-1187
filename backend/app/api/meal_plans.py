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
    anomaly_status: Optional[str] = None,
    has_anomaly: Optional[bool] = None,
    anomaly_handling_status: Optional[str] = None,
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
    if anomaly_status:
        query = query.filter(models.MealPlan.anomaly_status == anomaly_status)
    if has_anomaly is not None:
        if has_anomaly:
            query = query.filter(models.MealPlan.anomaly_status != "none")
        else:
            query = query.filter(models.MealPlan.anomaly_status == "none")
    if anomaly_handling_status:
        if anomaly_handling_status == "pending":
            query = query.filter(
                models.MealPlan.anomaly_status.in_(["has_pending", "processing"])
            )
        elif anomaly_handling_status == "closed":
            query = query.filter(
                models.MealPlan.anomaly_status == "all_closed"
            )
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


def auto_create_anomalies_from_preparation(db: Session, plan_id: int, plan: models.MealPlan,
                                            record: schemas.PreparationRecordCreate, staff_id: int):
    anomaly_records = []

    if record.missing_ingredients and record.missing_ingredients.strip():
        severity = "high" if len(record.missing_ingredients.split(",")) >= 3 else "medium"
        anomaly = models.AnomalyRecord(
            meal_plan_id=plan_id,
            anomaly_type="missing_ingredient",
            severity=severity,
            reported_by=staff_id,
            plan_quantity=plan.quantity,
            actual_quantity=record.actual_quantity,
            missing_ingredients=record.missing_ingredients,
            anomaly_reason=f"备料过程中发现缺料: {record.missing_ingredients}",
            handling_notes=record.replacement_notes if record.replacement_notes else None,
            handling_status="processing" if record.replacement_confirmed else "pending",
            handled_at=datetime.now() if record.replacement_confirmed else None,
            handled_by=staff_id if record.replacement_confirmed else None,
            is_closed=False,
            created_at=datetime.now()
        )
        db.add(anomaly)
        anomaly_records.append(anomaly)

    if record.actual_quantity is not None and plan.quantity is not None and record.actual_quantity != plan.quantity:
        diff = abs(record.actual_quantity - plan.quantity)
        ratio = diff / plan.quantity if plan.quantity > 0 else 1
        severity = "high" if ratio >= 0.3 else "medium" if ratio >= 0.1 else "low"
        anomaly = models.AnomalyRecord(
            meal_plan_id=plan_id,
            anomaly_type="quantity_deviation",
            severity=severity,
            reported_by=staff_id,
            plan_quantity=plan.quantity,
            actual_quantity=record.actual_quantity,
            anomaly_reason=f"实做数量偏差: 计划{plan.quantity}份，实际{record.actual_quantity}份(偏差{round(ratio*100, 1)}%)",
            handling_status="processing",
            handled_at=datetime.now(),
            handled_by=staff_id,
            is_closed=False,
            created_at=datetime.now()
        )
        db.add(anomaly)
        anomaly_records.append(anomaly)

    if record.replacement_notes and record.replacement_notes.strip() and not (
        record.missing_ingredients and record.missing_ingredients.strip()
    ):
        anomaly = models.AnomalyRecord(
            meal_plan_id=plan_id,
            anomaly_type="ingredient_replacement",
            severity="medium",
            reported_by=staff_id,
            plan_quantity=plan.quantity,
            actual_quantity=record.actual_quantity,
            anomaly_reason=f"食材替换: {record.replacement_notes}",
            handling_notes=record.replacement_notes,
            handling_status="processing" if record.replacement_confirmed else "pending",
            handled_at=datetime.now() if record.replacement_confirmed else None,
            handled_by=staff_id if record.replacement_confirmed else None,
            is_closed=False,
            created_at=datetime.now()
        )
        db.add(anomaly)
        anomaly_records.append(anomaly)

    return anomaly_records


def update_plan_anomaly_status(db: Session, meal_plan_id: int):
    records = db.query(models.AnomalyRecord).filter(
        models.AnomalyRecord.meal_plan_id == meal_plan_id
    ).all()

    plan = db.query(models.MealPlan).filter(models.MealPlan.id == meal_plan_id).first()
    if not plan:
        return

    if not records:
        plan.anomaly_status = "none"
    else:
        all_closed = all(r.is_closed for r in records)
        has_pending = any(r.handling_status == "pending" for r in records)
        if all_closed:
            plan.anomaly_status = "all_closed"
        elif has_pending:
            plan.anomaly_status = "has_pending"
        else:
            plan.anomaly_status = "processing"
    db.commit()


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
    record_data.pop("preparer_id", None)
    db_record = models.PreparationRecord(**record_data)
    db.add(db_record)
    
    anomaly_records = auto_create_anomalies_from_preparation(
        db, plan_id, db_plan, record, current_staff.id
    )
    
    if record.missing_ingredients and not record.replacement_confirmed:
        db_plan.status = "replenishment"
    else:
        db_plan.status = "reviewing"
    
    db_plan.prepared_at = datetime.now()
    db.commit()
    db.refresh(db_plan)

    update_plan_anomaly_status(db, plan_id)
    
    return {
        "message": "备料已完成",
        "status": db_plan.status,
        "record_id": db_record.id,
        "anomaly_count": len(anomaly_records),
        "anomaly_ids": [a.id for a in anomaly_records]
    }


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
    review_data.pop("reviewer_id", None)
    db_review = models.ReviewRecord(**review_data)
    db.add(db_review)

    anomaly_ids_closed = []
    anomaly_ids_created = []
    
    if review.is_approved:
        db_plan.status = "ready"

        existing_anomalies = db.query(models.AnomalyRecord).filter(
            models.AnomalyRecord.meal_plan_id == plan_id,
            models.AnomalyRecord.is_closed == False
        ).all()

        for anomaly in existing_anomalies:
            if anomaly.handling_status in ["processing", "pending"]:
                anomaly.is_closed = True
                anomaly.handling_status = "closed"
                anomaly.closed_by = current_staff.id
                anomaly.closed_at = datetime.now()
                if not anomaly.review_verdict:
                    anomaly.review_verdict = "复核通过，异常处理有效，确认归档"
                anomaly.final_quantity = review.final_quantity
                anomaly_ids_closed.append(anomaly.id)
    else:
        db_plan.status = "replenishment"

        if review.issues_found and review.issues_found.strip():
            review_anomaly = models.AnomalyRecord(
                meal_plan_id=plan_id,
                anomaly_type="review_failed",
                severity="high",
                reported_by=current_staff.id,
                plan_quantity=db_plan.quantity,
                final_quantity=review.final_quantity,
                anomaly_reason=f"复核不通过: {review.issues_found}",
                review_verdict=review.issues_found,
                handling_status="pending",
                is_closed=False,
                created_at=datetime.now()
            )
            db.add(review_anomaly)
            anomaly_ids_created.append(review_anomaly.id)
    
    db_plan.reviewed_at = datetime.now()
    db.commit()
    db.refresh(db_plan)

    update_plan_anomaly_status(db, plan_id)
    
    return {
        "message": "复核完成",
        "status": db_plan.status,
        "review_id": db_review.id,
        "anomalies_closed": anomaly_ids_closed,
        "anomalies_created": anomaly_ids_created
    }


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
