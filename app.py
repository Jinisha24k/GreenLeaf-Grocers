import streamlit as st
import pandas as pd

from utils import verify_login
from database import get_connection, create_tables

# Create database tables
create_tables()


st.set_page_config(
    page_title="GreenLeaf Grocers",
    page_icon="🛒",
    layout="wide"
)


# ---------------- CUSTOM CSS ----------------

st.markdown("""
<style>

.stApp {
    background-color: #C9DEC9 !important;
    color: #245C3A;
}

[data-testid="stAppViewContainer"] {
    background-color: #C9DEC9 !important;
}

[data-testid="stHeader"] {
    background: transparent !important;
}

/* Main headings */
h1, h2, h3 {
    color: #245C3A !important;
}

/* Login labels */
.stTextInput label {
    color: #315B3C !important;
}

/* Input fields */
.stTextInput input {
    background-color: #F3F7F0 !important;
    color: #26382C !important;
    border: 1px solid #B5C9B3 !important;
    border-radius: 8px !important;
}

.stTextInput input::placeholder {
    color: #888888 !important;
}

/* Dashboard text */
.stMarkdown p {
    color: #245C3A !important;
}

/* KPI labels */
[data-testid="stMetricLabel"] {
    color: #245C3A !important;
}

/* KPI values */
[data-testid="stMetricValue"] {
    color: #245C3A !important;
}

/* Buttons */
.stButton > button {
    background-color: #287447 !important;
    color: white !important;
    border-radius: 8px !important;
    border: none !important;
    padding: 10px 25px;
    font-weight: bold !important;
}

.stButton > button:hover {
    background-color: #1D5935 !important;
    color: white !important;
    border: none !important;
}

/* Logout button */
.st-key-logout_button button {
    background-color: #287447 !important;
    color: white !important;
}

.st-key-logout_button button:hover {
    background-color: #1D5935 !important;
    color: white !important;
}

/* Sidebar background */
[data-testid="stSidebar"] {
    background-color: #245C3A !important;
}

/* Sidebar text */
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {
    color: #E5EFE2 !important;
}

/* Sidebar navigation links */
[data-testid="stSidebarNav"] a {
    color: #E5EFE2 !important;
    border-radius: 8px;
}

/* Selected navigation page */
[data-testid="stSidebarNav"] a[aria-current="page"] {
    background-color: #287447 !important;
    color: white !important;
}

/* Hover */
[data-testid="stSidebarNav"] a:hover {
    background-color: #1D5935 !important;
    color: white !important;
}

/* Sidebar collapse and expand arrows */
[data-testid="stSidebarCollapseButton"] button,
[data-testid="stExpandSidebarButton"] button,
[data-testid="stSidebarCollapsedControl"] button {
    color: #245C3A !important;
}

/* Arrow icon */
[data-testid="stSidebarCollapseButton"] svg,
[data-testid="stExpandSidebarButton"] svg,
[data-testid="stSidebarCollapsedControl"] svg {
    color: #245C3A !important;
    fill: #245C3A !important;
    stroke: #245C3A !important;
}

/* Arrow icon paths */
[data-testid="stSidebarCollapseButton"] svg *,
[data-testid="stExpandSidebarButton"] svg *,
[data-testid="stSidebarCollapsedControl"] svg * {
    color: #245C3A !important;
    fill: #245C3A !important;
    stroke: #245C3A !important;
}

</style>
""", unsafe_allow_html=True)


# ---------------- SESSION STATE ----------------

if "user" not in st.session_state:
    st.session_state.user = None


# ---------------- LOGIN PAGE ----------------

if st.session_state.user is None:

    left_col, right_col = st.columns([1.2, 1])

    with left_col:

        st.write("")
        st.write("")
        st.write("")

        st.markdown(
            "<h1 style='font-size:45px;'>🛒 GreenLeaf Grocers</h1>",
            unsafe_allow_html=True
        )

        st.markdown(
            "<h3 style='color:#65866d;'>Fresh Products. Smart Management.</h3>",
            unsafe_allow_html=True
        )

        st.write("")

        st.markdown("""
        <div style="
            background-color:#E5EFE2;
            padding:25px;
            border-radius:15px;
            color:#315b3c;
        ">
            <h3>Retail Store Management System</h3>
            <p>
                Manage products, maintain inventory,
                generate customer bills and track sales
                through one simple platform.
            </p>
        </div>
        """, unsafe_allow_html=True)

    with right_col:

        st.write("")
        st.write("")
        st.write("")

        st.markdown(
            "<h2 style='text-align:center;font-weight:bold;'>Welcome Back!</h2>",
            unsafe_allow_html=True
        )

        st.markdown(
            "<p style='text-align:center;color:gray;'>Login to continue</p>",
            unsafe_allow_html=True
        )

        st.write("")

        username = st.text_input(
            "Username",
            placeholder="Enter your username"
        )

        password = st.text_input(
            "Password",
            type="password",
            placeholder="Enter your password"
        )

        st.write("")

        if st.button("Login", use_container_width=True):

            user = verify_login(username, password)

            if user:
                st.session_state.user = user
                st.success("Login successful!")
                st.rerun()

            else:
                st.error("Invalid username or password.")


# ---------------- DASHBOARD ----------------

else:

    user = st.session_state.user

    st.title("🛒 GreenLeaf Grocers")
    st.subheader("Dashboard")

    # Welcome message
    st.markdown(
        f"""
        <div style="
            background-color:#287447;
            color:white;
            padding:15px;
            border-radius:10px;
            font-weight:bold;
            margin-bottom:15px;
        ">
            Welcome, {user['username']}!
        </div>
        """,
        unsafe_allow_html=True
    )

    st.write("Your Role:", user["role"].upper())

    if user["role"] == "admin":

        conn = get_connection()
        cursor = conn.cursor()

        # Total Revenue
        cursor.execute("SELECT SUM(total_amount) FROM sales")
        total_revenue = cursor.fetchone()[0] or 0

        # Total Sales
        cursor.execute("SELECT COUNT(*) FROM sales")
        total_sales = cursor.fetchone()[0]

        # Total Products
        cursor.execute("SELECT COUNT(*) FROM products")
        total_products = cursor.fetchone()[0]

        # Low Stock Products
        cursor.execute(
            "SELECT COUNT(*) FROM products WHERE stock_qty <= reorder_level"
        )
        low_stock = cursor.fetchone()[0]

        conn.close()

        col1, col2, col3, col4 = st.columns(4)

        col1.metric("Total Revenue", f"₹{total_revenue:,.2f}")
        col2.metric("Total Sales", total_sales)
        col3.metric("Total Products", total_products)
        col4.metric("Low Stock Products", low_stock)

        st.subheader("Admin Dashboard")
        st.write("You can manage products and view reports.")

    elif user["role"] == "cashier":

        st.subheader("Cashier Dashboard")
        st.write("You can create customer bills.")

    st.write("")

    if st.button("Logout", key="logout_button"):
        st.session_state.user = None
        st.rerun()
