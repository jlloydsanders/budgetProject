from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from typing import Optional
from datetime import datetime
from app.database import get_db
from app.models.transaction import Transaction
from app.schemas.base import TransactionOut

router = APIRouter(prefix="/transactions", tags=["Transactions"])

@router.get("/", response_model=list[TransactionOut])
def list_transactions(
    account_id: Optional[int] = Query(None, description="Filter by account"),
    from_date:  Optional[str] = Query(None, description="Start date YYYY-MM-DD"),
    to_date:    Optional[str] = Query(None, description="End date YYYY-MM-DD"),
    status:     Optional[str] = Query(None, description="pending or posted"),
    dropped:    Optional[bool] = Query(False, description="Include dropped transactions"),
    limit:      int = Query(100, description="Max records to return"),
    db: Session = Depends(get_db)
):
    q = db.query(Transaction)

    if account_id:
        q = q.filter(Transaction.account_id == account_id)
    if from_date:
        q = q.filter(Transaction.date >= datetime.strptime(from_date, "%Y-%m-%d"))
    if to_date:
        q = q.filter(Transaction.date <= datetime.strptime(to_date, "%Y-%m-%d"))
    if status:
        q = q.filter(Transaction.status == status)
    if not dropped:
        q = q.filter(Transaction.dropped == False)

    return q.order_by(Transaction.date.desc()).limit(limit).all()


@router.get("/{transaction_id}", response_model=TransactionOut)
def get_transaction(transaction_id: int, db: Session = Depends(get_db)):
    return db.query(Transaction).filter(Transaction.id == transaction_id).first()