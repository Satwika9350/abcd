
import pandas as pd
from pathlib import Path

# Project paths
PROJECT_DIR = Path(__file__).resolve().parent.parent

RAW = PROJECT_DIR / "data" / "raw"
BATCH1 = PROJECT_DIR / "data" / "batches" / "batch1"
BATCH2 = PROJECT_DIR / "data" / "batches" / "batch2"

# Load original payment data and generated batches
original_payments = pd.read_csv(
    RAW / "olist_order_payments_dataset.csv"
)

batch1_payments = pd.read_csv(BATCH1 / "payments.csv")
delayed_payments = pd.read_csv(BATCH2 / "delayed_payments.csv")
duplicate_payments = pd.read_csv(BATCH2 / "duplicate_payments.csv")
orphan_payments = pd.read_csv(BATCH2 / "orphan_payments.csv")

orders = pd.read_csv(BATCH1 / "orders.csv")
items = pd.read_csv(BATCH1 / "order_items.csv")
customers = pd.read_csv(BATCH1 / "customers.csv")

invalid_orders = pd.read_csv(BATCH2 / "invalid_orders.csv")
invalid_items = pd.read_csv(BATCH2 / "invalid_items.csv")
invalid_payments = pd.read_csv(BATCH2 / "invalid_payments.csv")

print("\n========== BATCH VERIFICATION ==========")

# 1. Verify Batch 1
print("\n1. BATCH 1 COUNTS")

print("Orders:", len(orders))
print("Items:", len(items))
print("Customers:", len(customers))
print("Payments:", len(batch1_payments))

# 2. Verify payment split
print("\n2. PAYMENT SPLIT")

print("Original payments:", len(original_payments))
print("Batch 1 payments:", len(batch1_payments))
print("Delayed payments:", len(delayed_payments))

print(
    "Payment split correct:",
    len(batch1_payments) + len(delayed_payments)
    == len(original_payments)
)

# 3. Verify duplicates
print("\n3. DUPLICATE RECORDS")

duplicate_keys = duplicate_payments.merge(
    batch1_payments[["order_id", "payment_sequential"]],
    on=["order_id", "payment_sequential"],
    how="inner"
)

print("Replayed duplicate rows:", len(duplicate_payments))
print("Keys already present in Batch 1:", len(duplicate_keys))

# 4. Verify orphan payments
print("\n4. ORPHAN PAYMENTS")

orphan_order_ids = orphan_payments["order_id"].isin(
    orders["order_id"]
)

print("Orphan payments:", len(orphan_payments))
print("Orphan IDs not in orders:", (~orphan_order_ids).sum())

# 5. Verify invalid records
print("\n5. INVALID RECORDS")

print("Invalid order timestamps:",
      invalid_orders["order_purchase_timestamp"]
      .eq("INVALID_TIMESTAMP").sum())

print("Negative item prices:",
      (invalid_items["price"] < 0).sum())

print("Invalid payment values:",
      (invalid_payments["payment_value"] <= 0).sum())

# 6. Final summary
print("\n========== VERIFICATION COMPLETED ==========")
