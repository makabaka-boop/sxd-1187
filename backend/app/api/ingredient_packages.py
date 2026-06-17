from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from ..database import get_db
from ..models import models
from ..schemas import schemas
from .auth import get_admin_staff

router = APIRouter(prefix="/ingredient-packages", tags=["配料包管理"])


@router.get("/", response_model=List[schemas.IngredientPackage])
def get_ingredient_packages(meal_id: int = None, skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    query = db.query(models.IngredientPackage)
    if meal_id:
        query = query.filter(models.IngredientPackage.meal_id == meal_id)
    packages = query.offset(skip).limit(limit).all()
    return packages


@router.get("/{package_id}", response_model=schemas.IngredientPackage)
def get_ingredient_package(package_id: int, db: Session = Depends(get_db)):
    package = db.query(models.IngredientPackage).filter(models.IngredientPackage.id == package_id).first()
    if package is None:
        raise HTTPException(status_code=404, detail="配料包不存在")
    return package


@router.post("/", response_model=schemas.IngredientPackage)
def create_ingredient_package(
    package: schemas.IngredientPackageCreate,
    db: Session = Depends(get_db),
    admin: models.Staff = Depends(get_admin_staff)
):
    db_package = models.IngredientPackage(**package.model_dump())
    db.add(db_package)
    db.commit()
    db.refresh(db_package)
    return db_package


@router.put("/{package_id}", response_model=schemas.IngredientPackage)
def update_ingredient_package(
    package_id: int,
    package: schemas.IngredientPackageCreate,
    db: Session = Depends(get_db),
    admin: models.Staff = Depends(get_admin_staff)
):
    db_package = db.query(models.IngredientPackage).filter(models.IngredientPackage.id == package_id).first()
    if db_package is None:
        raise HTTPException(status_code=404, detail="配料包不存在")
    for key, value in package.model_dump().items():
        setattr(db_package, key, value)
    db.commit()
    db.refresh(db_package)
    return db_package


@router.delete("/{package_id}")
def delete_ingredient_package(
    package_id: int,
    db: Session = Depends(get_db),
    admin: models.Staff = Depends(get_admin_staff)
):
    db_package = db.query(models.IngredientPackage).filter(models.IngredientPackage.id == package_id).first()
    if db_package is None:
        raise HTTPException(status_code=404, detail="配料包不存在")
    db.delete(db_package)
    db.commit()
    return {"message": "配料包已删除"}
