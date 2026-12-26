import statistics
from src.schemas import MarketStats, ProductListing


class ProductHuntingScorer:
    """Calculates deterministic pricing, demand, and opportunity metrics."""

    def evaluate(self, query: str, listings: list[ProductListing]) -> MarketStats:
        if not listings:
            raise ValueError(f"No valid priced listings found for '{query}'.")

        prices = sorted(item.price for item in listings)
        min_price = prices[0]
        max_price = prices[-1]
        avg_price = sum(prices) / len(prices)
        median_price = statistics.median(prices)
        price_spread_pct = ((max_price - min_price) / median_price) * 100.0 if median_price else 0.0

        total_reviews = sum(item.reviews for item in listings)
        rated = [item.rating for item in listings if item.rating is not None]
        avg_rating = round(sum(rated) / len(rated), 2) if rated else None

        # Demand proxy based on review volume across top listings
        if total_reviews >= 5000:
            demand_level = "High"
            demand_pts = 40
        elif total_reviews >= 500:
            demand_level = "Medium"
            demand_pts = 28
        else:
            demand_level = "Low / Emerging"
            demand_pts = 15

        # Cap spread points reasonably so luxury outliers don't inflate the score
        spread_pts = min(int(min(price_spread_pct, 150) * 0.2), 25)

        if avg_rating is None:
            rating_pts = 15
        elif avg_rating >= 4.3:
            rating_pts = 25
        elif avg_rating >= 3.8:
            rating_pts = 20
        else:
            rating_pts = 12

        score = max(0, min(100, demand_pts + spread_pts + rating_pts))

        return MarketStats(
            query=query,
            total_listings=len(listings),
            min_price=round(min_price, 2),
            max_price=round(max_price, 2),
            avg_price=round(avg_price, 2),
            median_price=round(median_price, 2),
            price_spread_pct=round(price_spread_pct, 1),
            total_reviews=total_reviews,
            avg_rating=avg_rating,
            opportunity_score=score,
            demand_level=demand_level,
        )