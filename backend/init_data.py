from datetime import date, timedelta
from sqlalchemy.orm import Session
from app.database import SessionLocal
from app.models import models


def init_data():
    db: Session = SessionLocal()
    
    try:
        stores_data = [
            {"name": "轻食工坊-朝阳店", "address": "北京市朝阳区建国路88号", "phone": "010-12345678"},
            {"name": "轻食工坊-海淀店", "address": "北京市海淀区中关村大街1号", "phone": "010-87654321"},
            {"name": "轻食工坊-西城店", "address": "北京市西城区金融街15号", "phone": "010-11112222"},
        ]
        
        stores = []
        for s in stores_data:
            store = db.query(models.Store).filter(models.Store.name == s["name"]).first()
            if not store:
                store = models.Store(**s)
                db.add(store)
            stores.append(store)
        
        meals_data = [
            {"name": "鸡胸肉沙拉碗", "description": "高蛋白低脂健康餐", "price": 38.0, "category": "沙拉"},
            {"name": "三文鱼牛油果饭", "description": "Omega-3丰富营养均衡", "price": 48.0, "category": "主食"},
            {"name": "藜麦时蔬碗", "description": "全素食超级食物组合", "price": 32.0, "category": "素食"},
            {"name": "牛肉西兰花套餐", "description": "增肌减脂优选", "price": 42.0, "category": "主食"},
            {"name": "鲜虾芒果沙拉", "description": "清爽夏日美味", "price": 45.0, "category": "沙拉"},
            {"name": "金枪鱼三明治", "description": "便携美味午餐", "price": 28.0, "category": "轻食"},
        ]
        
        meals = []
        for m in meals_data:
            meal = db.query(models.Meal).filter(models.Meal.name == m["name"]).first()
            if not meal:
                meal = models.Meal(**m)
                db.add(meal)
            meals.append(meal)
        
        slots_data = [
            {"name": "早餐档", "start_time": "07:00", "end_time": "09:00"},
            {"name": "午餐档", "start_time": "11:00", "end_time": "13:00"},
            {"name": "下午茶", "start_time": "14:00", "end_time": "16:00"},
            {"name": "晚餐档", "start_time": "17:00", "end_time": "19:00"},
        ]
        
        slots = []
        for s in slots_data:
            slot = db.query(models.TimeSlot).filter(models.TimeSlot.name == s["name"]).first()
            if not slot:
                slot = models.TimeSlot(**s)
                db.add(slot)
            slots.append(slot)
        
        staff_data = [
            {"name": "张主管", "phone": "13800138001", "role": "admin", "store_id": 1},
            {"name": "李备餐", "phone": "13800138002", "role": "preparer", "store_id": 1},
            {"name": "王复核", "phone": "13800138003", "role": "reviewer", "store_id": 1},
            {"name": "赵备餐", "phone": "13800138004", "role": "preparer", "store_id": 2},
            {"name": "陈复核", "phone": "13800138005", "role": "reviewer", "store_id": 2},
            {"name": "刘备餐", "phone": "13800138006", "role": "preparer", "store_id": 1},
        ]
        
        staff_list = []
        for s in staff_data:
            staff = db.query(models.Staff).filter(models.Staff.name == s["name"]).first()
            if not staff:
                staff = models.Staff(**s)
                db.add(staff)
            staff_list.append(staff)
        
        db.flush()
        
        today = date.today()
        plans_data = []
        
        for i in range(15):
            store_idx = i % 3
            meal_idx = i % 6
            slot_idx = i % 4
            prep_idx = (i % 2) + 1
            
            statuses = ["pending", "preparing", "reviewing", "replenishment", "ready", "completed"]
            status = statuses[i % 6]
            
            plan = models.MealPlan(
                store_id=stores[store_idx].id,
                meal_id=meals[meal_idx].id,
                time_slot_id=slots[slot_idx].id,
                plan_date=today + timedelta(days=(i % 3) - 1),
                quantity=20 + (i % 5) * 10,
                status=status,
                preparer_id=staff_list[prep_idx].id if status not in ["pending"] else None,
                reviewer_id=staff_list[2].id if status in ["ready", "completed"] else None,
                notes=f"测试计划 #{i+1}"
            )
            plans_data.append(plan)
        
        for plan in plans_data:
            existing = db.query(models.MealPlan).filter(
                models.MealPlan.store_id == plan.store_id,
                models.MealPlan.meal_id == plan.meal_id,
                models.MealPlan.time_slot_id == plan.time_slot_id,
                models.MealPlan.plan_date == plan.plan_date,
                models.MealPlan.is_valid == True
            ).first()
            if not existing:
                db.add(plan)
        
        ingredient_data = [
            {"meal_id": meals[0].id, "name": "鸡胸肉包", "ingredients": "鸡胸肉,橄榄油,黑胡椒,海盐", "quantity": 200, "unit": "g"},
            {"meal_id": meals[0].id, "name": "蔬菜包", "ingredients": "生菜,紫甘蓝,小番茄,黄瓜", "quantity": 150, "unit": "g"},
            {"meal_id": meals[1].id, "name": "三文鱼包", "ingredients": "三文鱼,牛油果,柠檬", "quantity": 180, "unit": "g"},
            {"meal_id": meals[2].id, "name": "藜麦包", "ingredients": "藜麦,南瓜,鹰嘴豆,菠菜", "quantity": 250, "unit": "g"},
        ]
        
        for ing in ingredient_data:
            existing = db.query(models.IngredientPackage).filter(
                models.IngredientPackage.meal_id == ing["meal_id"],
                models.IngredientPackage.name == ing["name"]
            ).first()
            if not existing:
                db.add(models.IngredientPackage(**ing))
        
        db.commit()
        print("初始化数据完成！")
        
    except Exception as e:
        db.rollback()
        print(f"初始化失败: {e}")
    finally:
        db.close()


if __name__ == "__main__":
    init_data()
