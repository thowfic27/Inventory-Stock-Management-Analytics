"""
Inventory & Stock Management Analytics
--------------------------------------
A menu-driven Python program that uses only NumPy, Pandas and MySQL.

Current stock is calculated from:
    opening stock + total purchases - total sales
So every purchase or sale is simply added as a new row in MySQL.
"""

from datetime import date

import numpy as np
import pandas as pd
from mysql.connector import Error

from config import get_connection


# ---------------------------------------------------------------------------
# Small helper functions
# ---------------------------------------------------------------------------

def read_query(connection, query):
    """Run a SELECT query and return the result as a Pandas DataFrame."""
    cursor = connection.cursor()
    try:
        cursor.execute(query)
        column_names = [column[0] for column in cursor.description]
        return pd.DataFrame(cursor.fetchall(), columns=column_names)
    finally:
        cursor.close()


def load_stock(connection):
    """Return three DataFrames: current stock, purchases and sales."""
    products = read_query(connection, "SELECT * FROM products ORDER BY product_id")
    purchases = read_query(connection, "SELECT * FROM purchases ORDER BY purchase_date")
    sales = read_query(connection, "SELECT * FROM sales ORDER BY sale_date")

    # groupby adds up the quantities of every product
    bought = purchases.groupby("product_id")["quantity"].sum()
    sold = sales.groupby("product_id")["quantity"].sum()

    stock = products.copy()
    stock["purchased"] = stock["product_id"].map(bought).fillna(0).astype(int)
    stock["sold"] = stock["product_id"].map(sold).fillna(0).astype(int)
    stock["quantity"] = stock["opening_stock"] + stock["purchased"] - stock["sold"]

    # MySQL DECIMAL values are converted to ordinary numbers for calculations
    for column in ["cost_price", "selling_price"]:
        stock[column] = pd.to_numeric(stock[column]).astype(float)
    return stock, purchases, sales


def show_table(frame, title, columns=None):
    """Print a DataFrame in a simple, easy-to-read form."""
    print("\n" + title)
    print("-" * len(title))
    if frame.empty:
        print("No records found.")
        return
    table = frame[columns] if columns else frame
    print(table.to_string(index=False))


def ask_integer(prompt, smallest=1):
    """Ask the user for a positive whole number."""
    while True:
        answer = input(prompt).strip()
        if answer.isdigit() and int(answer) >= smallest:
            return int(answer)
        print(f"Please enter a whole number of {smallest} or more.")


def ask_float(prompt, default=None):
    """Ask the user for an amount of money; Enter uses the default value."""
    while True:
        answer = input(prompt).strip()
        if answer == "" and default is not None:
            return float(default)
        try:
            amount = float(answer)
            if amount > 0:
                return amount
        except ValueError:
            pass
        print("Please enter a number greater than zero.")


def ask_date(prompt):
    """Ask for a date in YYYY-MM-DD form; Enter means today."""
    answer = input(prompt).strip()
    if answer == "":
        return date.today()
    try:
        return date.fromisoformat(answer)
    except ValueError:
        print("That date is not valid, so today's date is used.")
        return date.today()


# ---------------------------------------------------------------------------
# The eight operations of the project
# ---------------------------------------------------------------------------

def view_stock(connection):
    """1. Show the stock that is available right now."""
    stock, _, _ = load_stock(connection)
    show_table(stock, "CURRENT STOCK", [
        "product_id", "name", "category", "quantity",
        "reorder_level", "cost_price", "selling_price",
    ])
    print(f"\nProducts: {len(stock)}   Units in stock: {int(stock['quantity'].sum())}")


def record_purchase(connection):
    """2. Add a purchase. This is stock moving IN."""
    stock, _, _ = load_stock(connection)
    show_table(stock, "PRODUCT LIST", ["product_id", "name", "quantity", "cost_price"])

    product_id = ask_integer("\nProduct id for purchase: ")
    chosen = stock[stock["product_id"] == product_id]
    if chosen.empty:
        print("There is no product with that id.")
        return

    product = chosen.iloc[0]
    quantity = ask_integer("Quantity purchased: ")
    unit_cost = ask_float(f"Unit cost (Enter = {product['cost_price']:.2f}): ",
                          product["cost_price"])
    supplier = input("Supplier name (Enter = Unknown): ").strip() or "Unknown"
    purchase_date = ask_date("Purchase date YYYY-MM-DD (Enter = today): ")

    cursor = connection.cursor()
    cursor.execute("""
        INSERT INTO purchases (product_id, purchase_date, supplier, quantity, unit_cost)
        VALUES (%s, %s, %s, %s, %s)
    """, (product_id, purchase_date, supplier, quantity, unit_cost))
    connection.commit()
    cursor.close()
    print(f"\nSaved: {quantity} units of {product['name']} purchased from {supplier}.")


