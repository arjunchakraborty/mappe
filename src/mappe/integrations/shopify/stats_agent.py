from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Optional

import pandas as pd


@dataclass
class ShopifyStatsConfig:
    reports_dir: Path


class ShopifyStatsAgentMock:
    """Computes key Shopify merchant stats from local CSV reports.

    Expected files (optional, inferred if present):
      - orders.csv (columns: id, created_at, subtotal_price, total_price, financial_status, cancelled_at)
      - customers.csv (columns: id, created_at)
      - products.csv (columns: id, title, status)
    """

    def __init__(self, config: ShopifyStatsConfig) -> None:
        self.config = config

    def _read_csv(self, name: str) -> Optional[pd.DataFrame]:
        path = self.config.reports_dir / name
        if path.exists():
            try:
                return pd.read_csv(path)
            except Exception:
                return None
        return None

    def compute(self) -> Dict[str, float]:
        orders = self._read_csv("orders.csv")
        customers = self._read_csv("customers.csv")
        products = self._read_csv("products.csv")

        stats: Dict[str, float] = {}

        if orders is not None and not orders.empty:
            # Normalize column names
            cols = {c.lower(): c for c in orders.columns}
            total_price_col = cols.get("total_price") or cols.get("total") or list(orders.columns)[0]
            financial_col = cols.get("financial_status")
            cancelled_col = cols.get("cancelled_at")

            try:
                orders[total_price_col] = pd.to_numeric(orders[total_price_col], errors="coerce").fillna(0.0)
                total_revenue = float(orders[total_price_col].sum())
            except Exception:
                total_revenue = 0.0
            order_count = int(len(orders))

            paid_orders = orders
            if financial_col and financial_col in orders.columns:
                paid_orders = orders[orders[financial_col].str.lower().fillna("").isin(["paid", "partially_paid"]) | orders[financial_col].isna()]
            paid_count = int(len(paid_orders))

            cancelled_count = 0
            if cancelled_col and cancelled_col in orders.columns:
                cancelled_count = int(orders[cancelled_col].notna().sum())

            stats.update(
                {
                    "orders_total": float(order_count),
                    "orders_paid": float(paid_count),
                    "orders_cancelled": float(cancelled_count),
                    "revenue_total": float(total_revenue),
                    "avg_order_value": float(total_revenue / order_count) if order_count else 0.0,
                    "paid_rate": float(paid_count / order_count) if order_count else 0.0,
                    "cancel_rate": float(cancelled_count / order_count) if order_count else 0.0,
                }
            )

        if customers is not None and not customers.empty:
            stats["customers_total"] = float(len(customers))

        if products is not None and not products.empty:
            stats["products_total"] = float(len(products))

        return stats


