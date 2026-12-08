import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
from database import get_connection
from datetime import date, timedelta

# ---------------- CUSTOM CSS ----------------

st.markdown("""
<style>

/* Page background */
.stApp,
[data-testid="stAppViewContainer"] {
    background-color: #C9DEC9 !important;
}

/* Main text */
.stApp {
    color: #245C3A !important;
}

/* Headings */
h1, h2, h3 {
    color: #245C3A !important;
    font-weight: bold !important;
}

/* Date input */
.stDateInput [data-baseweb="input"] > div {
    background-color: #F3F7F0 !important;
    border-radius: 8px !important;
}

.stDateInput input {
    background-color: #F3F7F0 !important;
    color: #245C3A !important;
}

/* Select box */
.stSelectbox [data-baseweb="select"] > div {
    background-color: #F3F7F0 !important;
    border-radius: 8px !important;
}

/* Buttons */
.stButton > button,
.stDownloadButton > button {
    background-color: #287447 !important;
    color: white !important;
    border: none !important;
    border-radius: 8px !important;
    font-weight: bold !important;
}

/* Button hover */
.stButton > button:hover,
.stDownloadButton > button:hover {
    background-color: #1D5935 !important;
    color: white !important;
}

/* Labels */
label,
[data-testid="stWidgetLabel"] p {
    color: #245C3A !important;
}

/* Metrics */
[data-testid="stMetricValue"],
[data-testid="stMetricLabel"],
[data-testid="stMetricLabel"] p {
    color: #245C3A !important;
}

/* Sidebar */
[data-testid="stSidebar"] {
    background-color: #245C3A !important;
}

[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {
    color: #E5EFE2 !important;
}

/* Header */
[data-testid="stHeader"] {
    background: transparent !important;
}

</style>
""", unsafe_allow_html=True)


# ---------------- TABLE STYLING ----------------

def style_dataframe(df):

    styled_df = df.style.set_properties(
        **{
            "background-color": "#E5EFE2",
            "color": "#245C3A",
            "border": "1px solid #B5C9B3"
        }
    ).set_table_styles([
        {
            "selector": "th",
            "props": [
                ("background-color", "#2B2926"),
                ("color", "#E5EFE2"),
                ("border", "1px solid #245C3A")
            ]
        },
        {
            "selector": "td",
            "props": [
                ("border", "1px solid #245C3A")
            ]
        }
    ])

    return styled_df

st.title("📊 Sales Reports & Analytics")

if "user" not in st.session_state or st.session_state.user is None:
    st.warning("Please login first.")
    st.stop()

if st.session_state.user["role"] != "admin":
    st.error("Access denied! Admin only.")
    st.stop()

st.subheader("📅 Select Date Range")

conn = get_connection()

date_range = pd.read_sql_query("""
    SELECT MIN(sale_date) AS min_date,
           MAX(sale_date) AS max_date
    FROM sales
""", conn)

conn.close()

min_date = pd.to_datetime(date_range["min_date"][0]).date()
max_date = pd.to_datetime(date_range["max_date"][0]).date()

start_date, end_date = st.date_input(
    "Choose Date Range",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date
)

st.subheader("📅 Daily Sales Report")

conn = get_connection()

daily_sales = pd.read_sql_query("""
    SELECT
    sale_date,
    COUNT(sale_id) AS total_bills,
    SUM(total_amount) AS daily_revenue
FROM sales
WHERE sale_date BETWEEN ? AND ?
GROUP BY sale_date
ORDER BY sale_date DESC
""", conn, params=(start_date.isoformat(), end_date.isoformat()))

conn.close()

st.dataframe(
    style_dataframe(daily_sales),
    use_container_width=True
)
st.download_button(
    label="⬇️ Download Daily Sales Report CSV",
    data=daily_sales.to_csv(index=False).encode("utf-8"),
    file_name="Daily_Sales_Report.csv",
    mime="text/csv"
)

st.subheader("📊 Average Bill Value")

total_revenue = daily_sales["daily_revenue"].sum()
total_bills = daily_sales["total_bills"].sum()

if total_bills > 0:
    average_bill = total_revenue / total_bills
else:
    average_bill = 0

st.metric("Average Bill Value", f"₹{average_bill:.2f}")

st.subheader("📦 Units Sold")

conn = get_connection()

units_sold = pd.read_sql_query("""
    SELECT COALESCE(SUM(sale_items.quantity), 0) AS total_units
    FROM sales
    JOIN sale_items
        ON sales.sale_id = sale_items.sale_id
    WHERE sales.sale_date BETWEEN ? AND ?
""", conn, params=(
    start_date.isoformat(),
    end_date.isoformat()
))

conn.close()

