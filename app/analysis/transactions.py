import pandas as pd
from app.database import SessionLocal
from app.models.transaction import Transaction, Account, TransactionCategory

EXCLUDE_DESCRIPTIONS = [
    "INTERNET TFR",
    "CHASE CREDIT CRDEPAY",
    "US BANK HOME MTG",
    "SYNCHRONY BANK PAYMENT",
    "WITHDRAWAL",
]

INCOME_DESCRIPTIONS = [
    "DIR DEP",
    "TAXREFUNDS",
]


def fetch_all_transactions() -> pd.DataFrame:
    db = SessionLocal()
    try:
        rows = (
            db.query(Transaction, Account, TransactionCategory)
            .join(Account, Transaction.account_id == Account.id)
            .outerjoin(TransactionCategory, TransactionCategory.transaction_id == Transaction.id)
            .filter(Transaction.dropped == False)
            .all()
        )

        data = [{
            "date": tx.date,
            "description": tx.merchant_raw,
            "amount": tx.amount,
            "status": tx.status,
            "account": acct.name,
            "institution": acct.institution,
            "account_type": acct.account_type,
            "category": cat.category if cat else None,
            "subcategory": cat.subcategory if cat else None,
        } for tx, acct, cat in rows]

    finally:
        db.close()

    df = pd.DataFrame(data)
    if not df.empty:
        df["date"] = pd.to_datetime(df["date"])
        df = df.sort_values("date").reset_index(drop=True)
    return df


def clean_transactions(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    df["category"] = df["category"].fillna("uncategorized") if "category" in df.columns else "uncategorized"

    df["amount_normalized"] = df.apply(
        lambda row: row["amount"] if row["account_type"] == "credit" else -row["amount"],
        axis=1
    )

    df["is_debit"] = df["amount_normalized"] > 0
    df["is_credit"] = df["amount_normalized"] < 0

    transfer_pattern = "|".join(EXCLUDE_DESCRIPTIONS)
    df["is_transfer"] = df["description"].str.contains(transfer_pattern, case=False, na=False)

    income_pattern = "|".join(INCOME_DESCRIPTIONS)
    df["is_income"] = df["description"].str.contains(income_pattern, case=False, na=False)

    return df


def spending_by_category(df: pd.DataFrame) -> pd.DataFrame:
    return (
        df[df["is_debit"] & ~df["is_transfer"]]
        .groupby("category")["amount_normalized"]
        .sum()
        .sort_values(ascending=False)
        .reset_index()
        .rename(columns={"amount_normalized": "total_spent"})
    )
def account_summary(df: pd.DataFrame) -> pd.DataFrame:
    debits = (
        df[df["is_debit"] & ~df["is_transfer"]]
        .groupby("account")["amount_normalized"]
        .sum()
        .rename("total_spent")
    )
    credits = (
        df[df["is_credit"] & ~df["is_transfer"]]
        .groupby("account")["amount_normalized"]
        .sum()
        .abs()
        .rename("total_received")
    )
    summary = pd.concat([debits, credits], axis=1).fillna(0)
    summary["net"] = summary["total_received"] - summary["total_spent"]
    return summary.sort_values("total_spent", ascending=False).reset_index()


def monthly_cash_flow(df: pd.DataFrame) -> pd.DataFrame:
    income_start = df[df["is_income"]]["date"].min()

    debits = (
        df[df["is_debit"] & ~df["is_transfer"] & ~df["is_income"] & (df["date"] >= income_start)]
        .groupby(pd.Grouper(key="date", freq="ME"))["amount_normalized"]
        .sum()
        .rename("total_spent")
    )
    income = (
        df[df["is_income"]]
        .groupby(pd.Grouper(key="date", freq="ME"))["amount_normalized"]
        .sum()
        .abs()
        .rename("total_income")
    )
    flow = pd.concat([debits, income], axis=1).fillna(0)
    flow["net"] = flow["total_income"] - flow["total_spent"]
    return flow.reset_index().rename(columns={"date": "month"})

def spending_over_time(df: pd.DataFrame) -> pd.DataFrame:
    return (
        df[df["is_debit"] & ~df["is_transfer"]]
        .groupby([pd.Grouper(key="date", freq="ME"), "category"])["amount_normalized"]
        .sum()
        .reset_index()
        .rename(columns={"date": "month", "amount_normalized": "total_spent"})
        .sort_values(["month", "total_spent"], ascending=[True, False])
    )


if __name__ == "__main__":
    df = fetch_all_transactions()
    df = clean_transactions(df)

    print("--- All DIR DEP / TAXREFUNDS transactions ---")
    income_mask = df["description"].str.contains("DIR DEP|TAXREFUNDS", case=False, na=False)
    print(df[income_mask][["date", "description", "amount_normalized", "account"]].sort_values("date").to_string())

    print("--- Account summary ---")
    print(account_summary(df).to_string())

    print("\n--- Monthly cash flow ---")
    print(monthly_cash_flow(df).to_string())