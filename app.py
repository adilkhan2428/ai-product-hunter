import asyncio
import inspect
import pandas as pd
import streamlit as st
from dotenv import load_dotenv

from src.ai_client import analyze_market_reviews, identify_product_from_image
from src.market_fetcher import fetch_market_data
from src.scorer import ProductHuntingScorer

load_dotenv()

CURRENCY_MAP = {
    "us": ("$", "USD"),
    "gb": ("£", "GBP"),
    "pk": ("PKR ", "PKR"),
    "ae": ("AED ", "AED"),
    "ca": ("CA$", "CAD"),
}

st.set_page_config(page_title="AI Product Hunter", page_icon="🔍", layout="wide")
st.title("🔍 AI Product Hunting & Market Analyzer")
st.caption("Search by product name or image → live store prices, demand signals, review sentiment & Go/No-Go verdict.")

with st.sidebar:
    st.header("Market Settings")
    country = st.selectbox("Target Market", ["us", "gb", "pk", "ae", "ca"], index=0)

curr_sym, curr_code = CURRENCY_MAP.get(country, ("$", "USD"))

col_text, col_img = st.columns(2)
with col_text:
    product_query = st.text_input("Product Name / Keyword", placeholder="e.g., wireless mini thermal printer")
with col_img:
    uploaded_image = st.file_uploader("Or Upload a Product Image", type=["jpg", "jpeg", "png", "webp"])

if uploaded_image:
    st.image(uploaded_image, width=180, caption="Uploaded Product")

if st.button("🚀 Hunt & Analyze Product", type="primary", use_container_width=True):
    try:
        query_to_search = product_query.strip()

        if not query_to_search and uploaded_image:
            with st.spinner("Identifying product from image with Gemini Vision..."):
                query_to_search = asyncio.run(
                    identify_product_from_image(
                        image_bytes=uploaded_image.getvalue(),
                        mime_type=uploaded_image.type or "image/jpeg",
                    )
                )
            st.info(f"Detected Product: **{query_to_search}**")

        if not query_to_search:
            st.warning("Please enter a product name or upload a product image.")
            st.stop()

        with st.spinner(f"Fetching live marketplace data for '{query_to_search}'..."):
            listings, snippets = asyncio.run(
                fetch_market_data(query_to_search, country=country)
            )

        scorer = ProductHuntingScorer()
        stats = scorer.evaluate(query_to_search, listings)

        with st.spinner("Analyzing demand, pricing & review sentiment..."):
            sig = inspect.signature(analyze_market_reviews)
            if "currency" in sig.parameters:
                analysis = asyncio.run(
                    analyze_market_reviews(stats, listings, snippets, currency=curr_code)
                )
            else:
                analysis = asyncio.run(
                    analyze_market_reviews(stats, listings, snippets)
                )

        st.divider()
        verdict_badge = {"GO": "🟢 GO", "CAUTION": "🟡 CAUTION", "SKIP": "🔴 SKIP"}.get(
            analysis.verdict.upper(), analysis.verdict
        )

        m1, m2, m3, m4, m5 = st.columns(5)
        m1.metric("Verdict", verdict_badge)
        m2.metric("Opportunity Score", f"{stats.opportunity_score}/100")
        m3.metric(
            "Median / Avg Price",
            f"{curr_sym}{stats.median_price:,.2f}",
            f"Avg: {curr_sym}{stats.avg_price:,.2f}",
            delta_color="off",
        )
        m4.metric("Price Range", f"{curr_sym}{stats.min_price:,.0f} – {curr_sym}{stats.max_price:,.0f}")
        m5.metric("Demand (Reviews)", f"{stats.demand_level} ({stats.total_reviews:,})")

        st.subheader("AI Product Hunting Summary")
        st.write(analysis.summary)
        st.markdown(f"**Verdict Reason:** {analysis.verdict_reason}")
        st.markdown(f"**Target Buyer:** {analysis.target_buyer}")

        c_pros, c_cons = st.columns(2)
        with c_pros:
            st.markdown("### ✅ Pros")
            for p in analysis.pros:
                st.markdown(f"- {p}")
        with c_cons:
            st.markdown("### ⚠️ Cons / Gaps")
            for c in analysis.cons:
                st.markdown(f"- {c}")

        st.subheader(f"Live Store Listings ({curr_code})")
        df = pd.DataFrame([item.model_dump() for item in listings])
        st.dataframe(
            df[["source", "title", "raw_price", "rating", "reviews", "link"]],
            use_container_width=True,
            column_config={"link": st.column_config.LinkColumn("Store Link")},
        )

        st.subheader(f"Price Comparison Across Stores (Avg {curr_code})")
        store_avg = df.groupby("source")["price"].mean().sort_values(ascending=True)
        st.bar_chart(store_avg, horizontal=True, height=max(320, len(store_avg) * 28))

        st.download_button(
            "⬇️ Export Listings CSV",
            data=df.to_csv(index=False),
            file_name=f"{query_to_search.replace(' ', '_')}_{country}_market.csv",
            mime="text/csv",
        )

    except Exception as exc:
        st.error(f"Error: {exc}")