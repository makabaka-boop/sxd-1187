from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import or_, and_
from typing import List, Optional
from datetime import date, datetime
from ..database import get_db
from ..models import models
from ..schemas import schemas
from .auth import get_current_staff, get_admin_staff

router = APIRouter(prefix="/anomaly-records", tags=["异常记录管理"])

ANOMALY_TYPES = {
    "missing_ingredient": "缺料异常",
    "quantity_deviation": "实做数量偏差",
    "ingredient_replacement": "替换食材",
    "review_failed": "复核不通过"
}

HANDLING_STATUS_MAP = {
    "pending": "待处理",
    "processing": "处理中",
    "closed": "已关闭"
}

SEVERITY_MAP = {
    "low": "低",
    "medium": "中",
    "high": "高"
}


def check_store_permission(plan_store_id: int, current_staff: models.Staff):
    if current_staff.role != "admin" and plan_store_id != current_staff.store_id:
        raise HTTPException(status_code=403, detail="无权操作其他门店的异常记录")


def update_meal_plan_anomaly_status(db: Session, meal_plan_id: int):
    records = db.query(models.AnomalyRecord).filter(
        models.AnomalyRecord.meal_plan_id == meal_plan_id
    ).all()

    plan = db.query(models.MealPlan).filter(
        models.MealPlan.id == meal_plan_id
    ).first()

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


@router.get("/", response_model=List[schemas.AnomalyRecord])
def get_anomaly_records(
    meal_plan_id: Optional[int] = None,
    store_id: Optional[int] = None,
    meal_id: Optional[int] = None,
    time_slot_id: Optional[int] = None,
    anomaly_type: Optional[str] = None,
    anomaly_types: Optional[str] = None,
    handling_status: Optional[str] = None,
    severity: Optional[str] = None,
    ingredient_package_id: Optional[int] = None,
    reported_by: Optional[int] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_staff: models.Staff = Depends(get_current_staff)
):
    query = db.query(models.AnomalyRecord).join(models.MealPlan)

    if current_staff.role != "admin":
        query = query.filter(models.MealPlan.store_id == current_staff.store_id)
    else:
        if store_id:
            query = query.filter(models.MealPlan.store_id == store_id)

    if meal_plan_id:
        query = query.filter(models.AnomalyRecord.meal_plan_id == meal_plan_id)
    if meal_id:
        query = query.filter(models.MealPlan.meal_id == meal_id)
    if time_slot_id:
        query = query.filter(models.MealPlan.time_slot_id == time_slot_id)
    if anomaly_type:
        query = query.filter(models.AnomalyRecord.anomaly_type == anomaly_type)
    if anomaly_types:
        type_list = [t.strip() for t in anomaly_types.split(',') if t.strip()]
        if type_list:
            query = query.filter(models.AnomalyRecord.anomaly_type.in_(type_list))
    if handling_status:
        query = query.filter(models.AnomalyRecord.handling_status == handling_status)
    if severity:
        query = query.filter(models.AnomalyRecord.severity == severity)
    if ingredient_package_id:
        query = query.filter(models.AnomalyRecord.ingredient_package_id == ingredient_package_id)
    if reported_by:
        query = query.filter(models.AnomalyRecord.reported_by == reported_by)
    if start_date:
        query = query.filter(models.MealPlan.plan_date >= start_date)
    if end_date:
        query = query.filter(models.MealPlan.plan_date <= end_date)

    records = query.order_by(models.AnomalyRecord.created_at.desc())\
                   .offset(skip).limit(limit).all()
    return records


@router.get("/{record_id}", response_model=schemas.AnomalyRecord)
def get_anomaly_record(
    record_id: int,
    db: Session = Depends(get_db),
    current_staff: models.Staff = Depends(get_current_staff)
):
    record = db.query(models.AnomalyRecord).filter(
        models.AnomalyRecord.id == record_id
    ).first()
    if record is None:
        raise HTTPException(status_code=404, detail="异常记录不存在")

    if record.meal_plan:
        check_store_permission(record.meal_plan.store_id, current_staff)
    return record


