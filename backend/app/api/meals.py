from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from ..database import get_db
from ..models import models
from ..schemas import schemas
from .auth import get_admin_staff

router = APIRouter(prefix="/meals", tags=["餐品管理"])


@router.get("/", response_model=List[schemas.Meal])
def get_meals(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    meals = db.query(models.Meal).offset(skip).limit(limit).all()
    return meals


@router.get("/{meal_id}", response_model=schemas.Meal)
def get_meal(meal_id: int, db: Session = Depends(get_db)):
    meal = db.query(models.Meal).filter(models.Meal.id == meal_id).first()
    if meal is None:
        raise HTTPException(status_code=404, detail="餐品不存在")
    return meal


@router.post("/", response_model=schemas.Meal)
def create_meal(
    meal: schemas.MealCreate,
    db: Session = Depends(get_db),
    admin: models.Staff = Depends(get_admin_staff)
):
    db_meal = models.Meal(**meal.model_dump())
    db.add(db_meal)
    db.commit()
    db.refresh(db_meal)
    return db_meal


@router.put("/{meal_id}", response_model=schemas.Meal)
def update_meal(
    meal_id: int,
    meal: schemas.MealCreate,
    db: Session = Depends(get_db),
    admin: models.Staff = Depends(get_admin_staff)
):
    db_meal = db.query(models.Meal).filter(models.Meal.id == meal_id).first()
    if db_meal is None:
        raise HTTPException(status_code=404, detail="餐品不存在")
    for key, value in meal.model_dump().items():
        setattr(db_meal, key, value)
    db.commit()
    db.refresh(db_meal)
    return db_meal


@router.delete("/{meal_id}")
def delete_meal(
    meal_id: int,
    db: Session = Depends(get_db),
    admin: models.Staff = Depends(get_admin_staff)
):
    db_meal = db.query(models.Meal).filter(models.Meal.id == meal_id).first()
    if db_meal is None:
        raise HTTPException(status_code=404, detail="餐品不存在")
    db_meal.is_active = False
    db.commit()
    return {"message": "餐品已停用"}
