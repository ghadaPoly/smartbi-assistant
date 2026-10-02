import os
import sqlite3
import random
from datetime import date, timedelta

os.makedirs("data", exist_ok=True)
conn = sqlite3.connect("data/sample_sales.db")
cursor = conn.cursor()

cursor.execute("DROP TABLE IF EXISTS sales")
cursor.execute("""
CREATE TABLE sales (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    product_name TEXT,
    category TEXT,
    quantity INTEGER,
    unit_price REAL,
    sale_date DATE,
    region TEXT
)
""")

categories = {
    "Laptop": "Electronics", "Phone": "Electronics", "T-Shirt": "Clothing",
    "Jeans": "Clothing", "Coffee": "Food", "Tea": "Food"
}
regions = ["North", "South", "East", "West"]

start_date = date(2026, 1, 1)
rows = []
for _ in range(500):
    product = random.choice(list(categories.keys()))
    rows.append((
        product,
        categories[product],
        random.randint(1, 20),
        round(random.uniform(5, 800), 2),
        (start_date + timedelta(days=random.randint(0, 270))).isoformat(),
        random.choice(regions)
    ))

cursor.executemany(
    "INSERT INTO sales (product_name, category, quantity, unit_price, sale_date, region) VALUES (?, ?, ?, ?, ?, ?)",
    rows
)
conn.commit()
conn.close()
print("Base de données créée avec succès.")