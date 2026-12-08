import sqlite3
import pytest
from werkzeug.security import generate_password_hash
from utils import verify_login
from billing_utils import generate_bill


@pytest.fixture
def test_db():
    conn = sqlite3.connect(":memory:")
    conn.execute("PRAGMA foreign_keys = ON")

    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE users (
            user_id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('admin', 'cashier'))
        )
    """)

    cursor.execute("""
        CREATE TABLE products (
            product_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            unit_price REAL NOT NULL CHECK(unit_price >= 0),
            stock_qty INTEGER NOT NULL CHECK(stock_qty >= 0),
            reorder_level INTEGER NOT NULL DEFAULT 10,
            expiry_date TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE sales (
            sale_id INTEGER PRIMARY KEY AUTOINCREMENT,
            sale_date TEXT NOT NULL,
            sale_time TEXT NOT NULL,
            user_id INTEGER,
            total_amount REAL NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(user_id)
        )
    """)

    cursor.execute("""
        CREATE TABLE sale_items (
            sale_item_id INTEGER PRIMARY KEY AUTOINCREMENT,
            sale_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL CHECK(quantity > 0),
            price REAL NOT NULL,
            FOREIGN KEY (sale_id) REFERENCES sales(sale_id),
            FOREIGN KEY (product_id) REFERENCES products(product_id)
        )
    """)

    yield conn

    conn.close()

def test_add_user(test_db):
    cursor = test_db.cursor()

    cursor.execute("""
        INSERT INTO users (username, password_hash, role)
        VALUES ('admin', 'hashed_password', 'admin')
    """)

    assert cursor.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 1


def test_duplicate_username(test_db):
    cursor = test_db.cursor()

    cursor.execute("""
        INSERT INTO users (username, password_hash, role)
        VALUES ('admin', 'hash1', 'admin')
    """)

    with pytest.raises(sqlite3.IntegrityError):
        cursor.execute("""
            INSERT INTO users (username, password_hash, role)
            VALUES ('admin', 'hash2', 'cashier')
        """)


def test_invalid_user_role(test_db):
    cursor = test_db.cursor()

    with pytest.raises(sqlite3.IntegrityError):
        cursor.execute("""
            INSERT INTO users (username, password_hash, role)
            VALUES ('user1', 'hash', 'manager')
        """)


def test_add_product(test_db):
    cursor = test_db.cursor()

    cursor.execute("""
        INSERT INTO products
        (name, category, unit_price, stock_qty)
        VALUES ('Rice', 'Grocery', 60, 20)
    """)

    assert cursor.execute("SELECT COUNT(*) FROM products").fetchone()[0] == 1


def test_negative_product_price(test_db):
    cursor = test_db.cursor()

    with pytest.raises(sqlite3.IntegrityError):
        cursor.execute("""
            INSERT INTO products
            (name, category, unit_price, stock_qty)
            VALUES ('Rice', 'Grocery', -10, 20)
        """)
def test_negative_stock(test_db):
    cursor = test_db.cursor()

    with pytest.raises(sqlite3.IntegrityError):
        cursor.execute("""
            INSERT INTO products
            (name, category, unit_price, stock_qty)
            VALUES ('Milk', 'Dairy', 50, -5)
        """)


def test_zero_quantity(test_db):
    cursor = test_db.cursor()

    with pytest.raises(sqlite3.IntegrityError):
        cursor.execute("""
            INSERT INTO sale_items
            (sale_id, product_id, quantity, price)
            VALUES (1, 1, 0, 50)
        """)


def test_add_sale(test_db):
    cursor = test_db.cursor()

    cursor.execute("""
        INSERT INTO users (username, password_hash, role)
        VALUES ('cashier', 'hash', 'cashier')
    """)

    cursor.execute("""
        INSERT INTO sales
        (sale_date, sale_time, user_id, total_amount)
        VALUES ('2026-12-02', '10:00:00', 1, 500)
    """)

    assert cursor.execute("SELECT COUNT(*) FROM sales").fetchone()[0] == 1


def test_invalid_sale_user(test_db):
    cursor = test_db.cursor()

    with pytest.raises(sqlite3.IntegrityError):
        cursor.execute("""
            INSERT INTO sales
            (sale_date, sale_time, user_id, total_amount)
            VALUES ('2026-12-02', '10:00:00', 99, 500)
        """)


def test_stock_deduction(test_db):
    cursor = test_db.cursor()

    cursor.execute("""
        INSERT INTO products
        (name, category, unit_price, stock_qty)
        VALUES ('Rice', 'Grocery', 60, 20)
    """)

    cursor.execute("""
        UPDATE products
        SET stock_qty = stock_qty - 5
        WHERE product_id = 1
    """)

    stock = cursor.execute("""
        SELECT stock_qty FROM products WHERE product_id = 1
    """).fetchone()[0]

    assert stock == 15

def test_valid_login(test_db, monkeypatch):
    password_hash = generate_password_hash("admin123")

    test_db.execute("""
        INSERT INTO users (username, password_hash, role)
        VALUES ('admin', ?, 'admin')
    """, (password_hash,))

    monkeypatch.setattr(
        "utils.get_connection",
        lambda: test_db
    )

    result = verify_login("admin", "admin123")

    assert result is not None
    assert result["username"] == "admin"
    assert result["role"] == "admin"


def test_invalid_login(test_db, monkeypatch):
    password_hash = generate_password_hash("admin123")

    test_db.execute("""
        INSERT INTO users (username, password_hash, role)
        VALUES ('admin', ?, 'admin')
    """, (password_hash,))

    monkeypatch.setattr(
        "utils.get_connection",
        lambda: test_db
    )

    result = verify_login("admin", "wrongpassword")

    assert result is None

def test_generate_bill(test_db):
    cursor = test_db.cursor()

    # Create cashier
    cursor.execute("""
        INSERT INTO users (username, password_hash, role)
        VALUES ('cashier', 'hash', 'cashier')
    """)

    # Create product
    cursor.execute("""
        INSERT INTO products
        (name, category, unit_price, stock_qty)
        VALUES ('Rice', 'Grocery', 60, 20)
    """)

    test_db.commit()

    # Generate bill
    result = generate_bill(
        items=[{
            "product_id": 1,
            "name": "Rice",
            "price": 60,
            "quantity": 2
        }],
        user_id=1,
        conn=test_db
    )

    # Check bill amount
    assert result["final_total"] == 120

    # Check sale record
    assert cursor.execute(
        "SELECT COUNT(*) FROM sales"
    ).fetchone()[0] == 1

    # Check sale item
    assert cursor.execute(
        "SELECT quantity FROM sale_items"
    ).fetchone()[0] == 2

    # Check remaining stock
    stock = cursor.execute(
        "SELECT stock_qty FROM products WHERE product_id = 1"
    ).fetchone()[0]

    assert stock == 18
    test_db.commit()

def test_insufficient_stock(test_db):
    cursor = test_db.cursor()

    cursor.execute("""
        INSERT INTO products
        (name, category, unit_price, stock_qty)
        VALUES ('Milk', 'Dairy', 50, 5)
    """)

    test_db.commit()

    with pytest.raises(ValueError, match="Insufficient stock"):
        generate_bill(
            items=[{
                "product_id": 1,
                "name": "Milk",
                "price": 50,
                "quantity": 10
            }],
            user_id=1,
            conn=test_db
        )

    # No sale should be created
    assert cursor.execute(
        "SELECT COUNT(*) FROM sales"
    ).fetchone()[0] == 0

    # Stock should remain unchanged
    stock = cursor.execute(
        "SELECT stock_qty FROM products WHERE product_id = 1"
    ).fetchone()[0]

    assert stock == 5
    test_db.commit()

def test_bill_discount(test_db):
    cursor = test_db.cursor()

    cursor.execute("""
        INSERT INTO users (username, password_hash, role)
        VALUES ('cashier', 'hash', 'cashier')
    """)

    cursor.execute("""
        INSERT INTO products
        (name, category, unit_price, stock_qty)
        VALUES ('Rice', 'Grocery', 100, 20)
    """)

    test_db.commit()

    result = generate_bill(
        items=[{
            "product_id": 1,
            "name": "Rice",
            "price": 100,
            "quantity": 2
        }],
        user_id=1,
        discount_percent=10,
        conn=test_db
    )

    assert result["total"] == 200
    assert result["discount"] == 20
    assert result["final_total"] == 180

    test_db.commit()
def test_invalid_bill_quantity(test_db):
    cursor = test_db.cursor()

    cursor.execute("""
        INSERT INTO products
        (name, category, unit_price, stock_qty)
        VALUES ('Rice', 'Grocery', 60, 20)
    """)

    test_db.commit()

    with pytest.raises(ValueError, match="Quantity must be greater than zero"):
        generate_bill(
            items=[{
                "product_id": 1,
                "name": "Rice",
                "price": 60,
                "quantity": 0
            }],
            user_id=1,
            conn=test_db
        )

    assert cursor.execute(
        "SELECT COUNT(*) FROM sales"
    ).fetchone()[0] == 0

    stock = cursor.execute(
        "SELECT stock_qty FROM products WHERE product_id = 1"
    ).fetchone()[0]

    assert stock == 20

def test_empty_bill(test_db):
    with pytest.raises(ValueError, match="Bill is empty"):
        generate_bill(
            items=[],
            user_id=1,
            conn=test_db
        )

    assert test_db.execute(
        "SELECT COUNT(*) FROM sales"
    ).fetchone()[0] == 0