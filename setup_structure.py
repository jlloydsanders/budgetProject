# run from inside budgetProject/
import os

folders = [
    "app/models",
    "app/schemas",
    "data",
    "alembic",
]

files = [
    "app/__init__.py",
    "app/database.py",
    "app/models/__init__.py",
    "app/models/transaction.py",
    "app/models/budget.py",
    "app/models/recurring.py",
    "app/models/receipt.py",
    "app/schemas/__init__.py",
    "main.py",
]

for folder in folders:
    os.makedirs(folder, exist_ok=True)
    print(f"Created folder: {folder}")

for file in files:
    if not os.path.exists(file):
        open(file, 'w').close()
        print(f"Created file: {file}")
    else:
        print(f"Skipped (exists): {file}")

print("\nDone! Structure created.")