"""
Fireling 🔥 — Unified Stealth Scraping + LLM Extraction
Combines Firecrawl's LLM-powered extraction with Scrapling's stealth/adaptive scraping.

Usage:
    from fireling import fetch, extract, search, crawl

    # Quick fetch
    page = fetch("https://example.com")

    # Stealth fetch (bypasses Cloudflare)
    page = fetch("https://protected-site.com", mode="stealth")

    # LLM extraction
    data = extract("https://shop.com/product", schema="product name, price, description")

    # Search + scrape
    results = search("Python web scraping libraries 2026")

    # Crawl
    items = crawl(["https://quotes.toscrape.com/"], parse_fn=my_parser)
"""

__version__ = "0.1.0"
__author__ = "Jaret Bottoms"

from fireling.fetch import fetch, fetch_session
from fireling.extract import extract
from fireling.search import search, search_and_extract
from fireling.config import Config
