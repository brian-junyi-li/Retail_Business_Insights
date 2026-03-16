"""
Core analytics engines:

- RFMAnalyzer      — Recency / Frequency / Monetary customer segmentation
- SalesTrendAnalyzer — weekly revenue trends + month-over-month growth
- ProductAnalyzer  — top products, category breakdown, discount impact
"""

from __future__ import annotations

import math
from collections import defaultdict
from dataclasses import dataclass
from datetime import date
from typing import Dict, List, Tuple

from .data_generator import Transaction


# ---------------------------------------------------------------------------
# RFM Analysis
# ---------------------------------------------------------------------------

@dataclass
class RFMRecord:
    customer_id: str
    recency_days: int      # days since last purchase
    frequency: int         # number of transactions
    monetary: float        # total spend
    r_score: int           # 1-5 (5 = most recent)
    f_score: int           # 1-5
    m_score: int           # 1-5
    segment: str


class RFMAnalyzer:
    """Segment customers using RFM scoring."""

    SEGMENT_MAP = {
        (5, 5): "Champion",
        (5, 4): "Champion",
        (4, 5): "Champion",
        (4, 4): "Loyal",
        (3, 5): "Loyal",
        (5, 3): "Potential Loyalist",
        (4, 3): "Potential Loyalist",
        (3, 3): "Potential Loyalist",
        (5, 2): "Promising",
        (4, 2): "Promising",
        (3, 2): "At Risk",
        (2, 3): "At Risk",
        (2, 2): "At Risk",
        (1, 2): "Hibernating",
        (2, 1): "Hibernating",
        (1, 1): "Lost",
    }

    def __init__(self, transactions: List[Transaction], reference_date: date):
        self.transactions = transactions
        self.reference_date = reference_date

    def compute(self) -> List[RFMRecord]:
        agg: Dict[str, dict] = defaultdict(
            lambda: {"last_date": date.min, "count": 0, "spend": 0.0}
        )
        for tx in self.transactions:
            c = agg[tx.customer_id]
            if tx.transaction_date > c["last_date"]:
                c["last_date"] = tx.transaction_date
            c["count"] += 1
            c["spend"] += tx.revenue

        customers = list(agg.items())

        recencies  = [(self.reference_date - v["last_date"]).days for _, v in customers]
        frequencies = [v["count"] for _, v in customers]
        monetaries  = [v["spend"] for _, v in customers]

        r_scores = self._quintile_scores(recencies,  reverse=True)   # lower recency = better
        f_scores = self._quintile_scores(frequencies, reverse=False)
        m_scores = self._quintile_scores(monetaries,  reverse=False)

        records = []
        for i, (cid, v) in enumerate(customers):
            r, f, m = r_scores[i], f_scores[i], m_scores[i]
            segment = self.SEGMENT_MAP.get(
                (r, f),
                self.SEGMENT_MAP.get((r, min(f, 3)), "Occasional")
            )
            records.append(
                RFMRecord(
                    customer_id=cid,
                    recency_days=(self.reference_date - v["last_date"]).days,
                    frequency=v["count"],
                    monetary=round(v["spend"], 2),
                    r_score=r,
                    f_score=f,
                    m_score=m,
                    segment=segment,
                )
            )
        return records

    def segment_summary(self, records: List[RFMRecord]) -> Dict[str, dict]:
        summary: Dict[str, dict] = defaultdict(
            lambda: {"count": 0, "total_revenue": 0.0, "avg_frequency": 0.0}
        )
        for r in records:
            s = summary[r.segment]
            s["count"] += 1
            s["total_revenue"] += r.monetary
            s["avg_frequency"] += r.frequency

        for seg, s in summary.items():
            if s["count"]:
                s["avg_frequency"] = round(s["avg_frequency"] / s["count"], 1)
            s["total_revenue"] = round(s["total_revenue"], 2)

        return dict(summary)

    @staticmethod
    def _quintile_scores(values: List[float], reverse: bool) -> List[int]:
        """Assign scores 1-5 based on quintile rank."""
        indexed = sorted(enumerate(values), key=lambda x: x[1], reverse=reverse)
        n = len(indexed)
        scores = [0] * n
        for rank, (orig_idx, _) in enumerate(indexed):
            scores[orig_idx] = min(5, int(rank / n * 5) + 1)
        return scores


# ---------------------------------------------------------------------------
# Sales Trend Analysis
# ---------------------------------------------------------------------------

@dataclass
class WeeklyRevenue:
    week_start: date
    revenue: float
    transaction_count: int
    avg_order_value: float


