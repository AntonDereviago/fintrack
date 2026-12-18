from datetime import datetime
from decimal import Decimal

from sqlalchemy import String, Text, DateTime, Identity, func, ForeignKey, Numeric, UniqueConstraint, text, CheckConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


class User(Base):
    __tablename__ = 'users'
    id: Mapped[int] = mapped_column(Identity(always=True), primary_key=True)
    nickname: Mapped[str | None] = mapped_column(String(45), nullable = True)    
    email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    password_hash: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    accounts: Mapped[list["Account"]] = relationship(
    back_populates="user"
)


class Account(Base):
    __tablename__ = 'accounts'

    __table_args__ = (
        UniqueConstraint("user_id", "name", name="uq_accounts_user_name"),
    )
    id: Mapped[int] = mapped_column(Identity(always=True), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    opening_balance: Mapped[Decimal] = mapped_column(Numeric(18,2), nullable=False, server_default=text('0'))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    user: Mapped["User"] = relationship(
    back_populates="accounts"
    )
    transactions: Mapped[list["Transaction"]] = relationship(
        back_populates="account",
        passive_deletes='all'
    )


class Transaction(Base):
    __tablename__ = 'transactions'
    __table_args__ = (
    CheckConstraint("amount > 0", name="ck_transactions_amount"),
    CheckConstraint(
        "type IN ('deposit', 'withdrawal')",
        name="ck_transactions_type"
    ),
)
    id: Mapped[int] = mapped_column(Identity(always=True), primary_key=True)
    account_id: Mapped[int] = mapped_column(ForeignKey("accounts.id", ondelete='RESTRICT'), nullable=False, index=True)
    type: Mapped[str] = mapped_column(String(10), nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(18,2), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    account: Mapped["Account"] = relationship(
        back_populates="transactions"
    )