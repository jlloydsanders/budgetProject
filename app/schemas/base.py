from pydantic import BaseModel
from datetime import datetime
from typing import Optional

# ── Account schemas ───────────────────────────────────────────────────────────

class AccountOut(BaseModel):
    id: int
    teller_account_id: str
    institution: str
    name: str
    account_type: Optional[str]
    last_synced: Optional[datetime]

    model_config = {"from_attributes": True}


# ── Transaction schemas ───────────────────────────────────────────────────────

class TransactionOut(BaseModel):
    id: int
    teller_transaction_id: str
    account_id: int
    date: datetime
    amount: float
    merchant_name: Optional[str]
    merchant_raw: Optional[str]
    description: Optional[str]
    status: str
    dropped: bool

    model_config = {"from_attributes": True}


# ── Budget schemas ────────────────────────────────────────────────────────────

class BudgetPeriodOut(BaseModel):
    id: int
    name: Optional[str]
    start_date: datetime
    end_date: datetime
    status: str

    model_config = {"from_attributes": True}


class BudgetPeriodCreate(BaseModel):
    name: str
    start_date: datetime
    end_date: datetime