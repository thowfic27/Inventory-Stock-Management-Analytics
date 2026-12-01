"""
STEP 1: Run this file once before using the main program.

    python db_setup.py

It creates the database, the three tables and some sample data.
Running it again is safe: it will not delete your own records.
"""

from datetime import date, timedelta

from mysql.connector import Error

from config import DB_NAME, get_connection

# Each product: name, category, cost price, selling price, reorder level, opening stock
PRODUCTS = [
    ("Laptop",       "Electronics", 45000.00, 52000.00,  3,   8),
    ("Mouse",        "Electronics",   300.00,   450.00, 10,  25),
    ("Keyboard",     "Electronics",   700.00,   950.00,  8,  12),
    ("Monitor",      "Electronics",  3500.00,  4800.00,  5,   6),
    ("Headphones",   "Electronics",  1200.00,  1800.00, 10,  18),
    ("USB Cable",    "Accessories",    80.00,   150.00, 50, 120),
    ("Webcam",       "Electronics",   900.00,  1400.00,  5,   4),
    ("Notebook",     "Stationery",     40.00,    60.00, 30,  80),
    ("Pen",          "Stationery",     10.00,    20.00, 100, 250),
    ("Office Chair", "Furniture",    2500.00,  3500.00,  4,   5),
]

# Each purchase: product number (1-10), days ago, supplier, quantity, unit cost
PURCHASES = [
    (1,  90, "Tech Distributors",  5, 44000.00),
    (2,  80, "Tech Distributors", 10,   280.00),
    (3,  75, "KeyWorks",          10,   650.00),
    (5,  60, "Sound House",       10,  1150.00),
    (6,  50, "Cable World",       50,    70.00),
    (8,  40, "Paper Mart",        40,    38.00),
]

# Each sale: product number (1-10), days ago, customer, quantity, unit price
SALES = [
    (1,  15, "Ravi",         2, 52000.00),
    (1,  40, "Sita",         1, 52000.00),
    (2,  10, "Arjun",       14,   450.00),
    (2,  25, "Kavya",        8,   450.00),
    (2,   2, "Rahul",        6,   450.00),
    (3,  12, "Meera",        9,   950.00),
    (4,  20, "John",         4,  4800.00),
    (5,   8, "Anu",          5,  1800.00),
    (5,  30, "Tom",          3,  1800.00),
    (6,   7, "Shop A",      20,   150.00),
    (6,  35, "Shop B",      15,   150.00),
    (7, 120, "Old Customer", 1,  1400.00),
    (8,   9, "College",     30,    60.00),
    (8,  45, "Office",      20,    60.00),
]


def create_tables(cursor):
    """Create the three tables if they do not exist yet."""
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS products (
            product_id    INT AUTO_INCREMENT PRIMARY KEY,
            name          VARCHAR(100) NOT NULL,
            category      VARCHAR(50)  NOT NULL,
            cost_price    DECIMAL(10,2) NOT NULL,
            selling_price DECIMAL(10,2) NOT NULL,
            reorder_level INT NOT NULL,
            opening_stock INT NOT NULL
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS purchases (
            purchase_id   INT AUTO_INCREMENT PRIMARY KEY,
            product_id    INT NOT NULL,
            purchase_date DATE NOT NULL,
            supplier      VARCHAR(100),
            quantity      INT NOT NULL,
            unit_cost     DECIMAL(10,2) NOT NULL
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sales (
            sale_id    INT AUTO_INCREMENT PRIMARY KEY,
            product_id INT NOT NULL,
            sale_date  DATE NOT NULL,
            customer   VARCHAR(100),
            quantity   INT NOT NULL,
            unit_price DECIMAL(10,2) NOT NULL
        )
    """)


def insert_sample_data(cursor):
    """Insert the sample rows only when the database is empty."""
    cursor.execute("SELECT COUNT(*) FROM products")
    if cursor.fetchone()[0] > 0:
        print("Sample data is already present. Your records are unchanged.")
        return

    product_ids = []
    for product in PRODUCTS:
        cursor.execute("""
            INSERT INTO products
                (name, category, cost_price, selling_price, reorder_level, opening_stock)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, product)
        product_ids.append(cursor.lastrowid)

    today = date.today()
    for number, days_ago, supplier, quantity, unit_cost in PURCHASES:
        cursor.execute("""
            INSERT INTO purchases
                (product_id, purchase_date, supplier, quantity, unit_cost)
            VALUES (%s, %s, %s, %s, %s)
        """, (product_ids[number - 1], today - timedelta(days=days_ago),
              supplier, quantity, unit_cost))

    for number, days_ago, customer, quantity, unit_price in SALES:
        cursor.execute("""
            INSERT INTO sales
                (product_id, sale_date, customer, quantity, unit_price)
            VALUES (%s, %s, %s, %s, %s)
        """, (product_ids[number - 1], today - timedelta(days=days_ago),
              customer, quantity, unit_price))

    print(f"Inserted {len(PRODUCTS)} products, {len(PURCHASES)} purchases "
          f"and {len(SALES)} sales.")


def main():
    try:
        # First connect without a database so CREATE DATABASE is possible.
        connection = get_connection(database=False)
        cursor = connection.cursor()
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS {DB_NAME}")
        cursor.close()
        connection.close()

        connection = get_connection()
        cursor = connection.cursor()
        create_tables(cursor)
        insert_sample_data(cursor)
        connection.commit()
        cursor.close()
        connection.close()
        print("\nSetup complete. Now run:  python inventory_app.py")
    except Error as problem:
        print("MySQL error:", problem)
        print("Check the settings in config.py and make sure MySQL is running.")


if __name__ == "__main__":
    main()
