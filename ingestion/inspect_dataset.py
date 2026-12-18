
import pandas as pd
from pathlib import Path

# Locate the project directory
PROJECT_DIR = Path(__file__).resolve().parent.parent

# Locate the raw data folder
DATA_DIR = PROJECT_DIR / "data" / "raw"

# Required datasets
files = {
    "Orders": "olist_orders_dataset.csv",
    "Order Items": "olist_order_items_dataset.csv",
    "Payments": "olist_order_payments_dataset.csv",
    "Customers": "olist_customers_dataset.csv"
}

# Inspect each dataset
for name, filename in files.items():

    print("\n" + "=" * 60)
    print(f"DATASET: {name}")
    print("=" * 60)

    file_path = DATA_DIR / filename

    df = pd.read_csv(file_path)

    # Number of rows and columns
    print("\nShape (Rows, Columns):")
    print(df.shape)

    # Column names
    print("\nColumn Names:")
    print(df.columns.tolist())

    # Data types
    print("\nData Types:")
    print(df.dtypes)

    # Missing values
    print("\nMissing Values:")
    print(df.isnull().sum())

    # Duplicate rows
    print("\nDuplicate Rows:")
    print(df.duplicated().sum())

    # First five records
    print("\nFirst 5 Records:")
    print(df.head())
