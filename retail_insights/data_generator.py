"""
Generates realistic synthetic retail transaction data.

Patterns baked in:
- Weekend sales spikes
- Seasonal trends (holiday surge in Nov/Dec)
- Product category affinity groups
- Loyal vs occasional vs one-time customers
"""

import random
import math
from datetime import date, timedelta
from dataclasses import dataclass, field
from typing import List


PRODUCTS = [
    # (name, category, base_price)
    ("Wireless Headphones",  "Electronics",  89.99),
    ("Smart Watch",          "Electronics", 199.99),
    ("USB-C Hub",            "Electronics",  34.99),
    ("Running Shoes",        "Apparel",       79.99),
    ("Yoga Mat",             "Fitness",       29.99),
    ("Protein Powder",       "Fitness",       49.99),
    ("Coffee Maker",         "Home",          59.99),
    ("Air Purifier",         "Home",         129.99),
    ("Novel — Bestseller",   "Books",         14.99),
    ("Cookbook",             "Books",         24.99),
    ("Backpack",             "Apparel",       54.99),
    ("Sunglasses",           "Apparel",       39.99),
]

CUSTOMER_SEGMENTS = {
    "champion":    {"count": 40,  "freq_range": (15, 40), "recency_range": (1,  30)},
    "loyal":       {"count": 80,  "freq_range": (8,  15), "recency_range": (1,  60)},
    "potential":   {"count": 120, "freq_range": (3,   8), "recency_range": (30, 90)},
    "at_risk":     {"count": 100, "freq_range": (2,   5), "recency_range": (90, 180)},
    "lost":        {"count": 60,  "freq_range": (1,   3), "recency_range": (180, 365)},
}


@dataclass
class Transaction:
    transaction_id: str
    customer_id: str
    product_name: str
    category: str
    quantity: int
    unit_price: float
    discount_pct: float
    transaction_date: date

    @property
    def revenue(self) -> float:
        return round(self.quantity * self.unit_price * (1 - self.discount_pct), 2)


@dataclass
class RetailDataGenerator:
    seed: int = 42
    days_history: int = 365

    _rng: random.Random = field(init=False, repr=False)

    def __post_init__(self):
        self._rng = random.Random(self.seed)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def generate(self) -> List[Transaction]:
        """Return a list of Transaction objects spanning `days_history` days."""
        end_date = date(2025, 12, 31)
        start_date = end_date - timedelta(days=self.days_history - 1)

        customers = self._build_customers()
        transactions: List[Transaction] = []
        tx_counter = 0

        for customer_id, segment, last_purchase_offset, frequency in customers:
            for _ in range(frequency):
                tx_counter += 1
                tx_date = self._pick_date(
                    start_date, end_date, last_purchase_offset, segment
                )
                product = self._pick_product(segment)
                qty = self._rng.choices([1, 2, 3, 4], weights=[60, 25, 10, 5])[0]
                discount = self._seasonal_discount(tx_date)

                transactions.append(
                    Transaction(
                        transaction_id=f"T{tx_counter:06d}",
                        customer_id=customer_id,
                        product_name=product[0],
                        category=product[1],
                        quantity=qty,
                        unit_price=product[2],
                        discount_pct=discount,
                        transaction_date=tx_date,
                    )
                )

        transactions.sort(key=lambda t: t.transaction_date)
        return transactions

    # ------------------------------------------------------------------
    # Internals
    # ------------------------------------------------------------------

    def _build_customers(self):
        """Yield (customer_id, segment_name, last_purchase_offset, frequency)."""
        customers = []
        cid = 1
        for seg_name, cfg in CUSTOMER_SEGMENTS.items():
            for _ in range(cfg["count"]):
                freq = self._rng.randint(*cfg["freq_range"])
                recency = self._rng.randint(*cfg["recency_range"])
                customers.append((f"C{cid:04d}", seg_name, recency, freq))
                cid += 1
        return customers

    def _pick_date(self, start: date, end: date, last_offset: int, segment: str) -> date:
        # Weight dates: weekends +40%, Nov/Dec +60%
        span = (end - start).days
        while True:
            offset = self._rng.randint(0, span)
            d = start + timedelta(days=offset)
            weight = 1.0
            if d.weekday() >= 5:
                weight *= 1.4
            if d.month in (11, 12):
                weight *= 1.6
            if self._rng.random() < weight / 2.5:
                return d

    def _pick_product(self, segment: str):
        if segment in ("champion", "loyal"):
            # Champions buy premium items more
            weights = [3, 4, 2, 2, 2, 2, 2, 3, 1, 1, 2, 2]
        else:
            weights = [2, 1, 3, 2, 3, 2, 3, 1, 3, 2, 2, 2]
        return self._rng.choices(PRODUCTS, weights=weights)[0]

    def _seasonal_discount(self, d: date) -> float:
        """Higher discounts in Nov/Dec (holiday sales) and end of quarters."""
        if d.month == 12 and d.day >= 20:
            return round(self._rng.uniform(0.15, 0.30), 2)
        if d.month == 11:
            return round(self._rng.uniform(0.10, 0.25), 2)
        if d.month in (3, 6, 9) and d.day >= 25:
            return round(self._rng.uniform(0.05, 0.15), 2)
        return round(self._rng.uniform(0.0, 0.08), 2)
