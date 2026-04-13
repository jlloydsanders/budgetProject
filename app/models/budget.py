from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from app.database import Base

class Category(Base):
    __tablename__ = "categories"

    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False, unique=True)
    parent_category = Column(String)        # e.g. "Food" is parent of "Groceries"
    is_discretionary = Column(Boolean, default=True)
    budget_default_amount = Column(Float)   # seed amount when creating new periods

    budget_lines = relationship("BudgetLine", back_populates="category")


class BudgetPeriod(Base):
    __tablename__ = "budget_periods"

    id = Column(Integer, primary_key=True)
    name = Column(String)                   # e.g. "April 2025"
    start_date = Column(DateTime, nullable=False)
    end_date = Column(DateTime, nullable=False)
    status = Column(String, default="draft") # draft, active, closed

    budget_lines = relationship("BudgetLine", back_populates="period")


class BudgetLine(Base):
    __tablename__ = "budget_lines"

    id = Column(Integer, primary_key=True)
    period_id = Column(Integer, ForeignKey("budget_periods.id"))
    category_id = Column(Integer, ForeignKey("categories.id"))
    planned_amount = Column(Float)
    notes = Column(Text)

    period = relationship("BudgetPeriod", back_populates="budget_lines")
    category = relationship("Category", back_populates="budget_lines")