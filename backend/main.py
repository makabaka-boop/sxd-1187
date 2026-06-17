from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.database import Base, engine
from app.api import stores, meals, ingredient_packages, time_slots, staff, meal_plans, dashboard, export, auth, anomaly_records

Base.metadata.create_all(bind=engine)

app = FastAPI(title="轻食备餐计划与出品核对平台", version="1.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/api")
app.include_router(stores.router, prefix="/api")
app.include_router(meals.router, prefix="/api")
app.include_router(ingredient_packages.router, prefix="/api")
app.include_router(time_slots.router, prefix="/api")
app.include_router(staff.router, prefix="/api")
app.include_router(meal_plans.router, prefix="/api")
app.include_router(dashboard.router, prefix="/api")
app.include_router(export.router, prefix="/api")
app.include_router(anomaly_records.router, prefix="/api")


@app.get("/api/health")
def health_check():
    return {"status": "ok", "message": "轻食备餐系统运行正常"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8130)
