
import streamlit as st
import pandas as pd
from database import get_connection
import time


# ---------------- CUSTOM CSS ----------------

st.markdown("""
<style>

/* Page headings */
h1, h2, h3 {
    color: #245C3A !important;
    font-weight: bold !important;
}

/* Input fields */
.stTextInput input,
.stNumberInput input {
    background-color: #F3F7F0 !important;
    color: #245C3A !important;
    border: 1px solid #B5C9B3 !important;
    border-radius: 8px !important;
}

/* Select boxes */
.stSelectbox [data-baseweb="select"] > div {
    background: #F3F7F0 !important;
    background-color: #F3F7F0 !important;
    border-radius: 8px !important;
}

/* Date input */
.stDateInput [data-baseweb="input"] > div {
    background: #F3F7F0 !important;
    background-color: #F3F7F0 !important;
    border-radius: 8px !important;
}

.stDateInput input {
    background: #F3F7F0 !important;
    background-color: #F3F7F0 !important;
}

/* Buttons */
.stButton > button,
.stFormSubmitButton > button {
    background-color: #287447 !important;
    color: white !important;
    border: none !important;
    border-radius: 8px !important;
    font-weight: bold !important;
}

/* Button hover */
.stButton > button:hover,
.stFormSubmitButton > button:hover {
    background-color: #1D5935 !important;
    color: white !important;
}

/* Dataframe */
[data-testid="stDataFrame"] {
    border: 1px solid #B5C9B3;
    border-radius: 8px;
}

/* Main page background */
.stApp,
[data-testid="stAppViewContainer"] {
    background-color: #C9DEC9 !important;
}

/* Main content text */
.stApp {
    color: #245C3A !important;
}

/* Sidebar */
[data-testid="stSidebar"] {
    background-color: #245C3A !important;
}

/* Sidebar text */
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {
    color: #E5EFE2 !important;
}

/* Header */
[data-testid="stHeader"] {
    background: transparent !important;
}

/* Search label */
.stTextInput label,
.stTextInput label p {
    color: #245C3A !important;
}

/* Dataframe theme */
[data-testid="stDataFrame"] {
    --gdg-bg-header: #245C3A !important;
    --gdg-bg-cell: #E5EFE2 !important;
    --gdg-border-color: #245C3A !important;
    --gdg-text-dark: #245C3A !important;
    --gdg-text-header: #E5EFE2 !important;
}

/* Form field labels */
.stTextInput label,
.stNumberInput label,
.stSelectbox label,
.stDateInput label,
.stCheckbox label,
.stTextInput label p,
.stNumberInput label p,
.stSelectbox label p,
.stDateInput label p {
    color: #245C3A !important;
}

/* File uploader label */
.stFileUploader label,
.stFileUploader label p {
    color: #245C3A !important;
}

/* Category and Expiry Date labels */
.stSelectbox [data-testid="stWidgetLabel"] p,
.stDateInput [data-testid="stWidgetLabel"] p {
    color: #245C3A !important;
}

/* Extra label targeting */
.stSelectbox label,
.stDateInput label {
    color: #245C3A !important;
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
            "selector": "th.row_heading",
            "props": [
                ("background-color", "#2B2926"),
                ("color", "#E5EFE2")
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


st.title("🛒 Product Management")


# ---------------- LOGIN CHECK ----------------

if "user" not in st.session_state or st.session_state.user is None:
    st.warning("Please login first.")
    st.stop()


# ---------------- ADMIN ACCESS ----------------

if st.session_state.user["role"] != "admin":
    st.error("Access denied! Admin only.")
    st.stop()


# ---------------- ALL PRODUCTS ----------------

conn = get_connection()

query = """
SELECT product_id, name, category, unit_price,
       stock_qty, reorder_level, expiry_date
FROM products
"""

df = pd.read_sql_query(query, conn)
conn.close()

st.subheader("All Products")

search = st.text_input("🔍 Search Product")

if search:
    df = df[
        df["name"].str.contains(search, case=False, na=False) |
        df["category"].str.contains(search, case=False, na=False)
    ]

st.dataframe(
    style_dataframe(df),
    use_container_width=True
)


# ---------------- LOW STOCK ALERTS ----------------

st.subheader("⚠️ Low Stock Alerts")

conn = get_connection()

low_stock_df = pd.read_sql_query("""
    SELECT name, category, stock_qty, reorder_level
    FROM products
    WHERE stock_qty <= reorder_level
""", conn)

conn.close()

if not low_stock_df.empty:

    st.warning(f"{len(low_stock_df)} products have low stock!")

    st.dataframe(
        style_dataframe(low_stock_df),
        use_container_width=True
    )

else:
    st.success("All products have sufficient stock!")


# ---------------- NEAR EXPIRY ALERTS ----------------

st.subheader("📅 Near Expiry Alerts")

from datetime import date, timedelta

today = date.today()
expiry_limit = today + timedelta(days=15)

conn = get_connection()

expiry_df = pd.read_sql_query("""
    SELECT name, category, stock_qty, expiry_date
    FROM products
    WHERE expiry_date BETWEEN ? AND ?
""", conn, params=(today.isoformat(), expiry_limit.isoformat()))

conn.close()

if not expiry_df.empty:

    st.warning(f"{len(expiry_df)} products are expiring within 15 days!")

    st.dataframe(
        style_dataframe(expiry_df),
        use_container_width=True
    )

else:
    st.success("No products expiring within 15 days!")


# ---------------- ADD NEW PRODUCT ----------------

st.subheader("➕ Add New Product")

if "add_product_reset" not in st.session_state:
    st.session_state["add_product_reset"] = 0

if "product_added_message" not in st.session_state:
    st.session_state["product_added_message"] = False


form_key = st.session_state["add_product_reset"]

with st.form(f"add_product_form_{form_key}"):

    name = st.text_input(
        "Product Name",
        key=f"product_name_{form_key}"
    )

    category = st.selectbox(
        "Category",
        ["Grocery", "Dairy", "Snacks", "Beverages", "Personal Care"],
        key=f"product_category_{form_key}"
    )

    unit_price = st.number_input(
        "Unit Price",
        value=0.01,
        step=1.0,
        key=f"product_price_{form_key}"
    )

    stock_qty = st.number_input(
        "Stock Quantity",
        min_value=0,
        step=1,
        key=f"product_stock_{form_key}"
    )

    reorder_level = st.number_input(
        "Reorder Level",
        min_value=0,
        value=10,
        step=1,
        key=f"product_reorder_{form_key}"
    )

    expiry_date = st.date_input(
        "Expiry Date",
        key=f"product_expiry_{form_key}"
    )

    submit = st.form_submit_button("Add Product")

    if submit:

        if name.strip() == "":
            st.error("Product name is required.")

        elif unit_price <= 0:
            st.error("Unit price must be greater than zero.")

        else:
            conn = get_connection()
            cursor = conn.cursor()

            cursor.execute("""
                INSERT INTO products
                (name, category, unit_price, stock_qty,
                 reorder_level, expiry_date)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                name.strip(),
                category,
                unit_price,
                stock_qty,
                reorder_level,
                expiry_date.isoformat()
            ))

            conn.commit()
            conn.close()

            st.session_state["product_added_message"] = True
            st.session_state["add_product_reset"] += 1

            st.rerun()


