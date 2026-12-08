import random
from datetime import date, timedelta
from database import get_connection
from werkzeug.security import generate_password_hash

random.seed(42)

# Product categories and names
products = {
    "Grocery": [
        "Rice", "Wheat Flour", "Sugar", "Salt", "Cooking Oil",
        "Tea", "Coffee", "Toor Dal", "Moong Dal", "Chana Dal"
    ],

    "Dairy": [
        "Milk", "Butter", "Cheese", "Paneer", "Curd",
        "Ghee", "Cream", "Buttermilk", "Yogurt", "Milk Powder"
    ],

    "Snacks": [
        "Potato Chips", "Biscuits", "Cookies", "Namkeen", "Popcorn",
        "Chocolate", "Noodles", "Pasta", "Chips", "Crackers"
    ],

    "Beverages": [
        "Orange Juice", "Apple Juice", "Cold Drink", "Mineral Water",
        "Green Tea", "Energy Drink", "Lemon Juice", "Mango Juice",
        "Soda", "Coconut Water"
    ],

    "Personal Care": [
        "Shampoo", "Soap", "Toothpaste", "Toothbrush", "Face Wash",
        "Hand Wash", "Body Lotion", "Hair Oil", "Conditioner", "Sanitizer"
    ]
}


def seed_products():
    conn = get_connection()
    cursor = conn.cursor()

    # Check existing products
    cursor.execute("SELECT COUNT(*) FROM products")
    count = cursor.fetchone()[0]

    if count > 0:
        print("Products already exist!")
        conn.close()
        return

    for category, names in products.items():
        for name in names:

            price = round(random.uniform(20, 500), 2)
            stock = random.randint(0, 100)
            reorder = random.randint(5, 20)

            expiry = date.today() + timedelta(
                days=random.randint(-10, 90)
            )

            cursor.execute("""
                INSERT INTO products
                (name, category, unit_price, stock_qty,
                 reorder_level, expiry_date)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                name, category, price, stock,
                reorder, expiry.isoformat()
            ))

    conn.commit()
    conn.close()

    print("50 products added successfully!")

def seed_suppliers():
    conn = get_connection()
    cursor = conn.cursor()

    suppliers = [
        ("Fresh Farms", "9876543210", "freshfarms@gmail.com"),
        ("Daily Needs", "9876543211", "dailyneeds@gmail.com"),
        ("Green Suppliers", "9876543212", "greensuppliers@gmail.com"),
        ("City Wholesale", "9876543213", "citywholesale@gmail.com"),
        ("Food World", "9876543214", "foodworld@gmail.com")
    ]

    cursor.executemany("""
        INSERT INTO suppliers (name, phone, email)
        VALUES (?, ?, ?)
    """, suppliers)

    conn.commit()
    conn.close()

    print("5 suppliers added successfully!")

from werkzeug.security import generate_password_hash


def seed_users():
    conn = get_connection()
    cursor = conn.cursor()

    users = [
        ("admin", generate_password_hash("admin123"), "admin"),
        ("cashier", generate_password_hash("cashier123"), "cashier")
    ]

    cursor.executemany("""
        INSERT INTO users (username, password_hash, role)
        VALUES (?, ?, ?)
    """, users)

    conn.commit()
    conn.close()

    print("Admin and cashier accounts created!")

def seed_sales():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT user_id FROM users")
    users = [row[0] for row in cursor.fetchall()]

    cursor.execute("SELECT product_id, unit_price FROM products")
    products_list = cursor.fetchall()

    if not users or not products_list:
        print("Please add users and products first!")
        conn.close()
        return

    for i in range(500):
        sale_date = date.today() - timedelta(days=random.randint(0, 180))
        sale_time = (
            f"{random.randint(9, 21):02d}:"
            f"{random.randint(0, 59):02d}:00"
        )

        user_id = random.choice(users)
        total_amount = 0

        cursor.execute("""
            INSERT INTO sales
            (sale_date, sale_time, user_id, total_amount)
            VALUES (?, ?, ?, ?)
        """, (sale_date.isoformat(), sale_time, user_id, 0))

        sale_id = cursor.lastrowid

        selected_products = random.sample(
            products_list,
            random.randint(1, 4)
        )

        for product_id, price in selected_products:
            quantity = random.randint(1, 3)
            total_amount += price * quantity

            cursor.execute("""
                INSERT INTO sale_items
                (sale_id, product_id, quantity, price)
                VALUES (?, ?, ?, ?)
            """, (sale_id, product_id, quantity, price))

        cursor.execute("""
            UPDATE sales
            SET total_amount = ?
            WHERE sale_id = ?
        """, (round(total_amount, 2), sale_id))

    conn.commit()
    conn.close()

    print("500 sales records added successfully!")

if __name__ == "__main__":
    seed_products()
    seed_suppliers()
    seed_users()
    seed_sales()

    print("GreenLeaf sample data generation completed!")