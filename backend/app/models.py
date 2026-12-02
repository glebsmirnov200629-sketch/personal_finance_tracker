from datetime import date
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    Date,
    ForeignKey,
    Identity,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
)

from sqlalchemy.orm import Mapped,mapped_column
from app.db import Base

class Account(Base):
    __tablename__ = "accounts"

    id: Mapped[int]=mapped_column(Integer,Identity(),primary_key=True)
    name: Mapped[str]=mapped_column(String(100),nullable=False,unique=True)
    kind: Mapped[str]=mapped_column(String(20),nullable=False)
    opening_balance: Mapped[Decimal]=mapped_column(Numeric(15,2),nullable=False,server_default="0")

    __table_args__ =(
        CheckConstraint(
            "kind IN ('card','cash','savings','deposit','investment')",
            name="ck_accounts_kind",
        ),
    )

class Category(Base):
    __tablename__="categories"
    id: Mapped[int]=mapped_column(Integer,Identity(),primary_key=True)
    name: Mapped[str]=mapped_column(String(100),nullable=False)
    kind: Mapped[str]=mapped_column(String(10),nullable=False)

    __table_args__=(
        CheckConstraint("kind IN ('income','expense')",name="ck_categories_kind"),
        UniqueConstraint("name","kind",name="uq_category_name_kind"),
    )

class Trasaction(Base):
    __tablename__="transaction"

    id: Mapped[int]=mapped_column(Integer,Identity(),primary_key=True)
    kind:Mapped[str]=mapped_column(String(10),nullable=False)
    from_account_id: Mapped[int | None]=mapped_column(
        ForeignKey("accounts.id"), nullable=True
    )
    to_account_id: Mapped[int | None]=mapped_column(
        ForeignKey("accounts.id"),nullable=True
    )
    category_id: Mapped[int | None] = mapped_column(
        ForeignKey("categories.id"),nullable=True
    )
    amount: Mapped[Decimal] = mapped_column(Numeric(15,2),nullable=False)
    operation_date: Mapped[date]=mapped_column(Date, nullable=False)
    note: Mapped[str | None]=mapped_column(String(500),nullable=True)

    __table_args__=(
        CheckConstraint("amount > 0",name="ck_transactions_positive_amount"),
        CheckConstraint(
            "(kind='income' AND from_account_id IS NULL "
            "AND to_account_id IS NOT NULL AND category_id IS NOT NULL) OR"
            "(kind='expense' AND from_account_id IS NOT NULL "
            "AND to_account_id IS NULL AND category_id IS NOT NULL) OR "
            "(kind='transfer' AND from_account_id IS NOT NULL "
            "AND to_account_id IS NOT NULL AND category_id IS NULL "
            "AND from_account_id <> to_account_id)",
            name="ck_transactions_shape",
        ),
    )