def record_sale(connection):
    """3. Add a sale. This is stock moving OUT."""
    stock, _, _ = load_stock(connection)
    show_table(stock, "PRODUCT LIST", ["product_id", "name", "quantity", "selling_price"])

    product_id = ask_integer("\nProduct id for sale: ")
    chosen = stock[stock["product_id"] == product_id]
    if chosen.empty:
        print("There is no product with that id.")
        return

    product = chosen.iloc[0]
    available = int(product["quantity"])
    print(f"Available stock: {available} units")
    quantity = ask_integer("Quantity sold: ")
    if quantity > available:
        print(f"Sale not recorded. Only {available} units are available.")
        return

    unit_price = ask_float(f"Selling price (Enter = {product['selling_price']:.2f}): ",
                           product["selling_price"])
    customer = input("Customer name (Enter = Walk-in): ").strip() or "Walk-in"
    sale_date = ask_date("Sale date YYYY-MM-DD (Enter = today): ")

    cursor = connection.cursor()
    cursor.execute("""
        INSERT INTO sales (product_id, sale_date, customer, quantity, unit_price)
        VALUES (%s, %s, %s, %s, %s)
    """, (product_id, sale_date, customer, quantity, unit_price))
    connection.commit()
    cursor.close()
    print(f"\nSaved: {quantity} units of {product['name']} sold to {customer}.")


def show_transactions(connection):
    """4. Purchase and sales tracking."""
    _, purchases, sales = load_stock(connection)
    names = read_query(connection, "SELECT product_id, name FROM products")

    # unit_cost and unit_price come from MySQL as Decimal, so convert them
    purchases["unit_cost"] = pd.to_numeric(purchases["unit_cost"]).astype(float)
    sales["unit_price"] = pd.to_numeric(sales["unit_price"]).astype(float)
    purchases["total_cost"] = purchases["quantity"] * purchases["unit_cost"]
    sales["total_amount"] = sales["quantity"] * sales["unit_price"]

    purchases = purchases.merge(names, on="product_id", how="left")
    sales = sales.merge(names, on="product_id", how="left")

    show_table(purchases, "PURCHASE TRACKING", [
        "purchase_id", "purchase_date", "name", "supplier",
        "quantity", "unit_cost", "total_cost",
    ])
    show_table(sales, "SALES TRACKING", [
        "sale_id", "sale_date", "name", "customer",
        "quantity", "unit_price", "total_amount",
    ])
    print(f"\nTotal purchase value : {np.sum(purchases['total_cost']):,.2f}")
    print(f"Total sales revenue  : {np.sum(sales['total_amount']):,.2f}")


def low_stock_alerts(connection):
    """5. Low-stock alert: find products that need replenishment."""
    stock, _, _ = load_stock(connection)
    low = stock[stock["quantity"] <= stock["reorder_level"]].copy()

    if low.empty:
        print("\nNo product is below its reorder level.")
        return

    # NumPy handles the array-style comparisons and additions
    low["shortage"] = np.maximum(low["reorder_level"] - low["quantity"], 0)
    low["suggested_order"] = np.maximum(2 * low["reorder_level"] - low["quantity"],
                                        low["shortage"])
    low = low.sort_values("quantity")

    show_table(low, "LOW-STOCK ALERT - PRODUCTS TO REPLENISH", [
        "product_id", "name", "quantity", "reorder_level",
        "shortage", "suggested_order", "cost_price",
    ])
    order_value = np.sum(low["suggested_order"] * low["cost_price"])
    print(f"\nCost of suggested orders: {order_value:,.2f}")


def stock_valuation(connection):
    """6. Find out what the stock is worth."""
    stock, _, _ = load_stock(connection)
    stock["value_at_cost"] = stock["quantity"] * stock["cost_price"]
    stock["value_at_selling_price"] = stock["quantity"] * stock["selling_price"]

    show_table(stock, "STOCK VALUATION", [
        "product_id", "name", "quantity", "cost_price",
        "value_at_cost", "selling_price", "value_at_selling_price",
    ])
    print(f"\nTotal stock value at cost   : {np.sum(stock['value_at_cost']):,.2f}")
    print(f"Total stock value at selling: {np.sum(stock['value_at_selling_price']):,.2f}")

    by_category = stock.groupby("category", as_index=False).agg(
        products=("product_id", "count"),
        units=("quantity", "sum"),
        value_at_cost=("value_at_cost", "sum"),
    )
    show_table(by_category, "VALUATION BY CATEGORY")