@router.post("/", response_model=schemas.AnomalyRecord)
def create_anomaly_record(
    record: schemas.AnomalyRecordCreate,
    db: Session = Depends(get_db),
    current_staff: models.Staff = Depends(get_current_staff)
):
    plan = db.query(models.MealPlan).filter(
        models.MealPlan.id == record.meal_plan_id,
        models.MealPlan.is_valid == True
    ).first()
    if plan is None:
        raise HTTPException(status_code=400, detail="关联的备餐计划不存在")

    check_store_permission(plan.store_id, current_staff)

    record_data = record.model_dump()
    record_data["reported_by"] = current_staff.id

    if plan.quantity is not None and record_data.get("plan_quantity") is None:
        record_data["plan_quantity"] = plan.quantity

    db_record = models.AnomalyRecord(**record_data)
    db.add(db_record)
    db.commit()
    db.refresh(db_record)

    update_meal_plan_anomaly_status(db, record.meal_plan_id)
    return db_record


@router.put("/{record_id}/handle", response_model=schemas.AnomalyRecord)
def handle_anomaly(
    record_id: int,
    handle_data: schemas.AnomalyRecordHandle,
    db: Session = Depends(get_db),
    current_staff: models.Staff = Depends(get_current_staff)
):
    record = db.query(models.AnomalyRecord).filter(
        models.AnomalyRecord.id == record_id
    ).first()
    if record is None:
        raise HTTPException(status_code=404, detail="异常记录不存在")

    if record.is_closed:
        raise HTTPException(status_code=400, detail="异常已关闭，无法再处理")

    if record.meal_plan:
        check_store_permission(record.meal_plan.store_id, current_staff)

    if current_staff.role not in ["preparer", "admin"]:
        raise HTTPException(status_code=403, detail="只有备餐人员或管理员可以处理异常")

    record.handling_notes = handle_data.handling_notes
    record.handling_status = handle_data.handling_status
    record.handled_by = current_staff.id
    record.handled_at = datetime.now()

    db.commit()
    db.refresh(record)

    update_meal_plan_anomaly_status(db, record.meal_plan_id)
    return record


@router.put("/{record_id}/close", response_model=schemas.AnomalyRecord)
def close_anomaly(
    record_id: int,
    close_data: schemas.AnomalyRecordClose,
    db: Session = Depends(get_db),
    current_staff: models.Staff = Depends(get_current_staff)
):
    record = db.query(models.AnomalyRecord).filter(
        models.AnomalyRecord.id == record_id
    ).first()
    if record is None:
        raise HTTPException(status_code=404, detail="异常记录不存在")

    if record.is_closed:
        raise HTTPException(status_code=400, detail="异常已关闭")

    if record.meal_plan:
        check_store_permission(record.meal_plan.store_id, current_staff)

    if current_staff.role not in ["reviewer", "admin"]:
        raise HTTPException(status_code=403, detail="只有复核人员或管理员可以关闭异常")

    record.review_verdict = close_data.review_verdict
    record.handling_status = close_data.handling_status
    record.is_closed = True
    record.closed_by = current_staff.id
    record.closed_at = datetime.now()

    db.commit()
    db.refresh(record)

    update_meal_plan_anomaly_status(db, record.meal_plan_id)
    return record


@router.get("/meal/{meal_id}", response_model=List[schemas.AnomalyRecord])
def get_anomalies_by_meal(
    meal_id: int,
    db: Session = Depends(get_db),
    current_staff: models.Staff = Depends(get_current_staff),
    skip: int = 0,
    limit: int = 100
):
    meal = db.query(models.Meal).filter(models.Meal.id == meal_id).first()
    if meal is None:
        raise HTTPException(status_code=404, detail="餐品不存在")

    query = db.query(models.AnomalyRecord).join(models.MealPlan).filter(
        models.MealPlan.meal_id == meal_id,
        models.MealPlan.is_valid == True
    )

    if current_staff.role != "admin":
        query = query.filter(models.MealPlan.store_id == current_staff.store_id)

    records = query.order_by(models.AnomalyRecord.created_at.desc())\
                   .offset(skip).limit(limit).all()
    return records