class SalesTrendAnalyzer:
    def __init__(self, transactions: List[Transaction]):
        self.transactions = transactions

    def weekly_revenue(self) -> List[WeeklyRevenue]:
        buckets: Dict[date, dict] = defaultdict(lambda: {"rev": 0.0, "count": 0})
        for tx in self.transactions:
            # Align to Monday of the week
            monday = tx.transaction_date - __import__("datetime").timedelta(
                days=tx.transaction_date.weekday()
            )
            b = buckets[monday]
            b["rev"] += tx.revenue
            b["count"] += 1

        weeks = []
        for week_start in sorted(buckets):
            b = buckets[week_start]
            aov = b["rev"] / b["count"] if b["count"] else 0
            weeks.append(
                WeeklyRevenue(
                    week_start=week_start,
                    revenue=round(b["rev"], 2),
                    transaction_count=b["count"],
                    avg_order_value=round(aov, 2),
                )
            )
        return weeks

    def monthly_growth(self) -> List[Tuple[str, float, float]]:
        """Return list of (month_label, revenue, mom_growth_pct)."""
        monthly: Dict[str, float] = defaultdict(float)
        for tx in self.transactions:
            key = tx.transaction_date.strftime("%Y-%m")
            monthly[key] += tx.revenue

        months = sorted(monthly)
        result = []
        for i, m in enumerate(months):
            rev = round(monthly[m], 2)
            if i == 0:
                growth = 0.0
            else:
                prev = monthly[months[i - 1]]
                growth = round((rev - prev) / prev * 100, 1) if prev else 0.0
            result.append((m, rev, growth))
        return result

    def peak_hours_by_weekday(self) -> Dict[str, float]:
        """Average daily revenue by day-of-week."""
        day_rev: Dict[int, float] = defaultdict(float)
        day_count: Dict[int, int] = defaultdict(int)
        for tx in self.transactions:
            dow = tx.transaction_date.weekday()
            day_rev[dow] += tx.revenue
            day_count[dow] += 1

        names = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
        return {
            names[d]: round(day_rev[d] / max(day_count[d], 1), 2)
            for d in range(7)
        }


# ---------------------------------------------------------------------------
# Product Analysis
# ---------------------------------------------------------------------------

@dataclass
class ProductStat:
    name: str
    category: str
    units_sold: int
    gross_revenue: float
    net_revenue: float
    avg_discount_pct: float
    transaction_count: int


class ProductAnalyzer:
    def __init__(self, transactions: List[Transaction]):
        self.transactions = transactions

    def product_stats(self) -> List[ProductStat]:
        agg: Dict[str, dict] = defaultdict(
            lambda: {
                "category": "",
                "units": 0,
                "gross": 0.0,
                "net": 0.0,
                "discount_sum": 0.0,
                "tx_count": 0,
            }
        )
        for tx in self.transactions:
            a = agg[tx.product_name]
            a["category"] = tx.category
            a["units"] += tx.quantity
            a["gross"] += tx.quantity * tx.unit_price
            a["net"] += tx.revenue
            a["discount_sum"] += tx.discount_pct
            a["tx_count"] += 1

        stats = []
        for name, a in agg.items():
            avg_disc = a["discount_sum"] / a["tx_count"] if a["tx_count"] else 0
            stats.append(
                ProductStat(
                    name=name,
                    category=a["category"],
                    units_sold=a["units"],
                    gross_revenue=round(a["gross"], 2),
                    net_revenue=round(a["net"], 2),
                    avg_discount_pct=round(avg_disc * 100, 1),
                    transaction_count=a["tx_count"],
                )
            )
        stats.sort(key=lambda s: s.net_revenue, reverse=True)
        return stats

    def category_breakdown(self) -> Dict[str, float]:
        rev: Dict[str, float] = defaultdict(float)
        for tx in self.transactions:
            rev[tx.category] += tx.revenue
        return {k: round(v, 2) for k, v in sorted(rev.items(), key=lambda x: -x[1])}

    def discount_impact(self) -> dict:
        """Compare avg order value for discounted vs full-price transactions."""
        discounted = [tx for tx in self.transactions if tx.discount_pct > 0.05]
        full_price  = [tx for tx in self.transactions if tx.discount_pct <= 0.05]

        def aov(txs):
            return round(sum(t.revenue for t in txs) / len(txs), 2) if txs else 0

        return {
            "full_price_aov":   aov(full_price),
            "discounted_aov":   aov(discounted),
            "full_price_count": len(full_price),
            "discounted_count": len(discounted),
        }
