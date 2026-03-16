#!/usr/bin/env python3
"""
Retail Business Insights — main analytics runner.

Usage:
    python main.py

No external dependencies required (stdlib only).
"""

from datetime import date

from retail_insights import (
    RetailDataGenerator,
    RFMAnalyzer,
    SalesTrendAnalyzer,
    ProductAnalyzer,
    AsciiVisualizer,
)


def main():
    viz = AsciiVisualizer()

    print("\n" + "█" * 72)
    print("  RETAIL BUSINESS INSIGHTS  —  Analytics Report")
    print("█" * 72)

    # ── 1. Generate synthetic data ────────────────────────────────────────
    print("\nGenerating 1 year of synthetic transaction data…")
    gen = RetailDataGenerator(seed=42, days_history=365)
    transactions = gen.generate()
    reference_date = date(2026, 1, 1)

    total_revenue = sum(t.revenue for t in transactions)
    print(f"  Loaded {len(transactions):,} transactions "
          f"across {len({t.customer_id for t in transactions}):,} customers.")

    # ── 2. Executive summary ─────────────────────────────────────────────
    print(viz.section("EXECUTIVE SUMMARY"))

    categories = {}
    for tx in transactions:
        categories[tx.category] = categories.get(tx.category, 0) + tx.revenue

    print(viz.card("Full-Year KPIs", {
        "Total Revenue":        f"${total_revenue:,.2f}",
        "Total Transactions":   f"{len(transactions):,}",
        "Unique Customers":     f"{len({t.customer_id for t in transactions}):,}",
        "Unique Products":      f"{len({t.product_name for t in transactions}):,}",
        "Avg Order Value":      f"${total_revenue / len(transactions):,.2f}",
        "Top Category":         max(categories, key=categories.get),
    }))

    # ── 3. Monthly revenue trend ─────────────────────────────────────────
    print(viz.section("MONTHLY REVENUE TREND"))

    trend_analyzer = SalesTrendAnalyzer(transactions)
    monthly = trend_analyzer.monthly_growth()

    monthly_rev = {row[0][5:] + f" ({row[0][:4]})": row[1] for row in monthly}
    print(viz.bar_chart(monthly_rev, title="Monthly Revenue", unit="$", bar_width=32, top_n=12))

    print("\nMonth-over-Month Growth:")
    spark_vals = [row[1] for row in monthly]
    print("  " + viz.sparkline(spark_vals, "Revenue"))

    rows = []
    for label, rev, growth in monthly:
        arrow = "▲" if growth > 0 else ("▼" if growth < 0 else "—")
        rows.append([label, f"${rev:,.0f}", f"{arrow} {abs(growth):.1f}%"])
    print(viz.table(
        ["Month", "Revenue", "MoM Growth"],
        rows,
        alignments=["<", ">", ">"],
    ))

    # ── 4. Day-of-week revenue pattern ───────────────────────────────────
    print(viz.section("AVERAGE DAILY REVENUE BY DAY OF WEEK"))

    dow_rev = trend_analyzer.peak_hours_by_weekday()
    print(viz.bar_chart(dow_rev, title="Avg Daily Revenue (USD)", unit="$", bar_width=36))

    # ── 5. Product performance ────────────────────────────────────────────
    print(viz.section("PRODUCT PERFORMANCE"))

    prod_analyzer = ProductAnalyzer(transactions)
    stats = prod_analyzer.product_stats()

    print(viz.bar_chart(
        {s.name: s.net_revenue for s in stats},
        title="Net Revenue by Product",
        unit="$",
        bar_width=30,
    ))

    print("\n")
    rows = [
        [
            s.name,
            s.category,
            f"{s.units_sold:,}",
            f"${s.net_revenue:,.0f}",
            f"{s.avg_discount_pct:.1f}%",
        ]
        for s in stats
    ]
    print(viz.table(
        ["Product", "Category", "Units", "Net Rev", "Avg Disc"],
        rows,
        alignments=["<", "<", ">", ">", ">"],
        title="Product Leaderboard",
    ))

    # Category breakdown
    print("\n")
    cat_data = prod_analyzer.category_breakdown()
    print(viz.bar_chart(cat_data, title="Revenue by Category", unit="$", bar_width=36))

    # Discount impact
    disc = prod_analyzer.discount_impact()
    print("\n" + viz.card("Discount Impact Analysis", {
        "Full-price transactions":   f"{disc['full_price_count']:,}  |  AOV = ${disc['full_price_aov']:,.2f}",
        "Discounted transactions":   f"{disc['discounted_count']:,}  |  AOV = ${disc['discounted_aov']:,.2f}",
        "AOV lift from discounts":   f"${disc['discounted_aov'] - disc['full_price_aov']:+,.2f}",
    }))

    # ── 6. RFM Customer Segmentation ─────────────────────────────────────
    print(viz.section("RFM CUSTOMER SEGMENTATION"))

    rfm_analyzer = RFMAnalyzer(transactions, reference_date=reference_date)
    rfm_records = rfm_analyzer.compute()
    segment_summary = rfm_analyzer.segment_summary(rfm_records)

    seg_revenue = {seg: data["total_revenue"] for seg, data in segment_summary.items()}
    print(viz.bar_chart(seg_revenue, title="Revenue by Customer Segment", unit="$", bar_width=28))

    print("\n")
    rows = []
    for seg, data in sorted(segment_summary.items(), key=lambda x: -x[1]["total_revenue"]):
        pct = data["total_revenue"] / total_revenue * 100
        rows.append([
            seg,
            str(data["count"]),
            f"${data['total_revenue']:,.0f}",
            f"{pct:.1f}%",
            f"{data['avg_frequency']:.1f}",
        ])
    print(viz.table(
        ["Segment", "Customers", "Total Revenue", "Rev %", "Avg Freq"],
        rows,
        title="Customer Segment Summary",
        alignments=["<", ">", ">", ">", ">"],
    ))

    # Top 10 customers
    top10 = sorted(rfm_records, key=lambda r: r.monetary, reverse=True)[:10]
    print("\n")
    rows = [
        [r.customer_id, r.segment, str(r.frequency), f"${r.monetary:,.0f}",
         str(r.recency_days), f"{r.r_score}/{r.f_score}/{r.m_score}"]
        for r in top10
    ]
    print(viz.table(
        ["Customer", "Segment", "Freq", "Spend", "Recency(d)", "RFM"],
        rows,
        title="Top 10 Customers by Lifetime Value",
        alignments=["<", "<", ">", ">", ">", ">"],
    ))

    # ── 7. Weekly trend sparkline ─────────────────────────────────────────
    print(viz.section("52-WEEK REVENUE SPARKLINE"))

    weekly = trend_analyzer.weekly_revenue()
    weekly_vals = [w.revenue for w in weekly]
    print("  " + viz.sparkline(weekly_vals, "Weekly Revenue"))
    avg_week = sum(weekly_vals) / len(weekly_vals) if weekly_vals else 0
    peak = max(weekly, key=lambda w: w.revenue)
    print(f"\n  Average weekly revenue : ${avg_week:,.2f}")
    print(f"  Peak week              : {peak.week_start}  →  ${peak.revenue:,.2f}")

    print("\n" + "═" * 72)
    print("  End of Report")
    print("═" * 72 + "\n")


if __name__ == "__main__":
    main()
