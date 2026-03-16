"""
Retail Business Insights — analytics toolkit for retail sales data.
"""

from .analytics import RFMAnalyzer, SalesTrendAnalyzer, ProductAnalyzer
from .data_generator import RetailDataGenerator
from .visualizer import AsciiVisualizer

__all__ = [
    "RetailDataGenerator",
    "RFMAnalyzer",
    "SalesTrendAnalyzer",
    "ProductAnalyzer",
    "AsciiVisualizer",
]
