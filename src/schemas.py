from pydantic import BaseModel, Field


class ProductListing(BaseModel):
    title: str
    source: str
    price: float = Field(..., gt=0)
    raw_price: str
    rating: float | None = Field(default=None, ge=0, le=5)
    reviews: int = Field(default=0, ge=0)
    link: str = ""
    image_url: str = ""


class MarketStats(BaseModel):
    query: str
    total_listings: int
    min_price: float
    max_price: float
    avg_price: float
    median_price: float
    price_spread_pct: float
    total_reviews: int
    avg_rating: float | None
    opportunity_score: int = Field(..., ge=0, le=100)
    demand_level: str


class ReviewAnalysis(BaseModel):
    summary: str
    pros: list[str] = Field(..., min_length=2, max_length=5)
    cons: list[str] = Field(..., min_length=1, max_length=5)
    target_buyer: str
    verdict: str = Field(..., description="GO | CAUTION | SKIP")
    verdict_reason: str