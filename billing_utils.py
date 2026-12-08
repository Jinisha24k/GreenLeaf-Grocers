from database import get_connection
from datetime import datetime


def generate_bill(items, user_id, discount_percent=0, conn=None):

    if not items:
        raise ValueError("Bill is empty!")

    if discount_percent < 0 or discount_percent > 100:
        raise ValueError("Invalid discount percentage!")

    total = sum(
        item["price"] * item["quantity"]
        for item in items
    )

    discount_amount = total * discount_percent / 100
    final_total = total - discount_amount

    close_connection = conn is None

    if conn is None:
       conn = get_connection()

    cursor = conn.cursor()
    try:
        conn.execute("BEGIN")

        # Check stock availability
        for item in items:

            if item["quantity"] <= 0:
                raise ValueError("Quantity must be greater than zero!")

            cursor.execute(
                "SELECT stock_qty FROM products WHERE product_id = ?",
                (item["product_id"],)
            )

            stock = cursor.fetchone()

            if stock is None or stock[0] < item["quantity"]:
                raise ValueError(
                    f"Insufficient stock for {item['name']}!"
                )

        # Save sale details
        now = datetime.now()

        cursor.execute("""
            INSERT INTO sales
            (sale_date, sale_time, user_id, total_amount)
            VALUES (?, ?, ?, ?)
        """, (
            now.strftime("%Y-%m-%d"),
            now.strftime("%H:%M:%S"),
            user_id,
            final_total
        ))

        sale_id = cursor.lastrowid

        # Save items and deduct stock
        for item in items:

            cursor.execute("""
                INSERT INTO sale_items
                (sale_id, product_id, quantity, price)
                VALUES (?, ?, ?, ?)
            """, (
                sale_id,
                item["product_id"],
                item["quantity"],
                item["price"]
            ))

            cursor.execute("""
                UPDATE products
                SET stock_qty = stock_qty - ?
                WHERE product_id = ?
            """, (
                item["quantity"],
                item["product_id"]
            ))

        conn.commit()

        return {
            "bill_id": sale_id,
            "date": now.strftime("%Y-%m-%d"),
            "time": now.strftime("%H:%M:%S"),
            "total": total,
            "discount_percent": discount_percent,
            "discount": discount_amount,
            "final_total": final_total
        }

    except Exception:
        conn.rollback()
        raise

    finally:
     if close_connection:
        conn.close()