
import pandas as pd
from pathlib import Path

# --------------------------------------------------
# 1. PROJECT PATHS AND CONFIGURATION
# --------------------------------------------------

PROJECT_DIR = Path(__file__).resolve().parent.parent

RAW_DIR = PROJECT_DIR / "data" / "raw"
BATCH1_DIR = PROJECT_DIR / "data" / "batches" / "batch1"
BATCH2_DIR = PROJECT_DIR / "data" / "batches" / "batch2"

RANDOM_SEED = 42

# Create output directories if they don't exist
BATCH1_DIR.mkdir(parents=True, exist_ok=True)
BATCH2_DIR.mkdir(parents=True, exist_ok=True)


# --------------------------------------------------
# 2. LOAD ORIGINAL DATASETS
# --------------------------------------------------

orders = pd.read_csv(RAW_DIR / "olist_orders_dataset.csv")
items = pd.read_csv(RAW_DIR / "olist_order_items_dataset.csv")
payments = pd.read_csv(RAW_DIR / "olist_order_payments_dataset.csv")
customers = pd.read_csv(RAW_DIR / "olist_customers_dataset.csv")

print("Original datasets loaded successfully!")


# --------------------------------------------------
# 3. SPLIT PAYMENTS INTO 90% AND 10%
# --------------------------------------------------

batch1_payments = payments.sample(
    frac=0.90,
    random_state=RANDOM_SEED
)

batch2_payments = payments.drop(batch1_payments.index)

# Reset indexes
batch1_payments = batch1_payments.reset_index(drop=True)
batch2_payments = batch2_payments.reset_index(drop=True)


# --------------------------------------------------
# 4. PREPARE BATCH 1
# --------------------------------------------------

orders.to_csv(BATCH1_DIR / "orders.csv", index=False)
items.to_csv(BATCH1_DIR / "order_items.csv", index=False)
customers.to_csv(BATCH1_DIR / "customers.csv", index=False)

batch1_payments.to_csv(
    BATCH1_DIR / "payments.csv",
    index=False
)


# --------------------------------------------------
# 5. GENERATE 5% REPLAYED DUPLICATE PAYMENTS
# --------------------------------------------------

duplicate_count = round(len(payments) * 0.05)

duplicate_payments = batch1_payments.sample(
    n=duplicate_count,
    random_state=RANDOM_SEED
)

duplicate_payments.to_csv(
    BATCH2_DIR / "duplicate_payments.csv",
    index=False
)


# --------------------------------------------------
# 6. GENERATE 1% SYNTHETIC ORPHAN PAYMENTS
# --------------------------------------------------

orphan_count = round(len(payments) * 0.01)

orphan_payments = payments.sample(
    n=orphan_count,
    random_state=RANDOM_SEED + 1
).copy()

# Give every orphan payment a non-existent order ID
orphan_payments["order_id"] = [
    f"ORPHAN_{i:06d}" for i in range(len(orphan_payments))
]

orphan_payments.to_csv(
    BATCH2_DIR / "orphan_payments.csv",
    index=False
)


# --------------------------------------------------
# 7. GENERATE APPROXIMATELY 2% INVALID ROWS
# --------------------------------------------------

# Define 2% of the combined original source rows
total_source_rows = len(orders) + len(items) + len(payments)

invalid_total = round(total_source_rows * 0.02)

# Distribute invalid rows across three datasets
invalid_order_count = invalid_total // 3
invalid_item_count = invalid_total // 3
invalid_payment_count = (
    invalid_total - invalid_order_count - invalid_item_count
)

# Invalid order rows: malformed timestamps
invalid_orders = orders.sample(
    n=invalid_order_count,
    random_state=RANDOM_SEED + 2
).copy()

invalid_orders["order_purchase_timestamp"] = "INVALID_TIMESTAMP"


# Invalid item rows: negative prices
invalid_items = items.sample(
    n=invalid_item_count,
    random_state=RANDOM_SEED + 3
).copy()

invalid_items["price"] = -100.0


# Invalid payment rows: non-positive payment values
invalid_payments = payments.sample(
    n=invalid_payment_count,
    random_state=RANDOM_SEED + 4
).copy()

invalid_payments["payment_value"] = 0.0


# Save invalid records separately
invalid_orders.to_csv(
    BATCH2_DIR / "invalid_orders.csv",
    index=False
)

invalid_items.to_csv(
    BATCH2_DIR / "invalid_items.csv",
    index=False
)

invalid_payments.to_csv(
    BATCH2_DIR / "invalid_payments.csv",
    index=False
)


# --------------------------------------------------
# 8. SAVE DELAYED PAYMENTS IN BATCH 2
# --------------------------------------------------

batch2_payments.to_csv(
    BATCH2_DIR / "delayed_payments.csv",
    index=False
)


# --------------------------------------------------
# 9. PRINT FINAL SUMMARY
# --------------------------------------------------

print("\n========== BATCH SPLITTING SUMMARY ==========")

print("\nBATCH 1")
print("Orders:", len(orders))
print("Order Items:", len(items))
print("Customers:", len(customers))
print("Payments:", len(batch1_payments))

print("\nBATCH 2")
print("Delayed Payments:", len(batch2_payments))
print("Duplicate Payments:", len(duplicate_payments))
print("Orphan Payments:", len(orphan_payments))

print("\nInvalid Orders:", len(invalid_orders))
print("Invalid Items:", len(invalid_items))
print("Invalid Payments:", len(invalid_payments))

print("\nTotal Invalid Rows:", invalid_total)

print("\nBatch files created successfully!")
