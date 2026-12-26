import json
from src.schemas import MarketStats, ProductListing, ReviewAnalysis

VISION_SYSTEM_PROMPT = (
    "You are an e-commerce product researcher. "
    "Look at the product image and return ONLY a short, searchable product name (3 to 7 words) "
    "suitable for Google Shopping. No extra punctuation or explanation."
)

ANALYSIS_SYSTEM_PROMPT = """You are an experienced e-commerce product hunter.
Analyze the marketplace listings, pricing metrics, and review snippets.

GUARDRAILS:
1. Base pros, cons, and verdict strictly on the provided data—do not invent sales figures or fake specs.
2. Return ONLY valid JSON matching the requested schema. No markdown fences or extra text.
3. verdict must be exactly one of: "GO", "CAUTION", or "SKIP".
"""


def build_analysis_prompt(
    stats: MarketStats,
    listings: list[ProductListing],
    snippets: list[str],
) -> str:
    top_listings = [
        {
            "store": item.source,
            "title": item.title,
            "price": item.price,
            "rating": item.rating,
            "reviews": item.reviews,
        }
        for item in listings[:10]
    ]
    schema_str = json.dumps(ReviewAnalysis.model_json_schema(), indent=2)

    return f"""PRODUCT QUERY: {stats.query}

MARKET STATS:
{stats.model_dump_json(indent=2)}

TOP STORE LISTINGS:
{json.dumps(top_listings, indent=2)}

WEB REVIEW SNIPPETS:
{chr(10).join(snippets[:8]) if snippets else "No web review snippets available."}

REQUIRED JSON SCHEMA:
{schema_str}
"""