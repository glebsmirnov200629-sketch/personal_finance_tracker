from decimal import Decimal

from fastapi import HTTPException
from sqlalchemy import case,func,or_,select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Account, Category,Trasaction
from app.schemas import TransactionCreate

def balance_for_account(db:Session,account_id:int)-> Decimal:
    account= db.get(Account,account_id)
    if account is None:
        raise HTTPException(status_code=404,detail="Счёт не найден")
    
    movement=case(
        (Trasaction.to_account_id==account_id,Trasaction.amount),
        (Trasaction.from_account_id==account_id,-Trasaction.amount),
        else_=0,
    )
    delta=db.scalar(
        select(func.coalesce(func.sum(movement),0)).where(
            or_(
                Trasaction.to_account_id==account_id,
                Trasaction.from_account_id==account_id,
            )
        )
    )
    return account.opening_balance + Decimal(delta or 0)

def validate_transaction(db: Session,data: TransactionCreate)-> None:
    ids={x for x in (data.from_account_id,data.to_account_id) if x is not None}
    for account_id in ids:
        if db.get(Account,account_id) is None:
            raise HTTPException(status_code=404,detail=f"нет счета {account_id}")
        
        if data.kind=="income":
            valid = (
                data.to_account_id is not None
                and data.from_account_id is None
                and data.category_id is not None
            )
        elif data.kind =="expense":
            valid=(
                data.from_account_id is not None
                and data.to_account_id is None
                and data.category_id is not None
            )
        else:
            valid=(
                data.from_account_id is not None
                and data.to_account_id is not None
                and data.from_account_id != data.to_account_id
                and data.category_id is None
            )
        
        if not valid:
            raise HTTPException(status_code=400, detail="Неверные поля операции")

        if data.kind != "transfer":
            category = db.get(Category,data.category_id)
            if category is None:
                raise HTTPException(status_code=404,detail="Категория не найдена")
            if category.kind != data.kind:
                raise HTTPException(status_code=400, detail="Тип категории не совпадает")

def save_transaction(db: Session, data: TransactionCreate) -> Trasaction:
    validate_transaction(db,data)
    obj=Trasaction(**data.model_dump())
    try:
        db.add(obj)
        db.commit()
        db.refresh(obj)
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409,detail="Ошибка ограничений бд") from exc
    return obj    
