"""Seed the ecommerce database with realistic fake data (re-runnable)."""
import os
import random
from datetime import datetime, timedelta
from urllib.parse import quote_plus

from dotenv import load_dotenv
from faker import Faker
from sqlalchemy import create_engine, text

load_dotenv()
random.seed(42)
Faker.seed(42)
fake = Faker("en_IN")

N_CUSTOMERS, N_PRODUCTS, N_EMPLOYEES = 1000, 200, 20
N_ORDERS, N_REVIEWS = 5000, 2000

user = os.getenv("SEED_DB_USER", "root")
pwd = os.getenv("SEED_DB_PASSWORD")
if not pwd:
    raise SystemExit("Set SEED_DB_PASSWORD in .env first.")

url = (
    f"mysql+pymysql://{user}:{quote_plus(pwd)}"
    f"@{os.getenv('DB_HOST', 'localhost')}:{os.getenv('DB_PORT', '3306')}"
    f"/{os.getenv('DB_NAME', 'ecommerce')}"
)
engine = create_engine(url)

CATEGORIES = {
    "Electronics": ["Headphones", "Smartwatch", "Speaker", "Power Bank", "Webcam"],
    "Clothing": ["T-Shirt", "Jeans", "Jacket", "Kurta", "Sneakers"],
    "Home & Kitchen": ["Mixer", "Cookware Set", "Water Bottle", "Lamp", "Bedsheet"],
    "Books": ["Novel", "Textbook", "Comic", "Cookbook", "Biography"],
    "Sports": ["Cricket Bat", "Yoga Mat", "Dumbbells", "Football", "Racket"],
    "Beauty": ["Face Wash", "Perfume", "Moisturizer", "Shampoo", "Lipstick"],
    "Toys": ["Puzzle", "Board Game", "RC Car", "Building Blocks", "Doll"],
    "Grocery": ["Tea Pack", "Coffee Beans", "Dry Fruits", "Olive Oil", "Snack Box"],
}
ADJ = ["Premium", "Classic", "Smart", "Eco", "Pro", "Ultra", "Compact", "Deluxe"]
DEPARTMENTS = ["Sales", "Support", "Operations", "Marketing"]
ORDER_STATUS = (["completed", "shipped", "pending", "cancelled"], [60, 15, 15, 10])
RATINGS = ([1, 2, 3, 4, 5], [5, 7, 13, 35, 40])

now = datetime.now()
start = now - timedelta(days=730)


def rand_dt(a, b):
    return a + timedelta(seconds=random.randint(0, int((b - a).total_seconds())))


with engine.begin() as conn:
    conn.execute(text("SET FOREIGN_KEY_CHECKS=0"))
    for t in ["reviews", "payments", "order_items", "orders",
              "employees", "products", "categories", "customers"]:
        conn.execute(text(f"TRUNCATE TABLE {t}"))
    conn.execute(text("SET FOREIGN_KEY_CHECKS=1"))

    # categories
    cat_names = list(CATEGORIES)
    conn.execute(
        text("INSERT INTO categories (category_id, name) VALUES (:i, :n)"),
        [{"i": i + 1, "n": n} for i, n in enumerate(cat_names)],
    )

    # products
    products = []
    for pid in range(1, N_PRODUCTS + 1):
        cid = random.randint(1, len(cat_names))
        noun = random.choice(CATEGORIES[cat_names[cid - 1]])
        price = round(random.uniform(99, 9999), 2)
        products.append({
            "i": pid, "n": f"{random.choice(ADJ)} {noun}", "c": cid,
            "p": price, "co": round(price * random.uniform(0.5, 0.8), 2),
            "s": random.randint(0, 500), "d": rand_dt(start - timedelta(days=200), start),
        })
    conn.execute(text(
        "INSERT INTO products (product_id, name, category_id, price, cost, stock, created_at) "
        "VALUES (:i, :n, :c, :p, :co, :s, :d)"), products)
    price_of = {p["i"]: p["p"] for p in products}

    # employees
    conn.execute(text(
        "INSERT INTO employees (employee_id, name, department, salary, hire_date) "
        "VALUES (:i, :n, :d, :s, :h)"),
        [{"i": i, "n": fake.name(), "d": random.choice(DEPARTMENTS),
          "s": round(random.uniform(25000, 120000), 2),
          "h": rand_dt(now - timedelta(days=2500), now - timedelta(days=100)).date()}
         for i in range(1, N_EMPLOYEES + 1)])

    # customers
    conn.execute(text(
        "INSERT INTO customers (customer_id, name, email, city, state, created_at) "
        "VALUES (:i, :n, :e, :c, :s, :d)"),
        [{"i": i, "n": (nm := fake.name()),
          "e": f"{nm.lower().replace(' ', '.')}{i}@example.com",
          "c": fake.city(), "s": fake.state(),
          "d": rand_dt(start - timedelta(days=365), now)}
         for i in range(1, N_CUSTOMERS + 1)])

    # orders, items, payments
    orders, items, payments = [], [], []
    item_id, pay_id = 1, 1
    for oid in range(1, N_ORDERS + 1):
        order_date = rand_dt(start, now)
        status = random.choices(*ORDER_STATUS)[0]
        total = 0.0
        for pid in random.sample(range(1, N_PRODUCTS + 1), random.randint(1, 4)):
            qty = random.randint(1, 5)
            total += qty * price_of[pid]
            items.append({"i": item_id, "o": oid, "p": pid, "q": qty, "u": price_of[pid]})
            item_id += 1
        orders.append({
            "i": oid, "c": random.randint(1, N_CUSTOMERS),
            "e": random.randint(1, N_EMPLOYEES), "od": order_date,
            "s": status, "t": round(total, 2),
            "cr": order_date + timedelta(minutes=random.randint(0, 30)),
        })
        if status == "cancelled" and random.random() < 0.6:
            continue
        pay_status = ("pending" if status == "pending"
                      else random.choices(["paid", "refunded", "failed"], [90, 5, 5])[0]
                      if status != "cancelled" else "refunded")
        payments.append({
            "i": pay_id, "o": oid, "a": round(total, 2),
            "m": random.choice(["UPI", "Credit Card", "Debit Card", "COD", "Net Banking"]),
            "s": pay_status, "d": order_date + timedelta(hours=random.randint(0, 48)),
        })
        pay_id += 1

    conn.execute(text(
        "INSERT INTO orders (order_id, customer_id, employee_id, order_date, status, "
        "total_amount, created_at) VALUES (:i, :c, :e, :od, :s, :t, :cr)"), orders)
    conn.execute(text(
        "INSERT INTO order_items (item_id, order_id, product_id, quantity, unit_price) "
        "VALUES (:i, :o, :p, :q, :u)"), items)
    conn.execute(text(
        "INSERT INTO payments (payment_id, order_id, amount, method, status, paid_at) "
        "VALUES (:i, :o, :a, :m, :s, :d)"), payments)

    # reviews
    conn.execute(text(
        "INSERT INTO reviews (review_id, product_id, customer_id, rating, comment, created_at) "
        "VALUES (:i, :p, :c, :r, :m, :d)"),
        [{"i": i, "p": random.randint(1, N_PRODUCTS), "c": random.randint(1, N_CUSTOMERS),
          "r": random.choices(*RATINGS)[0], "m": fake.sentence(nb_words=12),
          "d": rand_dt(start, now)} for i in range(1, N_REVIEWS + 1)])

    for t in ["customers", "products", "orders", "order_items", "payments", "reviews"]:
        n = conn.execute(text(f"SELECT COUNT(*) FROM {t}")).scalar()
        print(f"{t}: {n} rows")