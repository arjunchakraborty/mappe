from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Generator, Iterable, List, Optional, Tuple

import httpx


API_VERSION = "2024-07"


@dataclass
class ShopifyConfig:
    store: str
    access_token: str


class ShopifyClient:
    def __init__(self, config: ShopifyConfig) -> None:
        self.config = config
        base_url = f"https://{config.store}.myshopify.com/admin/api/{API_VERSION}"
        headers = {
            "X-Shopify-Access-Token": config.access_token,
            "Accept": "application/json",
        }
        self.client = httpx.Client(base_url=base_url, headers=headers, timeout=httpx.Timeout(30.0))

    def _parse_link_header(self, link_header: Optional[str]) -> Dict[str, str]:
        links: Dict[str, str] = {}
        if not link_header:
            return links
        parts = [p.strip() for p in link_header.split(",")]
        for part in parts:
            if ";" not in part:
                continue
            url_part, rel_part = part.split(";", 1)
            url = url_part.strip().lstrip("<").rstrip(">")
            rel = rel_part.strip().split("=")[-1].strip('"')
            links[rel] = url
        return links

    def get_paginated(self, path: str, params: Optional[Dict[str, str]] = None, page_limit: Optional[int] = None) -> Generator[Dict, None, None]:
        """Yield items across paginated Shopify endpoints using Link headers.

        Args:
            path: API path like "/orders.json".
            params: Query params including filters and limit (Shopify typical limit is up to 250).
            page_limit: Optional number of pages to limit for safety.
        """
        next_url: Optional[str] = None
        pages_seen = 0
        while True:
            if next_url:
                response = self.client.get(next_url)
            else:
                response = self.client.get(path, params=params)
            response.raise_for_status()
            data = response.json()
            # Infer top-level key
            if "orders" in data:
                items = data["orders"]
            elif "products" in data:
                items = data["products"]
            elif "customers" in data:
                items = data["customers"]
            else:
                # Fallback for other endpoints
                # return the first list-like value
                items = next((v for v in data.values() if isinstance(v, list)), [])
            for item in items:
                yield item

            links = self._parse_link_header(response.headers.get("Link"))
            next_url = links.get("next")
            pages_seen += 1
            if not next_url or (page_limit is not None and pages_seen >= page_limit):
                break


