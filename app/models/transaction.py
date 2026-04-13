from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from datetime import datetime, UTC
from app.database import Base

class Account(Base):
    __tablename__ = "accounts"

    id = Column(Integer, primary_key=True)
    teller_account_id = Column(String, unique=True, nullable=False)
    institution = Column(String)
    name = Column(String)
    account_type = Column(String)  # checking, credit, savings
    last_synced = Column(DateTime)

    transactions = relationship("Transaction", back_populates="account")


class Transaction(Base):
    __tablename__ = "transactions"

    id = Column(Integer, primary_key=True)
    teller_transaction_id = Column(String, unique=True, nullable=False)
    account_id = Column(Integer, ForeignKey("accounts.id"))
    date = Column(DateTime, nullable=False)
    amount = Column(Float, nullable=False)
    merchant_name = Column(String)
    merchant_raw = Column(String)   # exactly as Teller returns it, never modified
    description = Column(Text)
    status = Column(String)         # pending, posted
    created_at = Column(DateTime, default=datetime.now(UTC))
    dropped = Column(Boolean, default=False, server_default="0", nullable=False)
    dropped_at = Column(DateTime, nullable=True)

    account = relationship("Account", back_populates="transactions")
    categories = relationship("TransactionCategory", back_populates="transaction")
    receipts = relationship("Receipt", back_populates="transaction")


class TransactionCategory(Base):
    __tablename__ = "transaction_categories"

    id = Column(Integer, primary_key=True)
    transaction_id = Column(Integer, ForeignKey("transactions.id"))
    category = Column(String)
    subcategory = Column(String)
    amount = Column(Float)          # portion of transaction assigned to this category
    is_split = Column(Boolean, default=False)
    ai_suggested = Column(Boolean, default=False)
    confidence_score = Column(Float)
    confirmed_by_user = Column(Boolean, default=False)
    notes = Column(Text)

    transaction = relationship("Transaction", back_populates="categories")