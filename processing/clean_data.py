
import boto3
import pandas as pd
from io import BytesIO

# AWS configuration
BUCKET_NAME = "chrono-satwika2026"

# Connect using the IAM profile we created
session = boto3.Session(profile_name="chronosledger")
s3 = session.client("s3")


# Function to read a CSV file directly from S3
def read_csv_from_s3(key):
    response = s3.get_object(
        Bucket=BUCKET_NAME,
        Key=key
    )

    return pd.read_csv(BytesIO(response["Body"].read()))


# Read original datasets from Batch 1
orders = read_csv_from_s3("bronze/batch1/orders.csv")
order_items = read_csv_from_s3("bronze/batch1/order_items.csv")
payments = read_csv_from_s3("bronze/batch1/payments.csv")
customers = read_csv_from_s3("bronze/batch1/customers.csv")


# Display dataset sizes
print("Successfully loaded data from S3!")

print("Orders:", orders.shape)
print("Order Items:", order_items.shape)
print("Payments:", payments.shape)
print("Customers:", customers.shape)





# ---------------------------------
# Combine payments from both batches
# ---------------------------------

delayed_payments = read_csv_from_s3(
    "bronze/batch2/delayed_payments.csv"
)

batch2_duplicates = read_csv_from_s3(
    "bronze/batch2/duplicate_payments.csv"
)

# Combine original, delayed and duplicate records
all_payments = pd.concat(
    [payments, delayed_payments, batch2_duplicates],
    ignore_index=True
)

print("\nPayment Batch Analysis")
print("Batch 1 payments:", len(payments))
print("Delayed payments:", len(delayed_payments))
print("Duplicate records received:", len(batch2_duplicates))
print("Combined payments:", len(all_payments))


# ---------------------------------
# Detect duplicate payments
# ---------------------------------

duplicate_mask = all_payments.duplicated(
    subset=["order_id", "payment_sequential"],
    keep="first"
)

duplicate_payments = all_payments[duplicate_mask].copy()

clean_payments = all_payments[~duplicate_mask].copy()

print("\nDuplicate Payment Analysis")
print("Duplicate records:", len(duplicate_payments))
print("Clean payment records:", len(clean_payments))

# ---------------------------------
# Detect invalid payments
# ---------------------------------

invalid_payment_batch = read_csv_from_s3(
    "bronze/batch2/invalid_payments.csv"
)

invalid_payment_mask = (
    invalid_payment_batch["payment_value"] <= 0
)

invalid_payment_records = invalid_payment_batch[
    invalid_payment_mask
].copy()

valid_payment_records = invalid_payment_batch[
    ~invalid_payment_mask
].copy()

print("\nInvalid Payment Analysis")
print("Incoming payment records:", len(invalid_payment_batch))
print("Invalid payments:", len(invalid_payment_records))
print("Valid payments:", len(valid_payment_records))

# ---------------------------------
# Detect orphan payments
# ---------------------------------

orphan_payment_batch = read_csv_from_s3(
    "bronze/batch2/orphan_payments.csv"
)

# Get all valid order IDs
valid_order_ids = set(orders["order_id"])

# Check whether each payment has a matching order
orphan_mask = ~orphan_payment_batch["order_id"].isin(
    valid_order_ids
)

orphan_records = orphan_payment_batch[orphan_mask].copy()

matched_records = orphan_payment_batch[~orphan_mask].copy()

print("\nOrphan Payment Analysis")
print("Incoming records:", len(orphan_payment_batch))
print("Orphan payments:", len(orphan_records))
print("Matched payments:", len(matched_records))

# ---------------------------------
# Detect invalid orders
# ---------------------------------

invalid_order_batch = read_csv_from_s3(
    "bronze/batch2/invalid_orders.csv"
)

parsed_dates = pd.to_datetime(
    invalid_order_batch["order_purchase_timestamp"],
    errors="coerce"
)

invalid_order_records = invalid_order_batch[
    parsed_dates.isna()
].copy()

print("\nInvalid Order Analysis")
print("Incoming orders:", len(invalid_order_batch))
print("Invalid timestamps:", len(invalid_order_records))


# ---------------------------------
# Detect invalid order items
# ---------------------------------

invalid_item_batch = read_csv_from_s3(
    "bronze/batch2/invalid_items.csv"
)

invalid_item_records = invalid_item_batch[
    invalid_item_batch["price"] <= 0
].copy()

print("\nInvalid Order Item Analysis")
print("Incoming items:", len(invalid_item_batch))
print("Invalid prices:", len(invalid_item_records))

# ---------------------------------
# Save rejected records to S3 Quarantine
# ---------------------------------

from io import StringIO

def save_to_s3(df, key):
    csv_buffer = StringIO()
    df.to_csv(csv_buffer, index=False)

    s3.put_object(
        Bucket=BUCKET_NAME,
        Key=key,
        Body=csv_buffer.getvalue()
    )

    print(f"Saved {len(df)} records to {key}")


# Save each category separately
save_to_s3(
    duplicate_payments,
    "quarantine/duplicate_payments.csv"
)

save_to_s3(
    invalid_payment_records,
    "quarantine/invalid_payments.csv"
)

save_to_s3(
    orphan_records,
    "quarantine/orphan_payments.csv"
)

save_to_s3(
    invalid_order_records,
    "quarantine/invalid_orders.csv"
)

save_to_s3(
    invalid_item_records,
    "quarantine/invalid_items.csv"
)

print("\nQuarantine storage completed!")

# ---------------------------------
# Save cleaned datasets to Silver
# ---------------------------------

print("\nSaving clean datasets to Silver...")

save_to_s3(
    orders,
    "silver/orders.csv"
)

save_to_s3(
    order_items,
    "silver/order_items.csv"
)

save_to_s3(
    customers,
    "silver/customers.csv"
)

save_to_s3(
    clean_payments,
    "silver/payments.csv"
)

print("\nSilver layer storage completed!")
