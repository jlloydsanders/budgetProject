from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, ForeignKey, Text
from app.database import Base

class RecurringItem(Base):
    __tablename__ = "recurring_items"

    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)       # "Oil Change", "Car Registration"
    category_id = Column(Integer, ForeignKey("categories.id"))
    amount = Column(Float)
    frequency_type = Column(String)             # monthly, quarterly, annual, custom
    frequency_days = Column(Integer)            # used when frequency_type = custom
    last_occurred = Column(DateTime)
    next_expected = Column(DateTime)
    active = Column(Boolean, default=True)
    notes = Column(Text)