st.metric("Total Units Sold", int(units_sold["total_units"][0]))

st.subheader("📆 Monthly Sales Report")

conn = get_connection()

monthly_sales = pd.read_sql_query("""
    SELECT
        strftime('%Y-%m', sale_date) AS month,
        COUNT(sale_id) AS total_bills,
        SUM(total_amount) AS monthly_revenue
    FROM sales
    GROUP BY month
    ORDER BY month DESC
""", conn)

conn.close()

st.dataframe(
    style_dataframe(monthly_sales),
    use_container_width=True
)
st.download_button(
    label="⬇️ Download Monthly Sales Report CSV",
    data=monthly_sales.to_csv(index=False).encode("utf-8"),
    file_name="Monthly_Sales_Report.csv",
    mime="text/csv"
)

st.subheader("🏆 Top 10 Selling Products")

conn = get_connection()

top_products = pd.read_sql_query("""
    SELECT
        products.name,
        SUM(sale_items.quantity) AS total_quantity_sold,
        SUM(sale_items.quantity * sale_items.price) AS total_revenue
    FROM sale_items
    JOIN products
        ON sale_items.product_id = products.product_id
    GROUP BY products.product_id
    ORDER BY total_quantity_sold DESC
    LIMIT 10
""", conn)

conn.close()

st.dataframe(
    style_dataframe(top_products),
    use_container_width=True
)
csv_data = top_products.to_csv(index=False).encode("utf-8")

st.download_button(
    label="📥 Download Top 10 Products CSV",
    data=csv_data,
    file_name="top_10_selling_products.csv",
    mime="text/csv"
)

st.subheader("📦 Category-wise Sales")

conn = get_connection()

category_sales = pd.read_sql_query("""
    SELECT
        products.category,
        SUM(sale_items.quantity) AS total_quantity_sold,
        SUM(sale_items.quantity * sale_items.price) AS total_revenue
    FROM sale_items
    JOIN products
        ON sale_items.product_id = products.product_id
    JOIN sales
        ON sale_items.sale_id = sales.sale_id
    WHERE sales.sale_date BETWEEN ? AND ?
    GROUP BY products.category
    ORDER BY total_revenue DESC
""", conn, params=(start_date.isoformat(), end_date.isoformat()))

conn.close()

total_revenue_all = category_sales["total_revenue"].sum()

if total_revenue_all > 0:
    category_sales["Revenue Share (%)"] = (
        category_sales["total_revenue"] / total_revenue_all * 100
    ).round(2)
else:
    category_sales["Revenue Share (%)"] = 0

st.dataframe(
    style_dataframe(category_sales),
    use_container_width=True
)

csv_data = category_sales.to_csv(index=False).encode("utf-8")

st.download_button(
    label="📥 Download Category Sales CSV",
    data=csv_data,
    file_name="category_wise_sales.csv",
    mime="text/csv"
)

st.subheader("🏆 Top Category Share")

if not category_sales.empty:
    total_category_revenue = category_sales["total_revenue"].sum()

    top_category = category_sales.iloc[0]

    if total_category_revenue > 0:
        category_share = (
            top_category["total_revenue"] / total_category_revenue
        ) * 100
    else:
        category_share = 0

    st.metric(
    "Top Category",
    top_category["category"],
    f"{category_share:.2f}%"
)
else:
    st.info("No category sales data available.")

st.subheader("🐢 Slow-moving Products (Last 30 Days)")

today = date.today()
last_30_days = today - timedelta(days=30)

conn = get_connection()

slow_products = pd.read_sql_query("""
    SELECT
        p.product_id,
        p.name,
        p.category,
        p.stock_qty,
        COALESCE(
            SUM(
                CASE
                    WHEN s.sale_id IS NOT NULL THEN si.quantity
                    ELSE 0
                END
            ), 0
        ) AS quantity_sold
    FROM products p
    LEFT JOIN sale_items si
        ON p.product_id = si.product_id
    LEFT JOIN sales s
        ON si.sale_id = s.sale_id
        AND s.sale_date >= ?
        AND s.sale_date <= ?
    WHERE p.stock_qty > 0
    GROUP BY p.product_id
    HAVING quantity_sold <= 2
    ORDER BY quantity_sold ASC, p.stock_qty DESC
""", conn, params=(
    last_30_days.isoformat(),
    today.isoformat()
))

conn.close()

st.dataframe(
    style_dataframe(slow_products),
    use_container_width=True
)
csv_data = slow_products.to_csv(index=False).encode("utf-8")

st.download_button(
    label="📥 Download Slow Moving Products CSV",
    data=csv_data,
    file_name="slow_moving_products.csv",
    mime="text/csv"
)


st.subheader("⚠️ Low Stock Report")

conn = get_connection()

