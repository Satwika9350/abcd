
import streamlit as st
import pandas as pd
import boto3
import plotly.express as px

# =====================================================
# 1. PAGE CONFIGURATION
# =====================================================

st.set_page_config(
    page_title="ChronosLedger Dashboard",
    page_icon="📊",
    layout="wide"
)

st.title("ChronosLedger")
st.subheader("E-Commerce Data Engineering & Analytics Dashboard")

# =====================================================
# 2. AWS CONFIGURATION
# =====================================================

BUCKET_NAME = "chrono-satwika2026"

session = boto3.Session(profile_name="chronosledger")
s3 = session.client("s3")


# =====================================================
# 3. LOAD GOLD LAYER DATA FROM S3
# =====================================================

@st.cache_data(ttl=60)
def load_csv_from_s3(file_key):
    response = s3.get_object(
        Bucket=BUCKET_NAME,
        Key=file_key
    )

    return pd.read_csv(response["Body"])


try:
    monthly_revenue = load_csv_from_s3(
        "gold/monthly_revenue.csv"
    )

    payment_analysis = load_csv_from_s3(
        "gold/payment_method_analysis.csv"
    )

    reconciliation = load_csv_from_s3(
        "gold/reconciliation_results.csv"
    )

    delivery_summary = load_csv_from_s3(
        "gold/delivery_sla_summary.csv"
    )

    delivery_details = load_csv_from_s3(
        "gold/delivery_sla_details.csv"
    )

    st.success("Successfully loaded all Gold layer datasets!")

except Exception as e:
    st.error(f"Error loading data from S3: {e}")
    st.stop()


# =====================================================
# 4. HELPER FUNCTIONS
# =====================================================

def find_column(df, possible_names):
    """Find a column without depending on capitalization."""

    normalized = {
        str(col).lower().replace(" ", "_"): col
        for col in df.columns
    }

    for name in possible_names:
        key = name.lower().replace(" ", "_")

        if key in normalized:
            return normalized[key]

    return None


def get_number(df, possible_names, default=0):
    """Get the first available numeric value from a dataframe."""

    col = find_column(df, possible_names)

    if col is None or df.empty:
        return default

    value = pd.to_numeric(df[col], errors="coerce").dropna()

    if value.empty:
        return default

    return float(value.iloc[0])


# =====================================================
# 5. CALCULATE BUSINESS KPIs
# =====================================================

revenue_col = find_column(
    monthly_revenue,
    ["total_revenue", "revenue", "total_sales"]
)

if revenue_col:
    total_revenue = pd.to_numeric(
        monthly_revenue[revenue_col],
        errors="coerce"
    ).sum()
else:
    total_revenue = 0


total_delivered = get_number(
    delivery_summary,
    ["total_delivered_orders", "total_delivered"]
)

on_time_orders = get_number(
    delivery_summary,
    ["on_time_orders", "on_time"]
)

late_orders = get_number(
    delivery_summary,
    ["late_orders", "late_deliveries"]
)

on_time_percentage = get_number(
    delivery_summary,
    ["on_time_percentage", "on_time_delivery_percentage"]
)

late_percentage = get_number(
    delivery_summary,
    ["late_percentage", "late_delivery_percentage"]
)

# If percentages are not present, calculate them.
if total_delivered > 0:
    if on_time_percentage == 0 and on_time_orders > 0:
        on_time_percentage = (
            on_time_orders / total_delivered
        ) * 100

    if late_percentage == 0 and late_orders > 0:
        late_percentage = (
            late_orders / total_delivered
        ) * 100


# =====================================================
# 6. DISPLAY KPI CARDS
# =====================================================

st.header("Business Overview")

col1, col2, col3, col4 = st.columns(4)

col1.metric(
    "Total Revenue",
    f"R$ {total_revenue:,.2f}"
)

col2.metric(
    "Delivered Orders",
    f"{int(total_delivered):,}"
)

col3.metric(
    "On-Time Delivery",
    f"{on_time_percentage:.2f}%"
)

col4.metric(
    "Late Orders",
    f"{int(late_orders):,}"
)


# =====================================================
# 7. MONTHLY REVENUE ANALYSIS
# =====================================================

st.divider()
st.header("Monthly Revenue Analysis")

month_col = find_column(
    monthly_revenue,
    ["month", "order_month", "period"]
)

if month_col and revenue_col:
    revenue_data = monthly_revenue.copy()

    revenue_data[revenue_col] = pd.to_numeric(
        revenue_data[revenue_col],
        errors="coerce"
    )

    revenue_data = revenue_data.dropna(
        subset=[revenue_col]
    )

    fig_revenue = px.line(
        revenue_data,
        x=month_col,
        y=revenue_col,
        markers=True,
        title="Monthly Revenue Trend",
        labels={
            month_col: "Month",
            revenue_col: "Revenue (R$)"
        }
    )

    st.plotly_chart(
        fig_revenue,
        use_container_width=True
    )
