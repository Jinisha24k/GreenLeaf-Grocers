
import streamlit as st
import pandas as pd
from database import get_connection
from billing_utils import generate_bill


def get_available_stock(product_id):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT stock_qty FROM products WHERE product_id = ?",
        (product_id,)
    )

    stock = cursor.fetchone()[0]
    conn.close()

    return stock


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

/* Input fields */
.stNumberInput input {
    background-color: #F3F7F0 !important;
    color: #245C3A !important;
    border: 1px solid #B5C9B3 !important;
    border-radius: 8px !important;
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

/* Metric text */
[data-testid="stMetricValue"],
[data-testid="stMetricLabel"] {
    color: #245C3A !important;
}

/* Metric label text */
[data-testid="stMetricLabel"] p {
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
            "selector": "td",
            "props": [
                ("border", "1px solid #245C3A")
            ]
        }
    ])

    return styled_df

st.title("🧾 Billing System")

# Initialize session state
if "cart" not in st.session_state:
    st.session_state.cart = []

if "last_bill" not in st.session_state:
    st.session_state.last_bill = None

if "billing_reset" not in st.session_state:
    st.session_state.billing_reset = 0


# Login and role check
if "user" not in st.session_state or st.session_state.user is None:
    st.warning("Please login first.")
    st.stop()

if st.session_state.user["role"] not in ["admin", "cashier"]:
    st.error("Access denied!")
    st.stop()


# Fetch available products
conn = get_connection()

products_df = pd.read_sql_query("""
    SELECT product_id, name, unit_price, stock_qty
    FROM products
    WHERE stock_qty > 0
""", conn)

conn.close()


st.subheader("Available Products")
st.dataframe(
    style_dataframe(products_df),
    use_container_width=True
)

# --------------------------------------------------
# SHOW BILL DETAILS AFTER GENERATION
# --------------------------------------------------

if st.session_state.last_bill:

    bill = st.session_state.last_bill

    st.success("✅ Bill Generated Successfully!")

    st.subheader(f"🧾 Bill ID: {bill['bill_id']}")

    st.write("Date:", bill["date"])
    st.write("Time:", bill["time"])

    bill_items_df = pd.DataFrame(bill["items"])

    bill_items_df["Amount"] = (
        bill_items_df["price"] * bill_items_df["quantity"]
    )

    st.dataframe(
       style_dataframe(
            bill_items_df[["name", "quantity", "price", "Amount"]]
       ),
       use_container_width=True
    )

    st.write(f"Subtotal: ₹{bill['total']:,.2f}")

    st.write(
        f"Discount ({bill['discount_percent']}%): "
        f"₹{bill['discount']:,.2f}"
    )

    st.metric(
        "Final Amount",
        f"₹{bill['final_total']:,.2f}"
    )

    # Prepare CSV download
    download_df = bill_items_df.copy()

    download_df = download_df.rename(columns={
        "name": "Product",
        "quantity": "Quantity",
        "price": "Unit Price",
        "Amount": "Item Total"
    })

    download_df["Bill ID"] = bill["bill_id"]
    download_df["Date"] = bill["date"]
    download_df["Time"] = bill["time"]
    download_df["Subtotal"] = bill["total"]
    download_df["Discount (%)"] = bill["discount_percent"]
    download_df["Discount Amount"] = bill["discount"]
    download_df["Final Amount"] = bill["final_total"]

    st.download_button(
        label="⬇️ Download Bill as CSV",
        data=download_df.to_csv(index=False).encode("utf-8"),
        file_name=f"GreenLeaf_Bill_{bill['bill_id']}.csv",
        mime="text/csv"
    )

    #st.divider()

    # Start New Bill
    if st.button("🆕 Start New Bill"):
        st.session_state.last_bill = None
        st.session_state.cart = []
        st.session_state.billing_reset += 1
        st.rerun()