if st.session_state["product_added_message"]:
    st.toast("Product added successfully!", icon="✅")
    st.session_state["product_added_message"] = False


# ---------------- EDIT PRODUCT ----------------

st.subheader("✏️ Edit Product")

if "edit_product_reset" not in st.session_state:
    st.session_state["edit_product_reset"] = 0

if "product_updated_message" not in st.session_state:
    st.session_state["product_updated_message"] = False

form_key = st.session_state["edit_product_reset"]

conn = get_connection()
cursor = conn.cursor()

cursor.execute("SELECT product_id, name FROM products")
products = cursor.fetchall()

conn.close()

if products:

    selected_product = st.selectbox(
        "Select Product",
        products,
        index=None,
        placeholder="Select a product",
        format_func=lambda x: x[1],
        key=f"edit_select_{form_key}"
    )

    if selected_product is not None:

        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute(
            "SELECT * FROM products WHERE product_id = ?",
            (selected_product[0],)
        )

        product = cursor.fetchone()
        conn.close()

        with st.form(f"edit_product_form_{form_key}"):

            name = st.text_input(
                "Product Name",
                value=product[1],
                key=f"edit_name_{form_key}"
            )

            category = st.selectbox(
                "Category",
                ["Grocery", "Dairy", "Snacks", "Beverages", "Personal Care"],
                index=["Grocery", "Dairy", "Snacks", "Beverages", "Personal Care"].index(product[2]),
                key=f"edit_category_{form_key}"
            )

            unit_price = st.number_input(
                "Unit Price",
                min_value=0.01,
                value=float(product[3]),
                key=f"edit_price_{form_key}"
            )

            stock_qty = st.number_input(
                "Stock Quantity",
                min_value=0,
                value=int(product[4]),
                key=f"edit_stock_{form_key}"
            )

            reorder_level = st.number_input(
                "Reorder Level",
                min_value=0,
                value=int(product[5]),
                key=f"edit_reorder_{form_key}"
            )

            expiry_date = st.date_input(
                "Expiry Date",
                value=pd.to_datetime(product[6]).date(),
                key=f"edit_expiry_{form_key}"
            )

            update = st.form_submit_button("Update Product")

            if update:

                if name.strip() == "":
                    st.error("Product name is required.")

                else:
                    conn = get_connection()
                    cursor = conn.cursor()

                    cursor.execute("""
                        UPDATE products
                        SET name = ?, category = ?, unit_price = ?,
                            stock_qty = ?, reorder_level = ?, expiry_date = ?
                        WHERE product_id = ?
                    """, (
                        name.strip(),
                        category,
                        unit_price,
                        stock_qty,
                        reorder_level,
                        expiry_date.isoformat(),
                        product[0]
                    ))

                    conn.commit()
                    conn.close()

                    st.session_state["product_updated_message"] = True
                    st.session_state["edit_product_reset"] += 1

                    st.rerun()