else:
    st.warning(
        "Monthly revenue chart unavailable. "
        "Check the columns in monthly_revenue.csv."
    )


# =====================================================
# 8. PAYMENT METHOD ANALYSIS
# =====================================================

st.divider()
st.header("Payment Method Analysis")

payment_method_col = find_column(
    payment_analysis,
    ["payment_type", "payment_method", "method"]
)

payment_count_col = find_column(
    payment_analysis,
    ["payment_count", "count", "total_payments", "number_of_payments"]
)

payment_value_col = find_column(
    payment_analysis,
    ["total_payment", "total_payment_value", "payment_value", "total_amount"]
)

if payment_method_col:
    left, right = st.columns(2)

    if payment_count_col:
        with left:
            fig_count = px.bar(
                payment_analysis,
                x=payment_method_col,
                y=payment_count_col,
                title="Number of Payments by Method",
                labels={
                    payment_method_col: "Payment Method",
                    payment_count_col: "Number of Payments"
                }
            )

            st.plotly_chart(
                fig_count,
                use_container_width=True
            )

    if payment_value_col:
        with right:
            fig_payment = px.pie(
                payment_analysis,
                names=payment_method_col,
                values=payment_value_col,
                title="Revenue Share by Payment Method"
            )

            st.plotly_chart(
                fig_payment,
                use_container_width=True
            )

    if not payment_count_col and not payment_value_col:
        st.dataframe(
            payment_analysis,
            use_container_width=True
        )

else:
    st.warning(
        "Payment method chart unavailable. "
        "Check payment_method_analysis.csv."
    )


# =====================================================
# 9. PAYMENT RECONCILIATION ANALYSIS
# =====================================================

st.divider()
st.header("Payment Reconciliation")

status_col = find_column(
    reconciliation,
    ["status", "reconciliation_status"]
)

if status_col:
    reconciliation_counts = (
        reconciliation[status_col]
        .fillna("UNKNOWN")
        .astype(str)
        .value_counts()
        .reset_index()
    )

    reconciliation_counts.columns = [
        "Status",
        "Number of Orders"
    ]

    matched = int(
        (reconciliation[status_col] == "MATCHED").sum()
    )

    mismatched = int(
        (reconciliation[status_col] == "MISMATCHED").sum()
    )

    missing = int(
        (reconciliation[status_col] == "MISSING_PAYMENT").sum()
    )

    c1, c2, c3 = st.columns(3)

    c1.metric("Matched", f"{matched:,}")
    c2.metric("Mismatched", f"{mismatched:,}")
    c3.metric("Missing Payments", f"{missing:,}")

    fig_reconciliation = px.bar(
        reconciliation_counts,
        x="Status",
        y="Number of Orders",
        color="Status",
        title="Payment Reconciliation Status"
    )

    st.plotly_chart(
        fig_reconciliation,
        use_container_width=True
    )

    with st.expander("View Reconciliation Records"):
        st.dataframe(
            reconciliation.head(100),
            use_container_width=True
        )

else:
    st.warning(
        "Reconciliation chart unavailable. "
        "Check reconciliation_results.csv."
    )


# =====================================================
# 10. DELIVERY SLA ANALYSIS
# =====================================================

st.divider()
st.header("Delivery SLA Analysis")

left, right = st.columns(2)

with left:
    fig_sla = px.pie(
        names=["On-Time", "Late"],
        values=[
            max(on_time_orders, 0),
            max(late_orders, 0)
        ],
        title="On-Time vs Late Deliveries",
        hole=0.4
    )

    st.plotly_chart(
        fig_sla,
        use_container_width=True
    )

with right:
    st.subheader("Delivery Performance")

    st.metric(
        "On-Time Delivery Rate",
        f"{on_time_percentage:.2f}%"
    )

    st.metric(
        "Late Delivery Rate",
        f"{late_percentage:.2f}%"
    )

with st.expander("View Delivery Details"):
    st.dataframe(
        delivery_details.head(100),
        use_container_width=True
    )


# =====================================================
# 11. DATA PREVIEW
# =====================================================

st.divider()
st.header("Gold Layer Data Preview")

dataset_choice = st.selectbox(
    "Select a dataset",
    [
        "Monthly Revenue",
        "Payment Method Analysis",
        "Reconciliation Results",
        "Delivery SLA Summary",
        "Delivery SLA Details"
    ]
)

datasets = {
    "Monthly Revenue": monthly_revenue,
    "Payment Method Analysis": payment_analysis,
    "Reconciliation Results": reconciliation,
    "Delivery SLA Summary": delivery_summary,
    "Delivery SLA Details": delivery_details
}

st.dataframe(
    datasets[dataset_choice],
    use_container_width=True
)


# =====================================================
# 12. FOOTER
# =====================================================

st.divider()

st.caption(
    "ChronosLedger | E-Commerce Data Engineering "
    "& Analytics Project | Powered by AWS S3 and Streamlit"
)
