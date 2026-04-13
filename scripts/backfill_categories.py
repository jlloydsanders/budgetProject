"""
Backfill TransactionCategory from Teller API for all transactions
that don't already have a category assigned.
"""
import json
import requests
import logging
from pathlib import Path
from datetime import datetime
from sqlalchemy.orm import Session
from app.database import SessionLocal
from app.models.transaction import Transaction, TransactionCategory

ROOT = Path(__file__).parent.parent
CERT = (str(ROOT / "teller/certificate.pem"), str(ROOT / "teller/private_key.pem"))
TOKENS_FILE = ROOT / "teller/teller_tokens.json"
BASE_URL = "https://api.teller.io"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)s  %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)
log = logging.getLogger(__name__)


def load_tokens() -> list:
    with open(TOKENS_FILE) as f:
        return json.load(f)


def fetch_transactions(access_token: str, account_id: str) -> list:
    r = requests.get(
        f"{BASE_URL}/accounts/{account_id}/transactions",
        auth=(access_token, ""),
        cert=CERT
    )
    r.raise_for_status()
    return r.json()


def fetch_accounts(access_token: str) -> list:
    r = requests.get(
        f"{BASE_URL}/accounts",
        auth=(access_token, ""),
        cert=CERT
    )
    r.raise_for_status()
    return r.json()


def backfill():
    db: Session = SessionLocal()
    enrollments = load_tokens()

    total_backfilled = 0
    total_skipped = 0
    total_no_category = 0

    try:
        for enrollment in enrollments:
            access_token = enrollment["access_token"]
            institution  = enrollment["institution"]
            log.info(f"{'='*50}")
            log.info(f"Backfilling: {institution}")
            log.info(f"{'='*50}")

            for account in fetch_accounts(access_token):
                log.info(f"  Account: {account['id']}")
                raw_txs = fetch_transactions(access_token, account["id"])
                log.info(f"  {len(raw_txs)} transactions returned from Teller")

                # Build lookup of teller_id -> raw tx
                teller_lookup = {tx["id"]: tx for tx in raw_txs}

                # Find all DB transactions for this account with no category
                uncategorized = (
                    db.query(Transaction)
                    .filter(Transaction.dropped == False)
                    .filter(~Transaction.categories.any())
                    .all()
                )
                log.info(f"  {len(uncategorized)} transactions missing categories")

                for db_tx in uncategorized:
                    raw = teller_lookup.get(db_tx.teller_transaction_id)

                    if raw is None:
                        total_skipped += 1
                        continue

                    teller_category = (raw.get("details") or {}).get("category")

                    if not teller_category:
                        total_no_category += 1
                        continue

                    cat = TransactionCategory(
                        transaction_id=db_tx.id,
                        category=teller_category,
                        amount=db_tx.amount,
                        ai_suggested=False,
                        confirmed_by_user=False,
                    )
                    db.add(cat)
                    total_backfilled += 1

                db.commit()

    except Exception as e:
        db.rollback()
        log.error(f"Backfill failed: {e}")
        raise
    finally:
        db.close()

    log.info(f"\n{'='*50}")
    log.info(f"Backfill complete — {total_backfilled} categorized | {total_no_category} no category from Teller | {total_skipped} not found in Teller response")
    log.info(f"{'='*50}")


if __name__ == "__main__":
    backfill()