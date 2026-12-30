"""Measure how well the ambiguity detector classifies questions.

Run from project root:  python -m tests.eval_ambiguity
Each case has an expected label:
  clear        -> ambiguous=False, answerable=True
  ambiguous    -> ambiguous=True,  answerable=True
  unanswerable -> answerable=False
"""
import time

from app.engine.ambiguity import detect_ambiguity
from groq import RateLimitError


def detect_with_retry(q, tries=4):
    for i in range(tries):
        try:
            return detect_ambiguity(q)
        except RateLimitError:
            time.sleep(5 * (i + 1))  # 5s, 10s, 15s...
    raise RuntimeError("rate limited after retries")
CASES = [
    # --- clear (should go straight to SQL) ---
    ("How many customers are there?", "clear"),
    ("Show the name and price of all products in the Books category", "clear"),
    ("List employees in the Sales department with salary above 50000", "clear"),
    ("Show all cancelled orders", "clear"),
    ("How many products have stock equal to 0?", "clear"),
    ("List the names of customers who live in Mumbai", "clear"),
    ("Show the five most expensive products by price", "clear"),
    ("How many reviews have a rating of 5?", "clear"),
    ("What is the average salary of employees in the Support department?", "clear"),
    ("List all category names", "clear"),
    # --- ambiguous (should ask the user) ---
    ("What is our revenue?", "ambiguous"),
    ("Show top customers", "ambiguous"),
    ("How many active customers do we have?", "ambiguous"),
    ("Which products are running low?", "ambiguous"),
    ("Show customers by region", "ambiguous"),
    ("List our repeat customers", "ambiguous"),
    ("Compare Mumbai with Delhi", "ambiguous"),
    ("What are our best selling products?", "ambiguous"),
    ("How much did we sell recently?", "ambiguous"),
    ("Who are our best employees?", "ambiguous"),
    # --- unanswerable (schema has no such data) ---
    ("How many orders were delayed?", "unanswerable"),
    ("What is the delivery address of order 10?", "unanswerable"),
    ("Which customers are subscribed to the newsletter?", "unanswerable"),
    ("What is the profit margin per warehouse?", "unanswerable"),
]


def label(result) -> str:
    if not result.answerable:
        return "unanswerable"
    return "ambiguous" if result.ambiguous else "clear"


def main():
    rows, stats = [], {}
    for q, expected in CASES:
        try:
            got = label(detect_with_retry(q))
        except Exception as e:  # model returned bad JSON, rate limit, etc.
            got = f"error: {type(e).__name__}"
        ok = got == expected
        rows.append((q, expected, got, ok))
        s = stats.setdefault(expected, [0, 0])
        s[1] += 1
        s[0] += ok
        print(f"[{'PASS' if ok else 'FAIL'}] expected={expected:<12} got={got:<12} | {q}")
        time.sleep(2)  # be gentle with rate limits

    total_ok = sum(r[3] for r in rows)
    print(f"\nOverall: {total_ok}/{len(rows)} = {100 * total_ok / len(rows):.0f}%")
    for k, (ok, n) in stats.items():
        print(f"  {k:<13} {ok}/{n}")


if __name__ == "__main__":
    main()