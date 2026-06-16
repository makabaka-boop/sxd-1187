from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from typing import Optional
from datetime import date
from io import BytesIO
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill
from ..database import get_db
from ..models import models

router = APIRouter(prefix="/export", tags=["数据导出"])


@router.get("/meal-plans")
def export_meal_plans(
    store_id: Optional[int] = None,
    meal_id: Optional[int] = None,
    time_slot_id: Optional[int] = None,
    preparer_id: Optional[int] = None,
    status: Optional[str] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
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
    
    plans = query.order_by(models.MealPlan.plan_date.desc()).all()
    
    wb = Workbook()
    ws = wb.active
    ws.title = "备餐计划"
    
    headers = [
        "ID", "计划日期", "门店", "餐品", "时段", "计划数量",
        "状态", "备餐人员", "复核人员", "备料完成时间",
        "复核完成时间", "创建时间", "备注"
    ]
    
    status_map = {
        "pending": "待备料",
        "preparing": "备料中",
        "reviewing": "待复核",
        "replenishment": "需补配",
        "ready": "可出品",
        "completed": "已结束"
    }
    
    header_fill = PatternFill(start_color="4CAF50", end_color="4CAF50", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF")
    
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center", vertical="center")
    
    for row, plan in enumerate(plans, 2):
        ws.cell(row=row, column=1, value=plan.id)
        ws.cell(row=row, column=2, value=str(plan.plan_date))
        ws.cell(row=row, column=3, value=plan.store.name if plan.store else "")
        ws.cell(row=row, column=4, value=plan.meal.name if plan.meal else "")
        ws.cell(row=row, column=5, value=plan.time_slot.name if plan.time_slot else "")
        ws.cell(row=row, column=6, value=plan.quantity)
        ws.cell(row=row, column=7, value=status_map.get(plan.status, plan.status))
        ws.cell(row=row, column=8, value=plan.preparer.name if plan.preparer else "")
        ws.cell(row=row, column=9, value=plan.reviewer.name if plan.reviewer else "")
        ws.cell(row=row, column=10, value=str(plan.prepared_at) if plan.prepared_at else "")
        ws.cell(row=row, column=11, value=str(plan.reviewed_at) if plan.reviewed_at else "")
        ws.cell(row=row, column=12, value=str(plan.created_at))
        ws.cell(row=row, column=13, value=plan.notes or "")
    
    for col in range(1, len(headers) + 1):
        ws.column_dimensions[chr(64 + col)].width = 18
    
    output = BytesIO()
    wb.save(output)
    output.seek(0)
    
    filename = f"备餐计划导出_{date.today().strftime('%Y%m%d')}.xlsx"
    
    return StreamingResponse(
        output,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )
