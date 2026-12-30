import asyncio
import inspect
from datetime import datetime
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

st.set_page_config(
    page_title="AI Product Hunter",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
        /* Deep navy-teal to sea-teal gradient backdrop */
        .stApp {
            background:
                radial-gradient(ellipse 80% 45% at 50% 28%, rgba(45, 212, 191, 0.22), transparent 65%),
                linear-gradient(180deg, #0b1922 0%, #102a31 32%, #1d5556 72%, #205c5c 100%);
            color: #f4fbfb;
        }

        [data-testid="stSidebar"] {
            background: linear-gradient(180deg, #09151d 0%, #112d33 100%);
            border-right: 1px solid rgba(255, 255, 255, 0.12);
        }

        /* Centered Hero Section with glowing wave feel */
        .hero-card {
            position: relative;
            text-align: center;
            background: linear-gradient(
                180deg,
                rgba(11, 25, 34, 0.35) 0%,
                rgba(29, 85, 86, 0.18) 100%
            );
            border: 1px solid rgba(255, 255, 255, 0.14);
            border-radius: 22px;
            padding: 36px 28px 32px 28px;
            margin-bottom: 24px;
            overflow: hidden;
            box-shadow: 0 20px 50px rgba(0, 0, 0, 0.25);
        }
        .hero-card::after {
            content: "";
            position: absolute;
            left: -10%;
            right: -10%;
            bottom: -18px;
            height: 70px;
            background: radial-gradient(
                ellipse 65% 100% at 50% 100%,
                rgba(45, 212, 191, 0.45) 0%,
                rgba(34, 211, 238, 0.18) 45%,
                transparent 75%
            );
            filter: blur(8px);
            pointer-events: none;
        }
        .hero-title {
            font-size: 2.3rem;
            font-weight: 800;
            letter-spacing: -0.025em;
            color: #ffffff;
            margin: 0 0 10px 0;
        }
        .hero-sub {
            color: #cce3e3;
            font-size: 1.02rem;
            max-width: 680px;
            margin: 0 auto;
        }

        /* Primary pill buttons */
        div.stButton > button[kind="primary"] {
            background: linear-gradient(90deg, #4fd1c5 0%, #38b2ac 100%) !important;
            color: #062124 !important;
            border: none !important;
            border-radius: 999px !important;
            font-weight: 700 !important;
            padding: 0.55rem 1.4rem !important;
            box-shadow: 0 8px 22px rgba(79, 209, 197, 0.28) !important;
            transition: transform 0.16s ease, box-shadow 0.16s ease !important;
        }
        div.stButton > button[kind="primary"]:hover {
            transform: translateY(-1px) !important;
            box-shadow: 0 12px 28px rgba(79, 209, 197, 0.42) !important;
        }

        /* Secondary outline pill buttons (e.g. sidebar history) */
        div.stButton > button[kind="secondary"] {
            background: rgba(255, 255, 255, 0.05) !important;
            color: #e6f7f7 !important;
            border: 1px solid rgba(255, 255, 255, 0.26) !important;
            border-radius: 999px !important;
            font-weight: 500 !important;
        }
        div.stButton > button[kind="secondary"]:hover {
            border-color: #4fd1c5 !important;
            color: #ffffff !important;
        }

        /* Frosted teal KPI & Feature cards */
        .kpi-card {
            background: rgba(255, 255, 255, 0.065);
            backdrop-filter: blur(12px);
            -webkit-backdrop-filter: blur(12px);
            border: 1px solid rgba(255, 255, 255, 0.16);
            border-radius: 18px;
            padding: 18px 20px;
            min-height: 118px;
            transition: transform 0.18s ease, border-color 0.18s ease, background 0.18s ease;
        }
        .kpi-card:hover {
            transform: translateY(-2px);
            background: rgba(255, 255, 255, 0.1);
            border-color: rgba(79, 209, 197, 0.6);
        }
        .kpi-label {
            font-size: 0.76rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.07em;
            color: #a7d1d1;
            margin-bottom: 8px;
        }
        .kpi-value {
            font-size: 1.5rem;
            font-weight: 800;
            color: #ffffff;
            line-height: 1.2;
        }
        .kpi-sub {
            font-size: 0.84rem;
            color: #7ee8e0;
            margin-top: 8px;
        }

        /* Verdict pills */
        .pill {
            display: inline-block;
            padding: 6px 14px;
            border-radius: 999px;
            font-weight: 700;
            font-size: 0.92rem;
            letter-spacing: 0.04em;
        }
        .pill-go {
            background: rgba(79, 209, 197, 0.22);
            color: #9bf6ee;
            border: 1px solid #4fd1c5;
        }
        .pill-caution {
            background: rgba(246, 173, 85, 0.22);
            color: #fbd38d;
            border: 1px solid #f6ad55;
        }
        .pill-skip {
            background: rgba(252, 129, 129, 0.22);
            color: #feb2b2;
            border: 1px solid #fc8181;
        }

        /* Content panels */
        .glass-panel {
            background: rgba(255, 255, 255, 0.06);
            backdrop-filter: blur(12px);
            -webkit-backdrop-filter: blur(12px);
            border: 1px solid rgba(255, 255, 255, 0.16);
            border-radius: 18px;
            padding: 22px 24px;
            margin-bottom: 16px;
            color: #e6f5f5;
        }
        .glass-panel h4 {
            color: #ffffff;
            margin-top: 0;
            font-weight: 700;
        }

        /* Inputs & Tabs */
        div[data-baseweb="input"] > div,
        div[data-baseweb="select"] > div {
            background-color: rgba(11, 25, 34, 0.55) !important;
            border-color: rgba(255, 255, 255, 0.2) !important;
            border-radius: 12px !important;
        }
        button[data-baseweb="tab"] {
            color: #b7dbdb !important;
            font-weight: 600 !important;
        }
        button[data-baseweb="tab"][aria-selected="true"] {
            color: #4fd1c5 !important;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

# Initialize session state
st.session_state.setdefault("history", [])
st.session_state.setdefault("active_hunt", None)

st.markdown(
    """
    <div class="hero-card">
        <p class="hero-title">🔍 AI Product Hunter &amp; Market Analyzer</p>
        <p class="hero-sub">Live marketplace intelligence, deterministic opportunity scoring, review sentiment &amp; Go/No-Go verdicts.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

with st.sidebar:
    st.header("Market Settings")
    country = st.selectbox("Target Market", ["us", "gb", "pk", "ae", "ca"], index=0)
    curr_sym, curr_code = CURRENCY_MAP.get(country, ("$", "USD"))
    st.caption(f"Active currency: **{curr_code}**")

    if st.session_state.history:
        st.divider()
        st.subheader("Recent Hunts")
        for idx, item in enumerate(reversed(st.session_state.history[-6:])):
            label = f"{item['query']} ({item['country'].upper()}) • {item['score']}/100"
            if st.button(label, key=f"hist_{idx}_{item['timestamp']}", use_container_width=True):
                st.session_state.active_hunt = item

# Search bar
col_text, col_img = st.columns([3, 2])
with col_text:
    product_query = st.text_input(
        "Product Name / Keyword",
        placeholder="e.g., wireless mini thermal printer, ergonomic office chair",
    )
with col_img:
    uploaded_image = st.file_uploader(
        "Or Upload a Product Image",
        type=["jpg", "jpeg", "png", "webp"],
    )

if uploaded_image:
    st.image(uploaded_image, width=180, caption="Uploaded Product")

run_hunt = st.button("🚀 Hunt & Analyze Product", type="primary", use_container_width=True)

if run_hunt:
    try:
        with st.status("Running AI Product Hunting Pipeline...", expanded=True) as status:
            query_to_search = product_query.strip()

            if not query_to_search and uploaded_image:
                st.write("Identifying product from image with Gemini Vision...")
                query_to_search = asyncio.run(
                    identify_product_from_image(
                        image_bytes=uploaded_image.getvalue(),
                        mime_type=uploaded_image.type or "image/jpeg",
                    )
                )
                st.write(f"Detected: **{query_to_search}**")

            if not query_to_search:
                status.update(label="Missing input", state="error")
                st.warning("Please enter a product name or upload a product image.")
                st.stop()

            st.write(f"Fetching live listings for **{query_to_search}** (`{country.upper()}`)...")
            listings, snippets = asyncio.run(
                fetch_market_data(query_to_search, country=country)
            )

            st.write("Calculating deterministic opportunity score...")
            scorer = ProductHuntingScorer()
            stats = scorer.evaluate(query_to_search, listings)

            st.write("Synthesizing reviews, verdict & target buyer...")
            sig = inspect.signature(analyze_market_reviews)
            if "currency" in sig.parameters:
                analysis = asyncio.run(
                    analyze_market_reviews(stats, listings, snippets, currency=curr_code)
                )
            else:
                analysis = asyncio.run(
                    analyze_market_reviews(stats, listings, snippets)
                )

            status.update(label="Analysis complete", state="complete", expanded=False)

        record = {
            "timestamp": datetime.now().strftime("%H:%M:%S"),
            "query": query_to_search,
            "country": country,
            "curr_sym": curr_sym,
            "curr_code": curr_code,
            "score": stats.opportunity_score,
            "stats": stats,
            "analysis": analysis,
            "listings": listings,
        }
        st.session_state.active_hunt = record
        st.session_state.history.append(record)

    except Exception as exc:
        st.error(f"Error: {exc}")

hunt = st.session_state.active_hunt
if hunt:
    stats = hunt["stats"]
    analysis = hunt["analysis"]
    listings = hunt["listings"]
    h_sym = hunt["curr_sym"]
    h_code = hunt["curr_code"]
    h_country = hunt["country"]

    verdict_upper = analysis.verdict.upper()
    pill_class = {
        "GO": "pill-go",
        "CAUTION": "pill-caution",
        "SKIP": "pill-skip",
    }.get(verdict_upper, "pill-caution")

    # KPI Row
    k1, k2, k3, k4, k5 = st.columns(5)
    with k1:
        st.markdown(
            f"""
            <div class="kpi-card">
                <div class="kpi-label">Verdict</div>
                <span class="pill {pill_class}">{verdict_upper}</span>
                <div class="kpi-sub">Market: {h_country.upper()}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with k2:
        st.markdown(
            f"""
            <div class="kpi-card">
                <div class="kpi-label">Opportunity Score</div>
                <div class="kpi-value">{stats.opportunity_score}/100</div>
                <div class="kpi-sub">Spread: {stats.price_spread_pct:.1f}%</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with k3:
        st.markdown(
            f"""
            <div class="kpi-card">
                <div class="kpi-label">Median Price</div>
                <div class="kpi-value">{h_sym}{stats.median_price:,.2f}</div>
                <div class="kpi-sub">Avg: {h_sym}{stats.avg_price:,.2f}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with k4:
        st.markdown(
            f"""
            <div class="kpi-card">
                <div class="kpi-label">Price Range</div>
                <div class="kpi-value">{h_sym}{stats.min_price:,.0f}–{h_sym}{stats.max_price:,.0f}</div>
                <div class="kpi-sub">{stats.total_listings} listings</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with k5:
        st.markdown(
            f"""
            <div class="kpi-card">
                <div class="kpi-label">Demand Signal</div>
                <div class="kpi-value">{stats.demand_level}</div>
                <div class="kpi-sub">{stats.total_reviews:,} reviews</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.progress(max(0, min(100, stats.opportunity_score)) / 100.0, text="Opportunity Index")

    tab_overview, tab_stores, tab_sentiment, tab_export = st.tabs(
        ["📊 Overview", "🏪 Store Matrix", "✅ Pros & Cons", "⬇️ Export"]
    )

    with tab_overview:
        st.markdown(
            f"""
            <div class="glass-panel">
                <h4>Executive Summary — {hunt['query']}</h4>
                <p>{analysis.summary}</p>
                <p><strong>Verdict Reason:</strong> {analysis.verdict_reason}</p>
                <p><strong>Target Buyer:</strong> {analysis.target_buyer}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        df_all = pd.DataFrame([item.model_dump() for item in listings])
        store_avg = df_all.groupby("source")["price"].mean().sort_values(ascending=True)
        st.subheader(f"Price Comparison Across Stores (Avg {h_code})")
        st.bar_chart(store_avg, horizontal=True, height=max(320, len(store_avg) * 28))

    with tab_stores:
        df = pd.DataFrame([item.model_dump() for item in listings])
        f1, f2, f3 = st.columns(3)
        max_p = float(df["price"].max()) if not df.empty else 100.0
        min_p = float(df["price"].min()) if not df.empty else 0.0

        with f1:
            price_cap = st.slider(
                f"Max Price ({h_code})",
                min_value=min_p,
                max_value=max(max_p, min_p + 1.0),
                value=max_p,
            )
        with f2:
            min_rating = st.slider("Minimum Rating", 0.0, 5.0, 0.0, 0.5)
        with f3:
            stores = sorted(df["source"].dropna().unique().tolist())
            selected_stores = st.multiselect("Filter Stores", stores, default=stores)

        filtered_df = df[
            (df["price"] <= price_cap)
            & (df["rating"].fillna(0) >= min_rating)
            & (df["source"].isin(selected_stores))
        ]

        st.dataframe(
            filtered_df[["source", "title", "raw_price", "rating", "reviews", "link"]],
            use_container_width=True,
            column_config={"link": st.column_config.LinkColumn("Store Link")},
        )

    with tab_sentiment:
        c_pros, c_cons = st.columns(2)
        with c_pros:
            st.markdown('<div class="glass-panel"><h4>✅ Pros</h4>', unsafe_allow_html=True)
            for p in analysis.pros:
                st.markdown(f"- {p}")
            st.markdown("</div>", unsafe_allow_html=True)
        with c_cons:
            st.markdown('<div class="glass-panel"><h4>⚠️ Cons &amp; Gaps</h4>', unsafe_allow_html=True)
            for c in analysis.cons:
                st.markdown(f"- {c}")
            st.markdown("</div>", unsafe_allow_html=True)

    with tab_export:
        df_export = pd.DataFrame([item.model_dump() for item in listings])
        st.download_button(
            "⬇️ Download Listings CSV",
            data=df_export.to_csv(index=False),
            file_name=f"{hunt['query'].replace(' ', '_')}_{h_country}_market.csv",
            mime="text/csv",
            use_container_width=True,
        )
        brief_md = (
            f"# {hunt['query']} ({h_country.upper()}) — {verdict_upper} ({stats.opportunity_score}/100)\n\n"
            f"- Median Price: {h_sym}{stats.median_price:,.2f} (Avg: {h_sym}{stats.avg_price:,.2f})\n"
            f"- Price Range: {h_sym}{stats.min_price:,.0f} – {h_sym}{stats.max_price:,.0f}\n"
            f"- Demand: {stats.demand_level} ({stats.total_reviews:,} reviews)\n\n"
            f"## Summary\n{analysis.summary}\n\n"
            f"## Verdict Reason\n{analysis.verdict_reason}\n\n"
            f"## Target Buyer\n{analysis.target_buyer}\n"
        )
        st.download_button(
            "📄 Download Executive Brief (.md)",
            data=brief_md,
            file_name=f"{hunt['query'].replace(' ', '_')}_{h_country}_brief.md",
            mime="text/markdown",
            use_container_width=True,
        )