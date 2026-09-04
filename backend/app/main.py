from fastapi import FastAPI, Depends, HTTPException, UploadFile, File, BackgroundTasks, Query, Response
from fastapi.security import OAuth2PasswordRequestForm
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
import uuid
import os
import csv
import io
import logging
from uuid import uuid4
from typing import Optional

from . import models, schemas, crud, deps
from .auth import validate_jwt, STATIC_USERS
from .tasks import process_receipt, extract_receipt_data, standalone_ocr_results, generate_summary, generate_chat_response
from .database import create_tables
from celery.result import AsyncResult

app = FastAPI(title="Expense Tracker API", version="2.0.0")

# Initialize database tables
create_tables()

# Static uploads directory
UPLOAD_DIR = os.path.join(os.path.dirname(__file__), "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

# Mount uploads directory for previewing receipt images
app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def read_root():
    return {"message": "Welcome to Expense Tracker API 2.0"}

@app.post("/expenses/", response_model=schemas.Expense)
def create_expense(expense: schemas.ExpenseCreate, db: Session = Depends(deps.get_db), token: str = Depends(validate_jwt)):
    user_uuid = str(uuid.uuid4())
    created_expense = crud.create_expense(db=db, expense=expense, user_id=user_uuid)
    return created_expense

@app.get("/expenses/", response_model=list[schemas.Expense])
def list_expenses(
    skip: int = 0, 
    limit: int = 500, 
    category: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    db: Session = Depends(deps.get_db)
):
    return crud.get_expenses(db=db, skip=skip, limit=limit, category=category, status=status, search=search)


@app.get("/expenses/{expense_id}", response_model=schemas.Expense)
def get_expense(expense_id: str, db: Session = Depends(deps.get_db)):
    expense = crud.get_expense(db=db, expense_id=expense_id)
    if not expense:
        raise HTTPException(status_code=404, detail="Expense not found")
    return expense

@app.put("/expenses/{expense_id}", response_model=schemas.Expense)
def update_expense(
    expense_id: str, 
    expense_update: schemas.ExpenseUpdate, 
    db: Session = Depends(deps.get_db), 
    token: str = Depends(validate_jwt)
):
    updated = crud.update_expense(db=db, expense_id=expense_id, expense_update=expense_update)
    if not updated:
        raise HTTPException(status_code=404, detail="Expense not found")
    return updated

@app.patch("/expenses/{expense_id}/status", response_model=schemas.Expense)
def update_expense_status(
    expense_id: str, 
    status_update: schemas.ExpenseStatusUpdate, 
    db: Session = Depends(deps.get_db), 
    token: str = Depends(validate_jwt)
):
    updated_expense = crud.update_expense_status(db=db, expense_id=expense_id, status=status_update.status)
    if not updated_expense:
        raise HTTPException(status_code=404, detail="Expense not found")
    return updated_expense

@app.delete("/expenses/{expense_id}")
def delete_expense(expense_id: str, db: Session = Depends(deps.get_db), token: str = Depends(validate_jwt)):
    success = crud.delete_expense(db=db, expense_id=expense_id)
    if not success:
        raise HTTPException(status_code=404, detail="Expense not found")
    return {"message": "Expense deleted successfully", "id": expense_id}

@app.get("/expenses-export/csv")
def export_expenses_csv(db: Session = Depends(deps.get_db)):
    expenses = crud.get_expenses(db=db, skip=0, limit=1000)
    output = io.StringIO()
    writer = csv.writer(output)
    
    writer.writerow(["ID", "Date", "Description", "Amount ($)", "Category", "Status", "Receipt URL"])
    for exp in expenses:
        writer.writerow([
            str(exp.id),
            exp.created_at.strftime("%Y-%m-%d %H:%M") if exp.created_at else "",
            exp.description or "",
            f"{exp.amount:.2f}",
            exp.category,
            exp.status.value if exp.status else "PENDING",
            exp.receipt_url or ""
        ])
    
    response = Response(content=output.getvalue(), media_type="text/csv")
    response.headers["Content-Disposition"] = "attachment; filename=expenses_export.csv"
    return response

@app.post("/summaries/", response_model=schemas.SummaryResponse)
def get_summary(request: schemas.SummaryRequest, db: Session = Depends(deps.get_db), token: str = Depends(validate_jwt)):
    expenses = crud.get_expenses(db=db, skip=0, limit=500)
    
    expense_dicts = []
    for expense in expenses:
        expense_dicts.append({
            "description": expense.description,
            "amount": expense.amount,
            "category": expense.category,
            "status": expense.status.value if expense.status else "PENDING"
        })
    
    total_spent = sum(exp["amount"] for exp in expense_dicts)
    spend_by_category = {}
    for exp in expense_dicts:
        category = exp["category"]
        spend_by_category[category] = spend_by_category.get(category, 0) + exp["amount"]
    
    expenses_data = {
        "expenses": expense_dicts,
        "total_spent": total_spent,
        "spend_by_category": spend_by_category
    }
    
    answer = generate_chat_response(request.question, expenses_data)
    
    return schemas.SummaryResponse(
        question=request.question,
        answer=answer,
        data={
            "total_spent": total_spent,
            "spend_by_category": spend_by_category,
            "expense_count": len(expense_dicts)
        }
    )

@app.post("/chat/", response_model=schemas.ChatResponse)
def chat_with_expenses(request: schemas.ChatRequest, db: Session = Depends(deps.get_db), token: str = Depends(validate_jwt)):
    expenses = crud.get_expenses(db=db, skip=0, limit=500)
    
    expense_dicts = []
    for expense in expenses:
        expense_dicts.append({
            "description": expense.description,
            "amount": expense.amount,
            "category": expense.category,
            "status": expense.status.value if expense.status else "PENDING",
            "created_at": expense.created_at.isoformat() if expense.created_at else None
        })
    
    total_spent = sum(exp["amount"] for exp in expense_dicts)
    spend_by_category = {}
    for exp in expense_dicts:
        category = exp["category"]
        spend_by_category[category] = spend_by_category.get(category, 0) + exp["amount"]
    
    expenses_data = {
        "expenses": expense_dicts,
        "total_spent": total_spent,
        "spend_by_category": spend_by_category
    }
    
    answer = generate_chat_response(request.question, expenses_data)
    
    return schemas.ChatResponse(
        answer=answer,
        data={
            "total_spent": total_spent,
            "spend_by_category": spend_by_category,
            "expense_count": len(expense_dicts)
        }
    )

@app.post("/token")
def login(form_data: OAuth2PasswordRequestForm = Depends()):
    username = form_data.username
    password = form_data.password
    
    if username in STATIC_USERS and STATIC_USERS[username] == password:
        return {"access_token": password, "token_type": "bearer"}
    
    raise HTTPException(status_code=401, detail="Invalid credentials")

def _run_standalone_ocr(task_id: str, file_path: str, receipt_url: str):
    data = extract_receipt_data(file_path)
    data["receipt_url"] = receipt_url
    standalone_ocr_results[task_id] = {"status": "done", "data": data}

@app.post("/upload-receipt/")
async def upload_receipt(background_tasks: BackgroundTasks, file: UploadFile = File(...)):
    ext = os.path.splitext(file.filename)[-1]
    filename = f"receipt_{uuid4().hex}{ext}"
    file_path = os.path.join(UPLOAD_DIR, filename)
    with open(file_path, "wb") as f:
        content = await file.read()
        f.write(content)
    
    receipt_url = f"/uploads/{filename}"

    # Try Celery if available, otherwise use FastAPI background tasks seamlessly
    try:
        task = process_receipt.delay(file_path)
        return {"task_id": task.id, "status": "processing", "receipt_url": receipt_url}
    except Exception as celery_err:
        logging.warning(f"Celery enqueue unavailable ({celery_err}), falling back to standalone background task")
        local_task_id = f"local_{uuid4().hex}"
        standalone_ocr_results[local_task_id] = {"status": "processing"}
        background_tasks.add_task(_run_standalone_ocr, local_task_id, file_path, receipt_url)
        return {"task_id": local_task_id, "status": "processing", "receipt_url": receipt_url}

@app.get("/receipt-result/{task_id}")
def get_receipt_result(task_id: str):
    """
    Fetch the result of OCR processing by task ID (supports both standalone and Celery).
    """
    if task_id in standalone_ocr_results:
        return standalone_ocr_results[task_id]

    try:
        result = AsyncResult(task_id, app=process_receipt.app)
        if result.state == "PENDING":
            return {"status": "pending"}
        elif result.state == "STARTED":
            return {"status": "processing"}
        elif result.state == "FAILURE":
            return {"status": "error", "error": str(result.info)}
        elif result.state == "SUCCESS":
            return {"status": "done", "data": result.result}
        else:
            return {"status": result.state.lower()}
    except Exception as e:
        return {"status": "error", "error": str(e)}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)