else:

    st.subheader("➕ Add Products to Bill")

    if not products_df.empty:

        selected_product = st.selectbox(
            "Select Product",
            products_df["product_id"],
            index=None,
            placeholder="Select a product",
            format_func=lambda x: products_df.loc[
                products_df["product_id"] == x, "name"
            ].iloc[0],
            key=f"selected_product_{st.session_state.billing_reset}"
        )

        if selected_product is not None:

            product_row = products_df[
                products_df["product_id"] == selected_product
            ].iloc[0]

            st.write("Price: ₹", product_row["unit_price"])
            st.write("Available Stock:", product_row["stock_qty"])

            quantity = st.number_input(
                "Quantity",
                min_value=0,
                max_value=int(product_row["stock_qty"]),
                step=1,
                key=f"add_quantity_{selected_product}_{st.session_state.billing_reset}"
            )

            if st.button("Add to Bill"):

                if quantity <= 0:
                    st.error("Quantity must be greater than zero.")

                else:

                    existing_product = next(
                        (
                            item for item in st.session_state.cart
                            if item["product_id"] == selected_product
                        ),
                        None
                    )

                    if existing_product:

                        new_quantity = (
                            existing_product["quantity"] + quantity
                        )

                        if new_quantity <= product_row["stock_qty"]:
                            existing_product["quantity"] = new_quantity
                            st.success("Quantity updated in bill!")

                        else:
                            st.error("Not enough stock available!")

                    else:

                        st.session_state.cart.append({
                            "product_id": int(selected_product),
                            "name": product_row["name"],
                            "price": float(product_row["unit_price"]),
                            "quantity": int(quantity)
                        })

                        st.success("Product added to bill!")

    else:
        st.info("No products available in stock.")


    if st.session_state.cart:

        st.subheader("🛒 Current Bill")

        cart_df = pd.DataFrame(st.session_state.cart)

        st.dataframe(
            style_dataframe(cart_df),
            use_container_width=True
       )

        # Edit Cart
        st.subheader("✏️ Edit Cart")

        for index, item in enumerate(st.session_state.cart):

            col1, col2, col3 = st.columns(
                [3, 2, 1],
                vertical_alignment="center"
            )

            col1.markdown(
                f"<div style='padding-top: 28px'>{item['name']}</div>",
                unsafe_allow_html=True
            )

            available_stock = get_available_stock(item["product_id"])

            if available_stock < 1:
                st.error(f"{item['name']} is out of stock!")
                continue

            new_quantity = col2.number_input(
                "Quantity",
                min_value=1,
                max_value=available_stock,
                value=min(item["quantity"], available_stock),
                key=f"cart_quantity_{item['product_id']}_{st.session_state.billing_reset}"
            )

            if new_quantity != item["quantity"]:
                item["quantity"] = new_quantity
                st.rerun()

            col3.markdown(
                "<div style='height: 28px'></div>",
                unsafe_allow_html=True
            )

            if col3.button(
                "Remove",
                key=f"remove_{item['product_id']}"
            ):

                product_id_to_remove = item["product_id"]

                st.session_state.cart = [
                    cart_item
                    for cart_item in st.session_state.cart
                    if cart_item["product_id"] != product_id_to_remove
                ]

                st.rerun()


        # Total Amount
        total = sum(
            item["price"] * item["quantity"]
            for item in st.session_state.cart
        )

        st.metric("Total Amount", f"₹{total:,.2f}")


        # Discount
        discount_percent = st.number_input(
            "Discount (%)",
            min_value=0.0,
            max_value=100.0,
            value=0.0,
            step=1.0,
            key=f"discount_{st.session_state.billing_reset}"
        )

        discount_amount = total * discount_percent / 100

        final_total = total - discount_amount

        st.write(f"Discount Amount: ₹{discount_amount:,.2f}")

        st.metric(
            "Final Bill Amount",
            f"₹{final_total:,.2f}"
        )


        # Generate Bill
        if st.button("Generate Bill"):

            try:

                bill_items = st.session_state.cart.copy()

                bill_details = generate_bill(
                    items=bill_items,
                    user_id=st.session_state.user["user_id"],
                    discount_percent=discount_percent
                )

                st.session_state.last_bill = {
                    **bill_details,
                    "items": bill_items
                }

                st.session_state.cart = []

                st.rerun()

            except Exception as e:
                st.error(f"Bill generation failed: {e}")

    else:
        st.info("Your bill is empty.")
