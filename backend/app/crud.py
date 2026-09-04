from sqlalchemy.orm import Session
from typing import Optional
import uuid
from . import models, schemas

def get_expense(db: Session, expense_id: str):
    return db.query(models.Expense).filter(models.Expense.id == str(expense_id)).first()

def get_expenses(
    db: Session, 
    skip: int = 0, 
    limit: int = 100, 
    category: Optional[str] = None, 
    status: Optional[str] = None,
    search: Optional[str] = None
):
    query = db.query(models.Expense)
    if category:
        query = query.filter(models.Expense.category.ilike(f"%{category}%"))
    if status:
        query = query.filter(models.Expense.status == status)
    if search:
        query = query.filter(models.Expense.description.ilike(f"%{search}%"))
    return query.order_by(models.Expense.created_at.desc()).offset(skip).limit(limit).all()

def create_expense(db: Session, expense: schemas.ExpenseCreate, user_id: str):
    expense_data = expense.dict()
    db_expense = models.Expense(**expense_data, employee_id=str(user_id))
    db.add(db_expense)
    db.commit()
    db.refresh(db_expense)
    return db_expense

def update_expense(db: Session, expense_id: str, expense_update: schemas.ExpenseUpdate):
    expense = get_expense(db, expense_id)
    if not expense:
        return None
    update_data = expense_update.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(expense, field, value)
    db.commit()
    db.refresh(expense)
    return expense

def update_expense_status(db: Session, expense_id: str, status: models.ExpenseStatus):
    expense = get_expense(db, expense_id)
    if expense:
        expense.status = status
        db.commit()
        db.refresh(expense)
    return expense

def delete_expense(db: Session, expense_id: str):
    expense = get_expense(db, expense_id)
    if not expense:
        return False
    db.delete(expense)
    db.commit()
    return True

