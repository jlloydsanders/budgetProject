import requests
import json
from datetime import date

CERT = ("teller/certificate.pem", "teller/private_key.pem")
BASE_URL = "https://api.teller.io"
TOKENS_FILE = "teller/teller_tokens.json"


def load_tokens(filepath=TOKENS_FILE):
    with open(filepath) as f:
        return json.load(f)

def get_account_label(account, nicknames: dict) -> str:
    """Return nickname if defined, otherwise fall back to name + last four."""
    last_four = account.get("last_four", "????")
    return nicknames.get(last_four) or f"{account['name']} (...{last_four})"

def get_accounts(access_token):
    response = requests.get(
        f"{BASE_URL}/accounts",
        auth=(access_token, ""),
        cert=CERT
    )
    response.raise_for_status()
    return response.json()


def get_balance(access_token, account_id):
    response = requests.get(
        f"{BASE_URL}/accounts/{account_id}/balances",
        auth=(access_token, ""),
        cert=CERT
    )
    response.raise_for_status()
    return response.json()


def get_transactions(access_token, account_id, start_date=None, end_date=None):
    params = {}
    if start_date:
        params["start_date"] = start_date
    if end_date:
        params["end_date"] = end_date

    response = requests.get(
        f"{BASE_URL}/accounts/{account_id}/transactions",
        auth=(access_token, ""),
        cert=CERT,
        params=params
    )
    response.raise_for_status()
    return response.json()


def runSample():
    enrollments = load_tokens()

    for enrollment in enrollments:
        access_token = enrollment["access_token"]
        institution  = enrollment["institution"]
        nicknames    = enrollment.get("account_nicknames", {})

        print(f"{'='*50}")
        print(f"Enrollment: {institution}")
        print(f"{'='*50}")

        accounts = get_accounts(access_token)

        for account in accounts:
            label = get_account_label(account, nicknames)
            balance = get_balance(access_token, account["id"])

            print(f"\n{institution} - {label} ({account['type']})")
            print(f"  Available: ${balance['available']}")
            print(f"  Ledger:    ${balance['ledger']}")

            transactions = get_transactions(
                access_token=access_token,
                account_id=account["id"],
                start_date="2026-03-20",
                end_date="2026-03-27"
            )

            for tx in transactions:
                print(f"  {tx['date']}  {tx['description']:<40}  ${tx['amount']}")

        print()


if __name__ == "__main__":
    runSample()