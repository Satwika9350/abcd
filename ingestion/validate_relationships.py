
import pandas as pd
from pathlib import Path

# Project paths
PROJECT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_DIR / "data" / "raw"

# Read datasets
orders = pd.read_csv(DATA_DIR / "olist_orders_dataset.csv")
items = pd.read_csv(DATA_DIR / "olist_order_items_dataset.csv")
payments = pd.read_csv(DATA_DIR / "olist_order_payments_dataset.csv")
customers = pd.read_csv(DATA_DIR / "olist_customers_dataset.csv")

print("\n========== NATURAL KEY CHECKS ==========")

# Check uniqueness of natural keys
checks = {
    "Orders": orders.duplicated(["order_id"]).sum(),
    "Order Items": items.duplicated(
        ["order_id", "order_item_id"]
    ).sum(),
    "Payments": payments.duplicated(
        ["order_id", "payment_sequential"]
    ).sum(),
    "Customers": customers.duplicated(["customer_id"]).sum()
}

for name, count in checks.items():
    print(f"{name} duplicate keys: {count}")

print("\n========== RELATIONSHIP CHECKS ==========")

# Orders without matching customers
missing_customers = (
    ~orders["customer_id"].isin(customers["customer_id"])
).sum()

# Order items without matching orders
orphan_items = (
    ~items["order_id"].isin(orders["order_id"])
).sum()

# Payments without matching orders
orphan_payments = (
    ~payments["order_id"].isin(orders["order_id"])
).sum()

print("Orders without customers:", missing_customers)
print("Order items without orders:", orphan_items)
print("Payments without orders:", orphan_payments)

print("\n========== DATASET CHECK COMPLETED ==========")
