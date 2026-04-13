import requests
import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from sqlalchemy.orm import Session
from app.database import SessionLocal
from app.models.transaction import Account, Transaction, TransactionCategory

# ── Paths ────────────────────────────────────────────────────────────────────
ROOT = Path(__file__).parent.parent.parent
CERT = (str(ROOT / "teller/certificate.pem"), str(ROOT / "teller/private_key.pem"))
TOKENS_FILE = ROOT / "teller/teller_tokens.json"
BASE_URL = "https://api.teller.io"

# ── Logging ──────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)s  %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)
log = logging.getLogger(__name__)


# ── Teller API calls ──────────────────────────────────────────────────────────

def load_tokens() -> list:
    with open(TOKENS_FILE) as f:
        return json.load(f)


def fetch_accounts(access_token: str) -> list:
    r = requests.get(
        f"{BASE_URL}/accounts",
        auth=(access_token, ""),
        cert=CERT
    )
    r.raise_for_status()
    return r.json()


def fetch_transactions(access_token: str, account_id: str, from_date: str = None) -> list:
    r = requests.get(
        f"{BASE_URL}/accounts/{account_id}/transactions",
        auth=(access_token, ""),
        cert=CERT,
        params={"from_date": from_date} if from_date else {}
    )
    r.raise_for_status()
    return r.json()


# ── Helpers ───────────────────────────────────────────────────────────────────

def now_utc() -> datetime:
    """Timezone-aware UTC now — replaces deprecated datetime.utcnow()."""
    return datetime.now(timezone.utc)


def get_last_sync_date(db: Session, account_db_id: int) -> str | None:
    """
    Returns the date of the most recent non-dropped transaction for this account,
    or None if no transactions exist yet (triggers full historical pull).
    """
    latest = (
        db.query(Transaction)
        .filter_by(account_id=account_db_id, dropped=False)
        .order_by(Transaction.date.desc())
        .first()
    )
    return latest.date.strftime("%Y-%m-%d") if latest else None


# ── Reconcile pending ─────────────────────────────────────────────────────────

def reconcile_pending(db: Session, account_db_id: int, raw_txs: list) -> dict:
    """
    Compare pending transactions in DB against current Teller response.

    For each pending DB transaction:
      - Still in Teller response → check for amount/status changes, update if needed
      - Gone from Teller response → mark as dropped

    Returns a summary dict for logging.
    """
    # Build a lookup of teller_id → raw transaction from the current API response
    teller_ids_in_response = {tx["id"]: tx for tx in raw_txs}

    # Fetch all pending transactions for this account from DB
    pending_in_db = (
        db.query(Transaction)
        .filter_by(account_id=account_db_id, status="pending", dropped=False)
        .all()
    )

    updated = 0
    dropped = 0

    for db_tx in pending_in_db:
        raw = teller_ids_in_response.get(db_tx.teller_transaction_id)

        if raw is None:
            # Transaction is gone from Teller — mark as dropped
            db_tx.dropped = True
            db_tx.dropped_at = now_utc()
            dropped += 1
            log.info(f"  DROPPED: {db_tx.teller_transaction_id} "
                     f"({db_tx.merchant_raw}, ${db_tx.amount})")

        else:
            # Transaction still exists — check if amount or status changed
            changes = []
            new_amount = float(raw["amount"])
            new_status = raw.get("status", "posted")

            if db_tx.amount != new_amount:
                changes.append(f"amount ${db_tx.amount} → ${new_amount}")
                db_tx.amount = new_amount

            if db_tx.status != new_status:
                changes.append(f"status {db_tx.status} → {new_status}")
                db_tx.status = new_status

            if changes:
                updated += 1
                log.info(f"  UPDATED: {db_tx.merchant_raw} — {', '.join(changes)}")

    return {"dropped": dropped, "updated": updated}


# ── Database upserts ──────────────────────────────────────────────────────────