if st.session_state["product_updated_message"]:
    st.toast("Product updated successfully! ✅")
    st.session_state["product_updated_message"] = False


# ---------------- DELETE PRODUCT ----------------

st.subheader("🗑️ Delete Product")

if "delete_product_reset" not in st.session_state:
    st.session_state["delete_product_reset"] = 0

reset_count = st.session_state["delete_product_reset"]

conn = get_connection()
cursor = conn.cursor()

cursor.execute("SELECT product_id, name FROM products")
products = cursor.fetchall()

conn.close()

if products:

    product_options = [None] + products

    selected_product = st.selectbox(
        "Select Product to Delete",
        product_options,
        format_func=lambda x: "Select Product" if x is None else x[1],
        key=f"delete_product_{reset_count}"
    )

    confirm = st.checkbox(
        "I confirm that I want to delete this product",
        key=f"confirm_delete_{reset_count}"
    )

    if st.button("Delete Product"):

        if selected_product is None:
            st.warning("Please select a product.")

        elif confirm:
            conn = get_connection()
            cursor = conn.cursor()

            cursor.execute(
                "DELETE FROM products WHERE product_id = ?",
                (selected_product[0],)
            )

            conn.commit()
            conn.close()

            st.session_state["delete_message"] = "Product deleted successfully!"

            st.session_state["delete_product_reset"] += 1

            st.rerun()

        else:
            st.warning("Please confirm before deleting.")

    if "delete_message" in st.session_state:
        st.toast(st.session_state["delete_message"], icon="✅")
        del st.session_state["delete_message"]

else:
    st.info("No products available to delete.")


# ---------------- IMPORT PRODUCTS FROM CSV ----------------

st.subheader("📂 Import Products from CSV")

if "csv_upload_reset" not in st.session_state:
    st.session_state["csv_upload_reset"] = 0

uploaded_file = st.file_uploader(
    "Upload Products CSV",
    type=["csv"],
    key=f"csv_upload_{st.session_state['csv_upload_reset']}"
)

if uploaded_file is not None:

    import_df = pd.read_csv(uploaded_file)

    st.write("Preview:")

    st.dataframe(
        style_dataframe(import_df),
        use_container_width=True
    )

    required_columns = [
        "name",
        "category",
        "unit_price",
        "stock_qty",
        "reorder_level",
        "expiry_date"
    ]

    if not all(column in import_df.columns for column in required_columns):

        st.error("CSV is missing required columns.")

    else:

        import_df["unit_price"] = pd.to_numeric(
            import_df["unit_price"],
            errors="coerce"
        )

        import_df["stock_qty"] = pd.to_numeric(
            import_df["stock_qty"],
            errors="coerce"
        )

        import_df["reorder_level"] = pd.to_numeric(
            import_df["reorder_level"],
            errors="coerce"
        )

        invalid_data = False

        if import_df["unit_price"].isna().any() or (import_df["unit_price"] <= 0).any():
            st.error("Unit price must be greater than zero.")
            invalid_data = True

        if import_df["stock_qty"].isna().any() or (import_df["stock_qty"] < 0).any():
            st.error("Stock quantity cannot be negative.")
            invalid_data = True

        if import_df["reorder_level"].isna().any() or (import_df["reorder_level"] < 0).any():
            st.error("Reorder level cannot be negative.")
            invalid_data = True

        if not invalid_data:

            st.success("CSV format is valid!")

            if st.button("Import Products"):

                conn = get_connection()
                cursor = conn.cursor()

                for _, row in import_df.iterrows():

                    cursor.execute("""
                        INSERT INTO products
                        (name, category, unit_price, stock_qty,
                         reorder_level, expiry_date)
                        VALUES (?, ?, ?, ?, ?, ?)
                    """, (
                        row["name"],
                        row["category"],
                        row["unit_price"],
                        row["stock_qty"],
                        row["reorder_level"],
                        row["expiry_date"]
                    ))

                conn.commit()
                conn.close()

                st.success("Products imported successfully!")

                time.sleep(2)

                st.session_state["csv_upload_reset"] += 1

                st.rerun()
