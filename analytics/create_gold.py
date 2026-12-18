
import boto3
import pandas as pd
from io import BytesIO, StringIO

# AWS configuration
BUCKET_NAME = "chrono-satwika2026"

session = boto3.Session(profile_name="chronosledger")
s3 = session.client("s3")


# Read cleaned CSV files from Silver
def read_csv_from_s3(key):
    response = s3.get_object(
        Bucket=BUCKET_NAME,
        Key=key
    )
    return pd.read_csv(BytesIO(response["Body"].read()))


orders = read_csv_from_s3("silver/orders.csv")
order_items = read_csv_from_s3("silver/order_items.csv")
payments = read_csv_from_s3("silver/payments.csv")
customers = read_csv_from_s3("silver/customers.csv")

print("Successfully loaded Silver data!")

print("Orders:", orders.shape)
print("Order Items:", order_items.shape)
print("Payments:", payments.shape)
print("Customers:", customers.shape)

# ---------------------------------
# Business KPI calculations
# ---------------------------------

# Total revenue from order items
total_revenue = order_items["price"].sum()

# Total number of unique orders
total_orders = orders["order_id"].nunique()

# Average order value
average_order_value = total_revenue / total_orders

# Total number of customers
total_customers = customers["customer_unique_id"].nunique()

print("\n========== BUSINESS KPIs ==========")

print(f"Total Revenue: R$ {total_revenue:,.2f}")
print(f"Total Orders: {total_orders:,}")
print(f"Average Order Value: R$ {average_order_value:,.2f}")
print(f"Total Customers: {total_customers:,}")
# -----------------------------
# Monthly Revenue Analysis
# -----------------------------

# Convert purchase timestamp into datetime
orders["order_purchase_timestamp"] = pd.to_datetime(
    orders["order_purchase_timestamp"],
    errors="coerce"
)

# Calculate revenue for each order
order_revenue = order_items.groupby("order_id")["price"].sum().reset_index()

# Connect order dates with revenue
monthly_data = orders[
    ["order_id", "order_purchase_timestamp"]
].merge(order_revenue, on="order_id", how="inner")

# Extract month and calculate revenue
monthly_data["month"] = (
    monthly_data["order_purchase_timestamp"].dt.to_period("M").astype(str)
)

monthly_revenue = (
    monthly_data.groupby("month")["price"]
    .sum()
    .reset_index(name="total_revenue")
)

print("\nMONTHLY REVENUE")
print(monthly_revenue)

# Save results to Gold layer in S3
s3.put_object(
    Bucket=BUCKET_NAME,
    Key="gold/monthly_revenue.csv",
    Body=monthly_revenue.to_csv(index=False)
)

print("\nMonthly revenue saved to S3 Gold layer!")
# -----------------------------
# Payment Method Analysis
# -----------------------------

payment_analysis = (
    payments.groupby("payment_type")
    .agg(
        total_transactions=("payment_value", "count"),
        total_payment=("payment_value", "sum"),
        average_payment=("payment_value", "mean")
    )
    .reset_index()
)

print("\nPAYMENT METHOD ANALYSIS")
print(payment_analysis)

# Save to Gold layer in S3
s3.put_object(
    Bucket=BUCKET_NAME,
    Key="gold/payment_method_analysis.csv",
    Body=payment_analysis.to_csv(index=False)
)

print("\nPayment method analysis saved to S3!")