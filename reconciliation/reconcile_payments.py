import boto3
import pandas as pd
from io import BytesIO

# AWS configuration
BUCKET_NAME = "chrono-satwika2026"

session = boto3.Session(profile_name="chronosledger")
s3 = session.client("s3")


# Read CSV from S3
def read_csv_from_s3(key):
    response = s3.get_object(
        Bucket=BUCKET_NAME,
        Key=key
    )
    return pd.read_csv(BytesIO(response["Body"].read()))


# Load Silver data
orders = read_csv_from_s3("silver/orders.csv")
order_items = read_csv_from_s3("silver/order_items.csv")
payments = read_csv_from_s3("silver/payments.csv")

print("Silver data loaded successfully!")


# 1. Calculate expected amount for each order
order_items["expected_amount"] = (
    order_items["price"] + order_items["freight_value"]
)

expected = (
    order_items.groupby("order_id")["expected_amount"]
    .sum()
    .reset_index()
)


# 2. Calculate actual payment for each order
actual = (
    payments.groupby("order_id")["payment_value"]
    .sum()
    .reset_index(name="actual_amount")
)


# 3. Compare expected and actual amounts
reconciliation = (
    orders[["order_id"]]
    .merge(expected, on="order_id", how="left")
    .merge(actual, on="order_id", how="left")
)

reconciliation["expected_amount"] = (
    reconciliation["expected_amount"].fillna(0)
)

reconciliation["actual_amount"] = (
    reconciliation["actual_amount"].fillna(0)
)


# 4. Classify each order
reconciliation["status"] = "MATCHED"

reconciliation.loc[
    reconciliation["actual_amount"] == 0,
    "status"
] = "MISSING_PAYMENT"

reconciliation.loc[
    (reconciliation["actual_amount"] != 0)
    & (
        (reconciliation["expected_amount"]
         - reconciliation["actual_amount"]).abs() > 0.01
    ),
    "status"
] = "MISMATCHED"


# 5. Display summary
print("\nRECONCILIATION SUMMARY")
print(reconciliation["status"].value_counts())

print("\nSample reconciliation records:")
print(reconciliation.head(10))


# 6. Save results to S3 Gold
s3.put_object(
    Bucket=BUCKET_NAME,
    Key="gold/reconciliation_results.csv",
    Body=reconciliation.to_csv(index=False)
)

print("\nReconciliation results saved to S3 Gold!")