def upsert_account(db: Session, raw: dict, institution: str, nicknames: dict) -> Account:
    """Insert account if new, update last_synced if existing."""
    account = db.query(Account).filter_by(
        teller_account_id=raw["id"]
    ).first()

    last_four = raw.get("last_four", "")
    display_name = nicknames.get(last_four) or f"{raw['name']} (...{last_four})"

    if not account:
        account = Account(
            teller_account_id=raw["id"],
            institution=institution,
            name=display_name,
            account_type=raw.get("type"),
            last_synced=now_utc()
        )
        db.add(account)
        db.flush()
        log.info(f"  NEW account: {display_name}")
    else:
        account.last_synced = now_utc()
        log.info(f"  EXISTING account: {display_name} — updating last_synced")

    return account


def upsert_transaction(db: Session, raw: dict, account_id: int) -> bool:
    exists = db.query(Transaction).filter_by(
        teller_transaction_id=raw["id"]
    ).first()

    if exists:
        return False

    details      = raw.get("details") or {}
    counterparty = details.get("counterparty") or {}
    merchant_name = counterparty.get("name")
    teller_category = details.get("category")

    tx = Transaction(
        teller_transaction_id=raw["id"],
        account_id=account_id,
        date=datetime.strptime(raw["date"], "%Y-%m-%d"),
        amount=float(raw["amount"]),
        merchant_name=merchant_name,
        merchant_raw=raw.get("description"),
        description=raw.get("description"),
        status=raw.get("status", "posted"),
        dropped=False,
    )
    db.add(tx)
    db.flush()  # get tx.id before inserting category

    if teller_category:
        cat = TransactionCategory(
            transaction_id=tx.id,
            category=teller_category,
            amount=float(raw["amount"]),
            ai_suggested=False,
            confirmed_by_user=False,
        )
        db.add(cat)

    return True


# ── Main sync ─────────────────────────────────────────────────────────────────

def run_sync():
    enrollments = load_tokens()
    db: Session = SessionLocal()

    total_new      = 0
    total_updated  = 0
    total_dropped  = 0
    total_accounts = 0

    try:
        for enrollment in enrollments:
            access_token = enrollment["access_token"]
            institution  = enrollment["institution"]
            nicknames    = enrollment.get("account_nicknames", {})

            log.info(f"{'='*50}")
            log.info(f"Syncing: {institution}")
            log.info(f"{'='*50}")

            raw_accounts = fetch_accounts(access_token)

            for raw_account in raw_accounts:
                # 1. Upsert the account record
                account = upsert_account(db, raw_account, institution, nicknames)
                db.commit()
                total_accounts += 1

                # 2. Determine date range for fetch
                from_date = get_last_sync_date(db, account.id)
                if from_date:
                    log.info(f"  Fetching transactions since {from_date}")
                else:
                    log.info(f"  First sync — fetching full history")

                # 3. Fetch from Teller
                raw_txs = fetch_transactions(access_token, raw_account["id"], from_date)
                log.info(f"  {len(raw_txs)} transactions returned from Teller")

                # 4. Reconcile pending — must run BEFORE upsert
                #    so dropped/updated pendings are handled first
                reconcile_summary = reconcile_pending(db, account.id, raw_txs)
                total_dropped += reconcile_summary["dropped"]
                total_updated += reconcile_summary["updated"]

                # 5. Upsert new transactions
                new_count = 0
                for raw_tx in raw_txs:
                    is_new = upsert_transaction(db, raw_tx, account.id)
                    if is_new:
                        new_count += 1

                db.commit()
                total_new += new_count
                log.info(
                    f"  Summary → {new_count} new | "
                    f"{reconcile_summary['updated']} updated | "
                    f"{reconcile_summary['dropped']} dropped"
                )

    except Exception as e:
        db.rollback()
        log.error(f"Sync failed: {e}")
        raise
    finally:
        db.close()

    log.info(f"\n{'='*50}")
    log.info(
        f"Sync complete — {total_accounts} accounts | "
        f"{total_new} new | {total_updated} updated | {total_dropped} dropped"
    )
    log.info(f"{'='*50}")


if __name__ == "__main__":
    run_sync()