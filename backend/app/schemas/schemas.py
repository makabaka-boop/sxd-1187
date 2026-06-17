from pydantic import BaseModel, Field
from datetime import datetime, date
from typing import Optional, List


class StoreBase(BaseModel):
    name: str
    address: Optional[str] = None
    phone: Optional[str] = None


class StoreCreate(StoreBase):
    pass


class Store(StoreBase):
    id: int
    created_at: datetime
    is_active: bool

    class Config:
        from_attributes = True


class MealBase(BaseModel):
    name: str
    description: Optional[str] = None
    price: Optional[float] = None
    category: Optional[str] = None


class MealCreate(MealBase):
    pass


class Meal(MealBase):
    id: int
    created_at: datetime
    is_active: bool

    class Config:
        from_attributes = True


class IngredientPackageBase(BaseModel):
    meal_id: int
    name: str
    ingredients: Optional[str] = None
    quantity: Optional[float] = None
    unit: Optional[str] = None


class IngredientPackageCreate(IngredientPackageBase):
    pass


class IngredientPackage(IngredientPackageBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True


class TimeSlotBase(BaseModel):
    name: str
    start_time: str
    end_time: str


class TimeSlotCreate(TimeSlotBase):
    pass


class TimeSlot(TimeSlotBase):
    id: int
    created_at: datetime
    is_active: bool

    class Config:
        from_attributes = True


class StaffBase(BaseModel):
    name: str
    phone: Optional[str] = None
    role: str
    store_id: Optional[int] = None


class StaffCreate(StaffBase):
    pass


class Staff(StaffBase):
    id: int
    created_at: datetime
    is_active: bool

    class Config:
        from_attributes = True


class MealPlanBase(BaseModel):
    store_id: int
    meal_id: int
    time_slot_id: int
    plan_date: date
    quantity: int
    preparer_id: Optional[int] = None
    notes: Optional[str] = None


class MealPlanCreate(MealPlanBase):
    pass


class MealPlanUpdate(BaseModel):
    preparer_id: Optional[int] = None
    reviewer_id: Optional[int] = None
    notes: Optional[str] = None
    quantity: Optional[int] = None


class MealPlan(MealPlanBase):
    id: int
    status: str
    anomaly_status: str = "none"
    reviewer_id: Optional[int] = None
    prepared_at: Optional[datetime] = None
    reviewed_at: Optional[datetime] = None
    created_at: datetime
    is_valid: bool
    store: Optional[Store] = None
    meal: Optional[Meal] = None
    time_slot: Optional[TimeSlot] = None
    preparer: Optional[Staff] = None
    reviewer: Optional[Staff] = None
    anomaly_records: Optional[List["AnomalyRecord"]] = None

    class Config:
        from_attributes = True


class MealPlanSimple(MealPlanBase):
    id: int
    status: str
    anomaly_status: str = "none"
    reviewer_id: Optional[int] = None
    prepared_at: Optional[datetime] = None
    reviewed_at: Optional[datetime] = None
    created_at: datetime
    is_valid: bool
    store: Optional[Store] = None
    meal: Optional[Meal] = None
    time_slot: Optional[TimeSlot] = None
    preparer: Optional[Staff] = None
    reviewer: Optional[Staff] = None

    class Config:
        from_attributes = True


class PreparationRecordBase(BaseModel):
    meal_plan_id: int
    actual_quantity: Optional[int] = None
    missing_ingredients: Optional[str] = None
    replacement_notes: Optional[str] = None
    replacement_confirmed: Optional[bool] = False


class PreparationRecordCreate(PreparationRecordBase):
    pass


class PreparationRecord(PreparationRecordBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True


class ReviewRecordBase(BaseModel):
    meal_plan_id: int
    final_quantity: Optional[int] = None
    issues_found: Optional[str] = None
    is_approved: Optional[bool] = False


class ReviewRecordCreate(ReviewRecordBase):
    pass


class ReviewRecord(ReviewRecordBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True


class DashboardStats(BaseModel):
    today_pending: int
    today_preparing: int
    today_reviewing: int
    today_completed: int
    total_plans: int
    completion_rate: float
    missing_ingredient_count: int
    anomaly_count: int = 0
    pending_anomaly_count: int = 0
    closed_anomaly_count: int = 0


class MissingDistribution(BaseModel):
    ingredient: str
    count: int


class TimeSlotPressure(BaseModel):
    time_slot_name: str
    count: int


class AnomalyDetection(BaseModel):
    type: str
    description: str
    level: str
    related_ids: List[int]


class AnomalyMealDistribution(BaseModel):
    meal_id: int
    meal_name: str
    count: int


class AnomalyTypeDistribution(BaseModel):
    anomaly_type: str
    count: int


class LoginRequest(BaseModel):
    staff_id: int


class StaffWithStore(Staff):
    store: Optional[Store] = None

    class Config:
        from_attributes = True


class LoginResponse(BaseModel):
    token: str
    staff: StaffWithStore
    role_name: str


class AnomalyRecordBase(BaseModel):
    meal_plan_id: int
    anomaly_type: str
    severity: Optional[str] = "medium"
    ingredient_package_id: Optional[int] = None
    plan_quantity: Optional[int] = None
    actual_quantity: Optional[int] = None
    final_quantity: Optional[int] = None
    missing_ingredients: Optional[str] = None
    anomaly_reason: str
    handling_notes: Optional[str] = None


class AnomalyRecordCreate(AnomalyRecordBase):
    pass


class AnomalyRecordHandle(BaseModel):
    handling_notes: str
    handling_status: Optional[str] = "processing"


class AnomalyRecordClose(BaseModel):
    review_verdict: str
    handling_status: Optional[str] = "closed"


class AnomalyRecord(AnomalyRecordBase):
    id: int
    reported_by: Optional[int] = None
    handled_by: Optional[int] = None
    closed_by: Optional[int] = None
    review_verdict: Optional[str] = None
    handling_status: str = "pending"
    is_closed: bool = False
    created_at: datetime
    handled_at: Optional[datetime] = None
    closed_at: Optional[datetime] = None
    meal_plan: Optional[MealPlanSimple] = None
    ingredient_package: Optional[IngredientPackage] = None
    reporter: Optional[Staff] = None
    handler: Optional[Staff] = None
    closer: Optional[Staff] = None

    class Config:
        from_attributes = True


MealPlan.model_rebuild()
AnomalyRecord.model_rebuild()
