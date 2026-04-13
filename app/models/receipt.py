from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Text, Boolean
from sqlalchemy.orm import relationship
from datetime import datetime
from app.database import Base

class Receipt(Base):
    __tablename__ = "receipts"

    id = Column(Integer, primary_key=True)
    transaction_id = Column(Integer, ForeignKey("transactions.id"), nullable=True)
    source = Column(String)             # email, pdf, image, manual
    raw_content = Column(Text)          # original text extracted
    parsed_items = Column(Text)         # JSON string of line items after AI parsing
    matched = Column(Boolean, default=False)
    received_at = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)

    transaction = relationship("Transaction", back_populates="receipts")