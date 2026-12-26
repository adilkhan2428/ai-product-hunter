import base64
import json
import os
from dotenv import load_dotenv
from openai import AsyncOpenAI

from src.decorators import measure_time, retry_async
from src.prompts import ANALYSIS_SYSTEM_PROMPT, VISION_SYSTEM_PROMPT, build_analysis_prompt
from src.schemas import MarketStats, ProductListing, ReviewAnalysis

load_dotenv()


def _create_client(api_key: str | None = None) -> AsyncOpenAI:
    key = api_key or os.getenv("GEMINI_API_KEY")
    if not key:
        raise ValueError("GEMINI_API_KEY is missing. Add it to .env or the sidebar.")
    return AsyncOpenAI(
        api_key=key,
        base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
    )


@measure_time
@retry_async(retries=3, delay=1.2)
async def identify_product_from_image(
    image_bytes: bytes,
    mime_type: str = "image/jpeg",
    api_key: str | None = None,
) -> str:
    client = _create_client(api_key)
    model_name = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
    b64_image = base64.b64encode(image_bytes).decode("utf-8")

    response = await client.chat.completions.create(
        model=model_name,
        messages=[
            {"role": "system", "content": VISION_SYSTEM_PROMPT},
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": "Identify this product for marketplace hunting."},
                    {"type": "image_url", "image_url": {"url": f"data:{mime_type};base64,{b64_image}"}},
                ],
            },
        ],
        temperature=0.2,
    )
    return (response.choices[0].message.content or "").strip()


@measure_time
@retry_async(retries=3, delay=1.2)
async def analyze_market_reviews(
    stats: MarketStats,
    listings: list[ProductListing],
    snippets: list[str],
    api_key: str | None = None,
) -> ReviewAnalysis:
    client = _create_client(api_key)
    model_name = os.getenv("GEMINI_MODEL", "gemini-2.5-flash-lite")

    response = await client.chat.completions.create(
        model=model_name,
        messages=[
            {"role": "system", "content": ANALYSIS_SYSTEM_PROMPT},
            {"role": "user", "content": build_analysis_prompt(stats, listings, snippets)},
        ],
        response_format={"type": "json_object"},
        temperature=0.3,
    )
    raw = response.choices[0].message.content or "{}"
    return ReviewAnalysis.model_validate(json.loads(raw))