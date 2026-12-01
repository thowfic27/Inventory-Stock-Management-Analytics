<<<<<<< HEAD
# Inventory & Stock Management Analytics

A simple menu-driven project built with **NumPy + Pandas + MySQL**.

## What it does

- Records purchases (stock in) and sales (stock out)
- Shows current stock
- Gives low-stock alerts and suggests how much to reorder
- Calculates stock value at cost and at selling price
- Analyses monthly stock movement and fastest moving products
- Identifies dead stock (no sale in the last 90 days)

## How to run

```bash
pip install -r requirements.txt
python db_setup.py          # run once: creates tables and sample data
python inventory_app.py     # main menu program
```

Edit `config.py` if your MySQL user, password or port is different.

## Generating the project guide (Word document)

```bash
python create_project_guide.py
```

This creates `Inventory_Stock_Management_Project_Guide.docx` in this folder.

## Files

| File | Purpose |
| --- | --- |
| `config.py` | MySQL connection settings |
| `db_setup.py` | Creates database, tables and sample data |
| `inventory_app.py` | Main program with the eight operations |
| `create_project_guide.py` | Creates the Word project guide |
| `requirements.txt` | Packages to install |

## Idea behind the stock calculation

Current stock is always calculated as:

```
opening stock + total purchased - total sold
```

Pandas `groupby()` adds the transactions, and NumPy performs the numeric
calculations. This keeps the database simple and avoids incorrect stock values.
=======
# Inventory-Stock-Management-Analytics
Inventory Management Project
>>>>>>> 9b79d1c384151ca32003fd6f22843218ae1ccc03
