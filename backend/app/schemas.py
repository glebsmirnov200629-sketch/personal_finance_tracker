from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

AccountKind=Literal["card","cash","savings","deposit","investment"]
CategoryKind=Literal["income","expense"]
TransactionKind=Literal["income","expense","transfer"]

class AccountCreate(BaseModel):
    name: str=Field(min_length=1,max_length=100)
    kind: AccountKind
    opening_balance: Decimal=Field(default=Decimal("0"))

class AccountRead(AccountCreate):
    id: int
    balance: Decimal

class CategoryCreate(BaseModel):
    name: str=Field(min_length=1,max_length=100)
    kind: CategoryKind

class CategoryRead(CategoryCreate):
    id:int
    model_config=ConfigDict(from_attributes=True)

class TransactionCreate(BaseModel):
    kind: TransactionKind
    from_account_id: int | None=None
    to_account_id: int | None=None
    category_id: int | None=None
    amount: Decimal=Field(gt=0,max_digits=15,decimal_places=2)
    operation_date: date
    note: str | None=Field(default=None,max_length=500)

class TransactionRead(TransactionCreate):
    id:int
    model_config = ConfigDict(from_attributes=True)

class SummaryRead(BaseModel):
    income:Decimal
    expense: Decimal
    net_flow:Decimal
    total_balance: Decimal