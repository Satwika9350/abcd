import boto3
import pandas as pd
from io import BytesIO

# AWS configuration
BUCKET_NAME = "chrono-satwika2026"

session = boto3.Session(profile_name="chronosledger")
s3 = session.client("s3")

# Read orders data from S3 Silver layer
response = s3.get_object(
    Bucket=BUCKET_NAME,
    Key="silver/orders.csv"
)

orders = pd.read_csv(BytesIO(response["Body"].read()))

print("Successfully loaded orders from S3!")
print("Orders:", orders.shape)
print(orders.head())
# Convert date columns into datetime format
orders["order_delivered_customer_date"] = pd.to_datetime(
    orders["order_delivered_customer_date"],
    errors="coerce"
)

orders["order_estimated_delivery_date"] = pd.to_datetime(
    orders["order_estimated_delivery_date"],
    errors="coerce"
)

# Remove orders that have not been delivered
delivered_orders = orders.dropna(
    subset=[
        "order_delivered_customer_date",
        "order_estimated_delivery_date"
    ]
).copy()

# Calculate actual delivery time in days
delivered_orders["actual_delivery_days"] = (
    delivered_orders["order_delivered_customer_date"]
    - pd.to_datetime(delivered_orders["order_purchase_timestamp"])
).dt.days

# Check whether the order was delivered late
delivered_orders["delivery_status"] = (
    delivered_orders["order_delivered_customer_date"]
    > delivered_orders["order_estimated_delivery_date"]
).map({
    True: "Late",
    False: "On Time"
})

# Calculate delivery KPIs
total_delivered = len(delivered_orders)
late_orders = (delivered_orders["delivery_status"] == "Late").sum()
on_time_orders = total_delivered - late_orders

on_time_percentage = (on_time_orders / total_delivered) * 100
late_percentage = (late_orders / total_delivered) * 100

print("\n========== DELIVERY SLA ANALYSIS ==========")
print("Total Delivered Orders:", total_delivered)
print("On-Time Orders:", on_time_orders)
print("Late Orders:", late_orders)
print(f"On-Time Delivery %: {on_time_percentage:.2f}%")
print(f"Late Delivery %: {late_percentage:.2f}%")
# Create delivery SLA summary
delivery_summary = pd.DataFrame([{
    "total_delivered_orders": total_delivered,
    "on_time_orders": on_time_orders,
    "late_orders": late_orders,
    "on_time_percentage": round(on_time_percentage, 2),
    "late_percentage": round(late_percentage, 2)
}])

# Save detailed delivery records to S3 Gold
s3.put_object(
    Bucket=BUCKET_NAME,
    Key="gold/delivery_sla_details.csv",
    Body=delivered_orders.to_csv(index=False).encode("utf-8")
)

# Save KPI summary to S3 Gold
s3.put_object(
    Bucket=BUCKET_NAME,
    Key="gold/delivery_sla_summary.csv",
    Body=delivery_summary.to_csv(index=False).encode("utf-8")
)

print("\nDelivery SLA results successfully saved to S3 Gold!")