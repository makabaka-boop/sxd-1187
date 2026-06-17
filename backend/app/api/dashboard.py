from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import List
from datetime import date, datetime, timedelta
from collections import Counter
from ..database import get_db
from ..models import models
from ..schemas import schemas

router = APIRouter(prefix="/dashboard", tags=["数据看板"])


@router.get("/stats", response_model=schemas.DashboardStats)
def get_dashboard_stats(db: Session = Depends(get_db)):
    today = date.today()
    
    today_plans = db.query(models.MealPlan).filter(
        models.MealPlan.plan_date == today,
        models.MealPlan.is_valid == True
    ).all()
    
    today_pending = sum(1 for p in today_plans if p.status == "pending")
    today_preparing = sum(1 for p in today_plans if p.status == "preparing")
    today_reviewing = sum(1 for p in today_plans if p.status in ["reviewing", "replenishment"])
    today_completed = sum(1 for p in today_plans if p.status in ["ready", "completed"])
    
    total_today = len(today_plans)
    completion_rate = (today_completed / total_today * 100) if total_today > 0 else 0
    
    missing_records = db.query(models.PreparationRecord).filter(
        models.PreparationRecord.missing_ingredients.isnot(None),
        models.PreparationRecord.missing_ingredients != ""
    ).all()
    missing_ingredient_count = len(missing_records)

    start_date = today - timedelta(days=30)
    all_anomalies = db.query(models.AnomalyRecord).join(models.MealPlan).filter(
        models.MealPlan.plan_date >= start_date,
        models.MealPlan.is_valid == True
    ).all()
    anomaly_count = len(all_anomalies)
    pending_anomaly_count = sum(1 for a in all_anomalies if a.handling_status == "pending")
    closed_anomaly_count = sum(1 for a in all_anomalies if a.is_closed)
    
    return {
        "today_pending": today_pending,
        "today_preparing": today_preparing,
        "today_reviewing": today_reviewing,
        "today_completed": today_completed,
        "total_plans": total_today,
        "completion_rate": round(completion_rate, 2),
        "missing_ingredient_count": missing_ingredient_count,
        "anomaly_count": anomaly_count,
        "pending_anomaly_count": pending_anomaly_count,
        "closed_anomaly_count": closed_anomaly_count
    }


@router.get("/missing-distribution", response_model=List[schemas.MissingDistribution])
def get_missing_distribution(db: Session = Depends(get_db)):
    today = date.today()
    start_date = today - timedelta(days=7)
    
    records = db.query(models.PreparationRecord).filter(
        models.PreparationRecord.created_at >= start_date,
        models.PreparationRecord.missing_ingredients.isnot(None),
        models.PreparationRecord.missing_ingredients != ""
    ).all()
    
    ingredient_counter = Counter()
    for record in records:
        ingredients = [i.strip() for i in record.missing_ingredients.split(",") if i.strip()]
        ingredient_counter.update(ingredients)
    
    result = [
        {"ingredient": ing, "count": count}
        for ing, count in ingredient_counter.most_common(10)
    ]
    
    return result


@router.get("/timeslot-pressure", response_model=List[schemas.TimeSlotPressure])
def get_timeslot_pressure(db: Session = Depends(get_db)):
    today = date.today()
    
    plans = db.query(models.MealPlan).filter(
        models.MealPlan.plan_date == today,
        models.MealPlan.is_valid == True
    ).all()
    
    slot_counter = Counter()
    for plan in plans:
        if plan.time_slot:
            slot_counter[plan.time_slot.name] += 1
    
    result = [
        {"time_slot_name": name, "count": count}
        for name, count in slot_counter.most_common()
    ]
    
    return result


@router.get("/review-rate")
def get_review_rate(db: Session = Depends(get_db)):
    today = date.today()
    
    plans = db.query(models.MealPlan).filter(
        models.MealPlan.plan_date == today,
        models.MealPlan.is_valid == True
    ).all()
    
    total = len(plans)
    reviewed = sum(1 for p in plans if p.reviewed_at is not None)
    rate = (reviewed / total * 100) if total > 0 else 0
    
    return {
        "total": total,
        "reviewed": reviewed,
        "pending_review": total - reviewed,
        "review_rate": round(rate, 2)
    }