def stock_movement_analysis(connection):
    """7. Analyse how stock moved in and out, month by month."""
    stock, purchases, sales = load_stock(connection)

    purchases["month"] = pd.to_datetime(purchases["purchase_date"]).dt.to_period("M").astype(str)
    sales["month"] = pd.to_datetime(sales["sale_date"]).dt.to_period("M").astype(str)

    stock_in = purchases.groupby("month")["quantity"].sum()
    stock_out = sales.groupby("month")["quantity"].sum()
    movement = pd.concat([
        stock_in.rename("stock_in"), stock_out.rename("stock_out")
    ], axis=1).fillna(0).astype(int).reset_index()
    movement["net_movement"] = movement["stock_in"].to_numpy() - movement["stock_out"].to_numpy()

    show_table(movement.sort_values("month"), "MONTHLY STOCK MOVEMENT")
    print("(net movement = stock in - stock out)")

    stock["stock_in"] = stock["product_id"].map(
        purchases.groupby("product_id")["quantity"].sum()).fillna(0).astype(int)
    stock["stock_out"] = stock["product_id"].map(
        sales.groupby("product_id")["quantity"].sum()).fillna(0).astype(int)
    stock["total_movement"] = stock["stock_in"] + stock["stock_out"]
    fastest = stock.sort_values("total_movement", ascending=False).head(5)

    show_table(fastest, "TOP 5 PRODUCTS BY STOCK MOVEMENT", [
        "name", "stock_in", "stock_out", "total_movement", "quantity",
    ])


def dead_stock_identification(connection):
    """8. Find goods that have not sold for 90 days but are still in stock."""
    stock, _, sales = load_stock(connection)
    sales["sale_date"] = pd.to_datetime(sales["sale_date"])

    cutoff = pd.Timestamp(date.today()) - pd.Timedelta(days=90)
    recent_products = sales.loc[sales["sale_date"] >= cutoff, "product_id"].unique()
    last_sale = sales.groupby("product_id")["sale_date"].max()

    dead = stock[(stock["quantity"] > 0) &
                 (~stock["product_id"].isin(recent_products))].copy()
    if dead.empty:
        print("\nNo dead stock found. Every product sold in the last 90 days.")
        return

    dead["last_sale_date"] = (dead["product_id"].map(last_sale).dt.date
                              .astype(object).fillna("Never sold"))
    dead["value_locked"] = dead["quantity"] * dead["cost_price"]
    dead = dead.sort_values("value_locked", ascending=False)

    show_table(dead, "DEAD STOCK (no sale in the last 90 days)", [
        "product_id", "name", "quantity", "last_sale_date", "value_locked",
    ])
    print(f"\nTotal money locked in dead stock: "
          f"{np.sum(dead['value_locked']):,.2f}")


# ---------------------------------------------------------------------------
# Main menu
# ---------------------------------------------------------------------------

MENU = [
    ("1", "View current stock"),
    ("2", "Record a purchase (stock in)"),
    ("3", "Record a sale (stock out)"),
    ("4", "Purchase and sales tracking"),
    ("5", "Low-stock alert / need replenishment"),
    ("6", "Stock valuation"),
    ("7", "Stock movement analysis"),
    ("8", "Dead stock identification"),
    ("0", "Exit"),
]


def main():
    try:
        connection = get_connection()
    except Error as problem:
        print("Could not connect to MySQL:", problem)
        print("First run: python db_setup.py   and check config.py")
        return

    print("=" * 52)
    print(" INVENTORY & STOCK MANAGEMENT ANALYTICS")
    print(" NumPy + Pandas + MySQL")
    print("=" * 52)

    actions = {
        "1": view_stock,
        "2": record_purchase,
        "3": record_sale,
        "4": show_transactions,
        "5": low_stock_alerts,
        "6": stock_valuation,
        "7": stock_movement_analysis,
        "8": dead_stock_identification,
    }

    while True:
        print("\nMAIN MENU")
        for number, label in MENU:
            print(f"  {number}. {label}")
        choice = input("\nChoose an option: ").strip()

        if choice == "0":
            break
        if choice not in actions:
            print("Please choose one of the numbers in the menu.")
            continue
        try:
            actions[choice](connection)
        except Error as problem:
            print("Database error:", problem)
        input("\nPress Enter to continue...")

    connection.close()
    print("Thank you. Program closed.")


if __name__ == "__main__":
    main()