low_stock_df = pd.read_sql_query("""
    SELECT
        product_id,
        name,
        category,
        stock_qty,
        reorder_level
    FROM products
    WHERE stock_qty <= reorder_level
    ORDER BY stock_qty ASC
""", conn)

conn.close()

st.dataframe(
    style_dataframe(low_stock_df),
    use_container_width=True
)

csv_data = low_stock_df.to_csv(index=False).encode("utf-8")

st.download_button(
    label="📥 Download Low Stock Report CSV",
    data=csv_data,
    file_name="low_stock_report.csv",
    mime="text/csv"
)

st.metric("Total Low Stock Products", len(low_stock_df))

st.subheader("🚨 Expired Products")

today = date.today()

conn = get_connection()

expired_df = pd.read_sql_query("""
    SELECT product_id, name, category, stock_qty, expiry_date
    FROM products
    WHERE expiry_date < ?
    ORDER BY expiry_date ASC
""", conn, params=(today.isoformat(),))

st.dataframe(
    style_dataframe(expired_df),
    use_container_width=True
)
st.download_button(
    label="⬇️ Download Expired Products CSV",
    data=expired_df.to_csv(index=False).encode("utf-8"),
    file_name="Expired_Products_Report.csv",
    mime="text/csv"
)
st.metric("Total Expired Products", len(expired_df))



st.subheader("⚠️ Products Expiring Today")

today_df = pd.read_sql_query("""
    SELECT product_id, name, category, stock_qty, expiry_date
    FROM products
    WHERE expiry_date = ?
""", conn, params=(today.isoformat(),))

st.dataframe(
    style_dataframe(today_df),
    use_container_width=True
)

st.download_button(
    label="⬇️ Download Products Expiring Today CSV",
    data=today_df.to_csv(index=False).encode("utf-8"),
    file_name="Products_Expiring_Today.csv",
    mime="text/csv"
)

st.metric("Expiring Today", len(today_df))

st.subheader("⏳ Near Expiry Products")

expiry_limit = today + timedelta(days=15)

near_expiry_df = pd.read_sql_query("""
    SELECT product_id, name, category, stock_qty, expiry_date
    FROM products
    WHERE expiry_date > ? AND expiry_date <= ?
    ORDER BY expiry_date ASC
""", conn, params=(today.isoformat(), expiry_limit.isoformat()))

st.dataframe(
    style_dataframe(near_expiry_df),
    use_container_width=True
)
csv_data = near_expiry_df.to_csv(index=False).encode("utf-8")

st.download_button(
    label="📥 Download Near Expiry Products CSV",
    data=csv_data,
    file_name="near_expiry_products.csv",
    mime="text/csv"
)
st.metric("Expiring Within Next 15 Days", len(near_expiry_df))

conn.close()

st.subheader("📈 Daily Revenue Chart")

chart_type = st.selectbox(
    "Select Chart View",
    ["Revenue (₹)", "Quantity Sold"]
)

if chart_type == "Quantity Sold":
    conn = get_connection()

    quantity_sales = pd.read_sql_query("""
        SELECT
            sales.sale_date,
            SUM(sale_items.quantity) AS total_quantity
        FROM sales
        JOIN sale_items
            ON sales.sale_id = sale_items.sale_id
        WHERE sales.sale_date BETWEEN ? AND ?
        GROUP BY sales.sale_date
        ORDER BY sales.sale_date
    """, conn, params=(start_date.isoformat(), end_date.isoformat()))

    conn.close()

if not daily_sales.empty:

    fig, ax = plt.subplots()
    fig.patch.set_facecolor("#C9DEC9")
    ax.set_facecolor("#E5EFE2")

if chart_type == "Revenue (₹)":
    chart_df = daily_sales.sort_values("sale_date")

    ax.plot(
        chart_df["sale_date"],
        chart_df["daily_revenue"],
        marker="o"
    )

    ax.set_ylabel("Revenue (₹)")
    ax.set_title("Daily Sales Revenue")

else:
    chart_df = quantity_sales.sort_values("sale_date")

    ax.plot(
        chart_df["sale_date"],
        chart_df["total_quantity"],
        marker="o"
    )

    ax.set_ylabel("Quantity Sold")
    ax.set_title("Daily Quantity Sold")

ax.set_xlabel("Date")
# Axis labels color
ax.xaxis.label.set_color("#245C3A")
ax.yaxis.label.set_color("#245C3A")

# Axis tick text color
ax.tick_params(axis="x", colors="#245C3A")
ax.tick_params(axis="y", colors="#245C3A")

# Chart title color
ax.title.set_color("#245C3A")
plt.xticks(rotation=45)
plt.tight_layout()
st.pyplot(fig)
