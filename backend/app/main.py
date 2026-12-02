from decimal import Decimal
 
from fastapi import Depends, FastAPI, HTTPException, status
from sqlalchemy import func, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
 
from app.db import get_db
from app.logic import balance_for_account, save_transaction
from app.models import Account, Category, Trasaction
from app.schemas import (
    AccountCreate,
    AccountRead,
    CategoryCreate,
    CategoryRead,
    SummaryRead,
    TransactionCreate,
    TransactionRead,
)

app= FastAPI(title="Personal finance tracker",version="0.1.0")

@app.get("/apiv1/health")
def health(db:Session=Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"status":"ok"}

@app.get("/api/v1/accounts", response_model=list[AccountRead])
def list_accounts(db: Session = Depends(get_db)):
    accounts = db.scalars(select(Account).order_by(Account.id)).all()
    return [
        {
            "id": account.id,
            "name": account.name,
            "kind": account.kind,
            "opening_balance": account.opening_balance,
            "balance": balance_for_account(db, account.id),
        }
        for account in accounts
    ]
 
 
@app.post("/api/v1/accounts", response_model=AccountRead, status_code=status.HTTP_201_CREATED)
def create_account(data: AccountCreate, db: Session = Depends(get_db)):
    if not data.name.strip():
        raise HTTPException(status_code=422, detail="Название счёта пустое")
    obj = Account(**data.model_dump(exclude={"name"}), name=data.name.strip())
    try:
        db.add(obj)
        db.commit()
        db.refresh(obj)
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Название счёта уже занято") from exc
    return {
        "id": obj.id,
        "name": obj.name,
        "kind": obj.kind,
        "opening_balance": obj.opening_balance,
        "balance": balance_for_account(db, obj.id),
    }
 
 
@app.get("/api/v1/categories", response_model=list[CategoryRead])
def list_categories(db: Session = Depends(get_db)):
    return db.scalars(select(Category).order_by(Category.id)).all()
 
 
@app.post("/api/v1/categories", response_model=CategoryRead, status_code=status.HTTP_201_CREATED)
def create_category(data: CategoryCreate, db: Session = Depends(get_db)):
    if not data.name.strip():
        raise HTTPException(status_code=422, detail="Название категории пустое")
    obj = Category(name=data.name.strip(), kind=data.kind)
    try:
        db.add(obj)
        db.commit()
        db.refresh(obj)
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Категория уже существует") from exc
    return obj
 
 
@app.get("/api/v1/transactions", response_model=list[TransactionRead])
def list_transactions(db: Session = Depends(get_db)):
    stmt = select(Trasaction).order_by(
        Trasaction.operation_date.desc(), Trasaction.id.desc()
    ).limit(100)
    return db.scalars(stmt).all()
 
 
@app.post("/api/v1/transactions", response_model=TransactionRead, status_code=status.HTTP_201_CREATED)
def create_transaction(data: TransactionCreate, db: Session = Depends(get_db)):
    return save_transaction(db, data)
 
 
@app.delete("/api/v1/transactions/{transaction_id}", status_code=204)
def delete_transaction(transaction_id: int, db: Session = Depends(get_db)):
    obj = db.get(Trasaction, transaction_id)
    if obj is None:
        raise HTTPException(status_code=404, detail="Операция не найдена")
    db.delete(obj)
    db.commit()
 
 
@app.get("/api/v1/summary", response_model=SummaryRead)
def summary(db: Session = Depends(get_db)):
    income = db.scalar(
        select(func.coalesce(func.sum(Trasaction.amount), 0)).where(
            Trasaction.kind == "income"
        )
    )
    expense = db.scalar(
        select(func.coalesce(func.sum(Trasaction.amount), 0)).where(
            Trasaction.kind == "expense"
        )
    )
    ids = db.scalars(select(Account.id)).all()
    total = sum((balance_for_account(db, id_) for id_ in ids), Decimal("0"))
    income = Decimal(income or 0)
    expense = Decimal(expense or 0)
    return {
        "income": income,
        "expense": expense,
        "net_flow": income - expense,
        "total_balance": total,
    }
