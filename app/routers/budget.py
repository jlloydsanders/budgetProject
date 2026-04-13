from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.budget import BudgetPeriod
from app.schemas.base import BudgetPeriodOut, BudgetPeriodCreate

router = APIRouter(prefix="/budget", tags=["Budget"])

@router.get("/periods", response_model=list[BudgetPeriodOut])
def list_periods(db: Session = Depends(get_db)):
    return db.query(BudgetPeriod).order_by(BudgetPeriod.start_date.desc()).all()

@router.post("/periods", response_model=BudgetPeriodOut)
def create_period(payload: BudgetPeriodCreate, db: Session = Depends(get_db)):
    period = BudgetPeriod(
        name=payload.name,
        start_date=payload.start_date,
        end_date=payload.end_date,
        status="draft"
    )
    db.add(period)
    db.commit()
    db.refresh(period)
    return period