@router.get("/anomalies", response_model=List[schemas.AnomalyDetection])
def detect_anomalies(db: Session = Depends(get_db)):
    today = date.today()
    anomalies = []
    
    plans = db.query(models.MealPlan).filter(
        models.MealPlan.plan_date == today,
        models.MealPlan.is_valid == True
    ).all()
    
    missing_records = db.query(models.PreparationRecord).filter(
        models.PreparationRecord.created_at >= today - timedelta(days=3),
        models.PreparationRecord.missing_ingredients.isnot(None),
        models.PreparationRecord.missing_ingredients != ""
    ).all()
    
    ingredient_counter = Counter()
    for record in missing_records:
        ingredients = [i.strip() for i in record.missing_ingredients.split(",") if i.strip()]
        ingredient_counter.update(ingredients)
    
    for ing, count in ingredient_counter.items():
        if count >= 3:
            related_ids = [r.meal_plan_id for r in missing_records if ing in (r.missing_ingredients or "")]
            anomalies.append({
                "type": "缺料集中",
                "description": f"配料「{ing}」近3天累计缺料 {count} 次",
                "level": "high" if count >= 5 else "medium",
                "related_ids": related_ids
            })
    
    overdue_plans = [
        p for p in plans
        if p.status == "reviewing" and p.prepared_at
        and (datetime.now() - p.prepared_at).total_seconds() > 3600
    ]
    if overdue_plans:
        anomalies.append({
            "type": "复核超期",
            "description": f"有 {len(overdue_plans)} 个计划备料完成后超过1小时未复核",
            "level": "medium",
            "related_ids": [p.id for p in overdue_plans]
        })
    
    unconfirmed_plans = [p for p in plans if p.status == "replenishment"]
    if unconfirmed_plans:
        anomalies.append({
            "type": "替代处理未确认",
            "description": f"有 {len(unconfirmed_plans)} 个计划的替代处理待确认",
            "level": "high",
            "related_ids": [p.id for p in unconfirmed_plans]
        })

    pending_anomaly_count = db.query(models.AnomalyRecord).join(models.MealPlan).filter(
        models.MealPlan.plan_date >= today - timedelta(days=7),
        models.MealPlan.is_valid == True,
        models.AnomalyRecord.handling_status == "pending"
    ).count()
    if pending_anomaly_count > 0:
        pending_ids = [r[0] for r in db.query(models.AnomalyRecord.id).join(models.MealPlan).filter(
            models.MealPlan.plan_date >= today - timedelta(days=7),
            models.MealPlan.is_valid == True,
            models.AnomalyRecord.handling_status == "pending"
        ).limit(10).all()]
        anomalies.append({
            "type": "异常待处理",
            "description": f"近7天有 {pending_anomaly_count} 条异常记录待处理，请及时跟进",
            "level": "high" if pending_anomaly_count >= 5 else "medium",
            "related_ids": pending_ids
        })
    
    staff_load = Counter()
    for p in plans:
        if p.preparer_id:
            staff_load[p.preparer_id] += 1
    
    if staff_load:
        avg_load = sum(staff_load.values()) / len(staff_load)
        overloaded = [sid for sid, cnt in staff_load.items() if cnt > avg_load * 1.5]
        if overloaded:
            overloaded_names = []
            for sid in overloaded:
                staff = db.query(models.Staff).filter(models.Staff.id == sid).first()
                if staff:
                    overloaded_names.append(staff.name)
            
            anomalies.append({
                "type": "人员负载不均",
                "description": f"人员负载不均，以下人员任务量超标：{', '.join(overloaded_names)}",
                "level": "medium",
                "related_ids": overloaded
            })
    
    return anomalies


@router.get("/anomaly-meal-distribution", response_model=List[schemas.AnomalyMealDistribution])
def get_anomaly_meal_distribution(days: int = 7, db: Session = Depends(get_db)):
    today = date.today()
    start_date = today - timedelta(days=days)

    records = db.query(models.AnomalyRecord).join(models.MealPlan).filter(
        models.MealPlan.plan_date >= start_date,
        models.MealPlan.is_valid == True
    ).all()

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


@router.get("/anomaly-type-distribution", response_model=List[schemas.AnomalyTypeDistribution])
def get_anomaly_type_distribution(days: int = 7, db: Session = Depends(get_db)):
    today = date.today()
    start_date = today - timedelta(days=days)

    records = db.query(models.AnomalyRecord).join(models.MealPlan).filter(
        models.MealPlan.plan_date >= start_date,
        models.MealPlan.is_valid == True
    ).all()

    ANOMALY_TYPES = {
        "missing_ingredient": "缺料异常",
        "quantity_deviation": "实做数量偏差",
        "ingredient_replacement": "替换食材",
        "review_failed": "复核不通过"
    }

    type_counter = Counter()
    for record in records:
        type_counter[record.anomaly_type] += 1

    result = [
        {"anomaly_type": ANOMALY_TYPES.get(at, at), "count": count}
        for at, count in type_counter.most_common()
    ]

    return result
