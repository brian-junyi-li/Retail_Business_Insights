"""
ASCII / terminal visualizer — no external dependencies required.

Renders:
- Horizontal bar charts
- Sparkline trend lines
- Formatted tables
- Summary cards
"""

from __future__ import annotations

import math
from typing import Dict, List, Optional, Tuple


BAR_CHARS = "▏▎▍▌▋▊▉█"
SPARKLINE_CHARS = "▁▂▃▄▅▆▇█"


class AsciiVisualizer:
    WIDTH = 72  # total output width

    # ------------------------------------------------------------------
    # Sparkline
    # ------------------------------------------------------------------

    @staticmethod
    def sparkline(values: List[float], label: str = "") -> str:
        if not values:
            return ""
        mn, mx = min(values), max(values)
        span = mx - mn or 1
        chars = [
            SPARKLINE_CHARS[int((v - mn) / span * (len(SPARKLINE_CHARS) - 1))]
            for v in values
        ]
        line = "".join(chars)
        prefix = f"{label}: " if label else ""
        return f"{prefix}{line}"

    # ------------------------------------------------------------------
    # Bar chart
    # ------------------------------------------------------------------

    @classmethod
    def bar_chart(
        cls,
        data: Dict[str, float],
        title: str = "",
        unit: str = "",
        bar_width: int = 36,
        top_n: Optional[int] = None,
    ) -> str:
        items = sorted(data.items(), key=lambda x: -x[1])
        if top_n:
            items = items[:top_n]
        if not items:
            return ""

        max_val = items[0][1]
        max_label = max(len(k) for k, _ in items)

        lines = []
        if title:
            lines.append(cls._header(title))

        for label, value in items:
            filled = (value / max_val) * bar_width if max_val else 0
            full_blocks = int(filled)
            remainder = filled - full_blocks
            eighth = int(remainder * 8)
            bar = "█" * full_blocks
            if eighth > 0:
                bar += BAR_CHARS[eighth - 1]
            bar = bar.ljust(bar_width)

            val_str = f"{value:,.0f}{unit}" if unit else f"{value:,.1f}"
            lines.append(f"  {label:<{max_label}}  {bar}  {val_str}")

        return "\n".join(lines)

    # ------------------------------------------------------------------
    # Table
    # ------------------------------------------------------------------

    @classmethod
    def table(
        cls,
        headers: List[str],
        rows: List[List[str]],
        title: str = "",
        alignments: Optional[List[str]] = None,
    ) -> str:
        if not rows:
            return ""

        col_widths = [len(h) for h in headers]
        for row in rows:
            for i, cell in enumerate(row):
                if i < len(col_widths):
                    col_widths[i] = max(col_widths[i], len(str(cell)))

        alignments = alignments or ["<"] * len(headers)

        sep = "+" + "+".join("-" * (w + 2) for w in col_widths) + "+"
        header_row = "|" + "|".join(
            f" {h:{alignments[i]}{col_widths[i]}} " for i, h in enumerate(headers)
        ) + "|"

        lines = []
        if title:
            lines.append(cls._header(title))

        lines += [sep, header_row, sep.replace("-", "=")]
        for row in rows:
            cells = []
            for i, cell in enumerate(row):
                align = alignments[i] if i < len(alignments) else "<"
                w = col_widths[i] if i < len(col_widths) else 10
                cells.append(f" {str(cell):{align}{w}} ")
            lines.append("|" + "|".join(cells) + "|")
        lines.append(sep)
        return "\n".join(lines)

    # ------------------------------------------------------------------
    # Summary card
    # ------------------------------------------------------------------

    @classmethod
    def card(cls, title: str, metrics: Dict[str, str]) -> str:
        inner_width = cls.WIDTH - 4
        lines = [
            "┌" + "─" * (cls.WIDTH - 2) + "┐",
            "│ " + title.center(inner_width) + " │",
            "│" + "─" * (cls.WIDTH - 2) + "│",
        ]
        for k, v in metrics.items():
            entry = f"{k}: {v}"
            lines.append("│  " + entry.ljust(inner_width - 1) + "│")
        lines.append("└" + "─" * (cls.WIDTH - 2) + "┘")
        return "\n".join(lines)

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @classmethod
    def _header(cls, title: str) -> str:
        pad = max(0, cls.WIDTH - len(title) - 4)
        left = pad // 2
        right = pad - left
        return f"{'─' * left}  {title}  {'─' * right}"

    @classmethod
    def divider(cls, char: str = "─") -> str:
        return char * cls.WIDTH

    @classmethod
    def section(cls, title: str) -> str:
        return f"\n{'═' * cls.WIDTH}\n  {title}\n{'═' * cls.WIDTH}"
