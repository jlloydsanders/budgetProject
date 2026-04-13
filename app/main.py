from fastapi import FastAPI
from app.routers import accounts, transactions, budget

app = FastAPI(
    title="Budget API",
    description="Personal budget tracking API",
    version="0.1.0"
)

app.include_router(accounts.router)
app.include_router(transactions.router)
app.include_router(budget.router)

@app.get("/health")
def health():
    return {"status": "ok"}