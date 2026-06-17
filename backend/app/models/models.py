from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Text, Boolean, Date
from sqlalchemy.orm import relationship
from datetime import datetime
from ..database import Base


class Store(Base):
    __tablename__ = "stores"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, nullable=False)
    address = Column(String(200))
    phone = Column(String(20))
    created_at = Column(DateTime, default=datetime.now)
    is_active = Column(Boolean, default=True)


class Meal(Base):
    __tablename__ = "meals"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    description = Column(Text)
    price = Column(Float)
    category = Column(String(50))
    created_at = Column(DateTime, default=datetime.now)
    is_active = Column(Boolean, default=True)
    ingredient_packages = relationship("IngredientPackage", back_populates="meal")


class IngredientPackage(Base):
    __tablename__ = "ingredient_packages"
    id = Column(Integer, primary_key=True, index=True)
    meal_id = Column(Integer, ForeignKey("meals.id"))
    name = Column(String(100), nullable=False)
    ingredients = Column(Text)
    quantity = Column(Float)
    unit = Column(String(20))
    created_at = Column(DateTime, default=datetime.now)
    meal = relationship("Meal", back_populates="ingredient_packages")


class TimeSlot(Base):
    __tablename__ = "time_slots"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(50), nullable=False)
    start_time = Column(String(10), nullable=False)
    end_time = Column(String(10), nullable=False)
    created_at = Column(DateTime, default=datetime.now)
    is_active = Column(Boolean, default=True)


class Staff(Base):
    __tablename__ = "staff"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(50), nullable=False)
    phone = Column(String(20))
    role = Column(String(20), nullable=False)
    store_id = Column(Integer, ForeignKey("stores.id"))
    created_at = Column(DateTime, default=datetime.now)
    is_active = Column(Boolean, default=True)


class MealPlan(Base):
    __tablename__ = "meal_plans"
    id = Column(Integer, primary_key=True, index=True)
    store_id = Column(Integer, ForeignKey("stores.id"), nullable=False)
    meal_id = Column(Integer, ForeignKey("meals.id"), nullable=False)
    time_slot_id = Column(Integer, ForeignKey("time_slots.id"), nullable=False)
    plan_date = Column(Date, nullable=False)
    quantity = Column(Integer, nullable=False)
    status = Column(String(20), default="pending")
    anomaly_status = Column(String(20), default="none")
    preparer_id = Column(Integer, ForeignKey("staff.id"))
    reviewer_id = Column(Integer, ForeignKey("staff.id"))
    prepared_at = Column(DateTime)
    reviewed_at = Column(DateTime)
    created_at = Column(DateTime, default=datetime.now)
    notes = Column(Text)
    is_valid = Column(Boolean, default=True)
    store = relationship("Store")
    meal = relationship("Meal")
    time_slot = relationship("TimeSlot")
    preparer = relationship("Staff", foreign_keys=[preparer_id])
    reviewer = relationship("Staff", foreign_keys=[reviewer_id])
    anomaly_records = relationship("AnomalyRecord", back_populates="meal_plan")


class PreparationRecord(Base):
    __tablename__ = "preparation_records"
    id = Column(Integer, primary_key=True, index=True)
    meal_plan_id = Column(Integer, ForeignKey("meal_plans.id"), nullable=False)
    actual_quantity = Column(Integer)
    missing_ingredients = Column(Text)
    replacement_notes = Column(Text)
    replacement_confirmed = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.now)
    meal_plan = relationship("MealPlan")


class ReviewRecord(Base):
    __tablename__ = "review_records"
    id = Column(Integer, primary_key=True, index=True)
    meal_plan_id = Column(Integer, ForeignKey("meal_plans.id"), nullable=False)
    final_quantity = Column(Integer)
    issues_found = Column(Text)
    is_approved = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.now)
    meal_plan = relationship("MealPlan")


class AnomalyRecord(Base):
    __tablename__ = "anomaly_records"
    id = Column(Integer, primary_key=True, index=True)
    meal_plan_id = Column(Integer, ForeignKey("meal_plans.id"), nullable=False)
    anomaly_type = Column(String(50), nullable=False)
    severity = Column(String(20), default="medium")
    ingredient_package_id = Column(Integer, ForeignKey("ingredient_packages.id"))
    reported_by = Column(Integer, ForeignKey("staff.id"))
    handled_by = Column(Integer, ForeignKey("staff.id"))
    closed_by = Column(Integer, ForeignKey("staff.id"))
    plan_quantity = Column(Integer)
    actual_quantity = Column(Integer)
    final_quantity = Column(Integer)
    missing_ingredients = Column(Text)
    anomaly_reason = Column(Text, nullable=False)
    handling_notes = Column(Text)
    review_verdict = Column(Text)
    handling_status = Column(String(20), default="pending")
    is_closed = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.now)
    handled_at = Column(DateTime)
    closed_at = Column(DateTime)
    meal_plan = relationship("MealPlan", back_populates="anomaly_records")
    ingredient_package = relationship("IngredientPackage")
    reporter = relationship("Staff", foreign_keys=[reported_by])
    handler = relationship("Staff", foreign_keys=[handled_by])
    closer = relationship("Staff", foreign_keys=[closed_by])
