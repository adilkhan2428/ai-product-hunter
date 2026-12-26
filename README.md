
# AI Product Hunter & Market Analyzer

Streamlit application for e-commerce product research using live shopping results, deterministic pricing/demand scoring, and Gemini-powered review synthesis.

## Features

- **Dual Input:** Search by product keyword or upload a product image (identified via Gemini Vision).
- **Multi-Market Currency Support:** Formats metrics, tables, and charts for `us` (USD), `gb` (GBP), `pk` (PKR), `ae` (AED), and `ca` (CAD).
- **Deterministic Scoring:** Computes median/average price, price spread, review volume, and a 0–100 opportunity score.
- **AI Verdict & Sentiment:** Generates a `GO` / `CAUTION` / `SKIP` verdict, target buyer, pros, cons, and CSV export.

## Setup

1. Install dependencies with `uv`:
   ```bash
   uv sync
   ```