@router.get("/ingredient-package/{package_id}", response_model=List[schemas.AnomalyRecord])
def get_anomalies_by_ingredient_package(
    package_id: int,
    db: Session = Depends(get_db),
    current_staff: models.Staff = Depends(get_current_staff),
    skip: int = 0,
    limit: int = 100
):
    package = db.query(models.IngredientPackage).filter(
        models.IngredientPackage.id == package_id
    ).first()
    if package is None:
        raise HTTPException(status_code=404, detail="配料包不存在")

    query = db.query(models.AnomalyRecord).join(models.MealPlan).filter(
        models.AnomalyRecord.ingredient_package_id == package_id,
        models.MealPlan.is_valid == True
    )

    if current_staff.role != "admin":
        query = query.filter(models.MealPlan.store_id == current_staff.store_id)

    records = query.order_by(models.AnomalyRecord.created_at.desc())\
                   .offset(skip).limit(limit).all()
    return records


@router.get("/stats/summary")
def get_anomaly_stats_summary(
    db: Session = Depends(get_db),
    current_staff: models.Staff = Depends(get_current_staff)
):
    today = date.today()
    start_date = today

    query = db.query(models.AnomalyRecord).join(models.MealPlan).filter(
        models.MealPlan.plan_date >= start_date,
        models.MealPlan.is_valid == True
    )

    if current_staff.role != "admin":
        query = query.filter(models.MealPlan.store_id == current_staff.store_id)

    today_records = query.all()

    total_count = len(today_records)
    pending_count = sum(1 for r in today_records if r.handling_status == "pending")
    processing_count = sum(1 for r in today_records if r.handling_status == "processing")
    closed_count = sum(1 for r in today_records if r.is_closed)

    return {
        "today_total": total_count,
        "today_pending": pending_count,
        "today_processing": processing_count,
        "today_closed": closed_count
    }


@router.get("/stats/meal-distribution", response_model=List[schemas.AnomalyMealDistribution])
def get_anomaly_meal_distribution(
    days: int = 7,
    db: Session = Depends(get_db),
    current_staff: models.Staff = Depends(get_current_staff)
):
    from datetime import timedelta
    from collections import Counter

    today = date.today()
    start_date = today - timedelta(days=days)

    query = db.query(models.AnomalyRecord).join(models.MealPlan).filter(
        models.MealPlan.plan_date >= start_date,
        models.MealPlan.is_valid == True
    )

    if current_staff.role != "admin":
        query = query.filter(models.MealPlan.store_id == current_staff.store_id)

    records = query.all()

    meal_counter = Counter()
    meal_name_map = {}
    for record in records:
        if record.meal_plan and record.meal_plan.meal:
            meal_id = record.meal_plan.meal.id
            meal_counter[meal_id] += 1
            meal_name_map[meal_id] = record.meal_plan.meal.name

    result = [
        {"meal_id": meal_id, "meal_name": meal_name_map[meal_id], "count": count}
        for meal_id, count in meal_counter.most_common(10)
    ]

    return result


@router.get("/stats/type-distribution", response_model=List[schemas.AnomalyTypeDistribution])
def get_anomaly_type_distribution(
    days: int = 7,
    db: Session = Depends(get_db),
    current_staff: models.Staff = Depends(get_current_staff)
):
    from datetime import timedelta
    from collections import Counter

    today = date.today()
    start_date = today - timedelta(days=days)

    query = db.query(models.AnomalyRecord).join(models.MealPlan).filter(
        models.MealPlan.plan_date >= start_date,
        models.MealPlan.is_valid == True
    )

    if current_staff.role != "admin":
        query = query.filter(models.MealPlan.store_id == current_staff.store_id)

    records = query.all()

    type_counter = Counter()
    for record in records:
        type_counter[record.anomaly_type] += 1

    result = [
        {"anomaly_type": ANOMALY_TYPES.get(at, at), "count": count}
        for at, count in type_counter.most_common()
    ]

    return result
