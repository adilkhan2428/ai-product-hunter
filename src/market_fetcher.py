import os
import re
import asyncio
import httpx
from dotenv import load_dotenv

from src.decorators import measure_time, retry_async
from src.schemas import ProductListing

load_dotenv()

SERPER_SHOPPING_URL = "https://google.serper.dev/shopping"
SERPER_SEARCH_URL = "https://google.serper.dev/search"


def _parse_price(raw_price: str) -> float | None:
    if not raw_price:
        return None
    cleaned = re.sub(r"[^\d.]", "", raw_price.replace(",", ""))
    if not cleaned:
        return None
    try:
        value = float(cleaned)
        return value if value > 0 else None
    except ValueError:
        return None
def _normalize_store(source: str) -> str:
    name = (source or "Unknown Store").strip()
    # Collapse marketplace seller suffixes like "Walmart - Rubobell" or "eBay - lree57"
    for prefix in ("Walmart - ", "eBay - ", "Amazon - "):
        if name.startswith(prefix):
            return prefix.rstrip(" -")
    # Normalize bare domains like "crateandbarrel.com" -> "Crateandbarrel"
    domain_map = {
        "crateandbarrel.com": "Crate & Barrel",
        "walmart.com": "Walmart",
        "target.com": "Target",
        "amazon.com": "Amazon",
    }
    lower = name.lower()
    if lower in domain_map:
        return domain_map[lower]
    return name

@retry_async(retries=3, delay=1.0)
async def fetch_shopping_listings(
    client: httpx.AsyncClient,
    query: str,
    api_key: str,
    country: str = "us",
    num_results: int = 20,
) -> list[ProductListing]:
    headers = {"X-API-KEY": api_key, "Content-Type": "application/json"}
    payload = {"q": query, "gl": country, "num": num_results}

    resp = await client.post(SERPER_SHOPPING_URL, headers=headers, json=payload, timeout=20.0)
    resp.raise_for_status()
    data = resp.json()

    listings: list[ProductListing] = []
    for item in data.get("shopping", []):
        raw_price = str(item.get("price", ""))
        price_val = _parse_price(raw_price)
        if price_val is None:
            continue

        rating_raw = item.get("rating")
        rating_val = float(rating_raw) if rating_raw is not None else None
        reviews_raw = item.get("ratingCount", 0)
        try:
            reviews_val = int(str(reviews_raw).replace(",", ""))
        except ValueError:
            reviews_val = 0

        listings.append(
            ProductListing(
                title=item.get("title", "Unknown Product"),
                source=_normalize_store(item.get("source", "Unknown Store")),
                price=price_val,
                raw_price=raw_price,
                rating=rating_val,
                reviews=reviews_val,
                link=item.get("link", ""),
                image_url=item.get("imageUrl", ""),
            )
        )
    return listings


@retry_async(retries=3, delay=1.0)
async def fetch_review_snippets(
    client: httpx.AsyncClient,
    query: str,
    api_key: str,
    country: str = "us",
) -> list[str]:
    headers = {"X-API-KEY": api_key, "Content-Type": "application/json"}
    payload = {"q": f"{query} reviews pros cons", "gl": country, "num": 10}

    resp = await client.post(SERPER_SEARCH_URL, headers=headers, json=payload, timeout=20.0)
    resp.raise_for_status()
    data = resp.json()

    snippets: list[str] = []
    for item in data.get("organic", []):
        snippet = item.get("snippet")
        if snippet:
            snippets.append(f"[{item.get('title', 'Web')}] {snippet}")
    return snippets


@measure_time
async def fetch_market_data(
    query: str,
    api_key: str | None = None,
    country: str = "us",
) -> tuple[list[ProductListing], list[str]]:
    key = api_key or os.getenv("SERPER_API_KEY")
    if not key:
        raise ValueError("SERPER_API_KEY is missing. Add it to .env or the sidebar.")

    async with httpx.AsyncClient() as client:
        listings, snippets = await asyncio.gather(
            fetch_shopping_listings(client, query, key, country=country),
            fetch_review_snippets(client, query, key, country=country),
        )
    return listings, snippets