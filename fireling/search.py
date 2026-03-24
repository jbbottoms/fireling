"""
Fireling search module — SearXNG integration for search → scrape pipelines.
"""

from __future__ import annotations
import json
from typing import Optional, List, Dict, Any
from urllib.parse import urlencode, quote_plus

from fireling.config import get_config
from fireling.fetch import fetch, fetch_markdown
from fireling.extract import extract


def search(
    query: str,
    *,
    num_results: int = 5,
    categories: str = "general",
    language: str = "en",
    fetch_content: bool = False,
    fetch_mode: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """
    Search via local SearXNG instance and optionally fetch page content.
    
    Args:
        query: Search query
        num_results: Maximum results to return
        categories: SearXNG categories (general, images, news, science, it, etc.)
        language: Search language
        fetch_content: If True, also fetch and include markdown content for each result
        fetch_mode: Fetch mode for content retrieval (fast/stealth/dynamic)
    
    Returns:
        List of search results with title, url, snippet, and optionally content
    """
    config = get_config()
    
    # Build SearXNG API URL
    params = {
        "q": query,
        "format": "json",
        "categories": categories,
        "language": language,
    }
    search_url = f"{config.searxng_url}/search?{urlencode(params)}"
    
    # Fetch search results
    try:
        import httpx
        response = httpx.get(search_url, timeout=15)
        data = response.json()
    except ImportError:
        # Fallback to urllib
        import urllib.request
        req = urllib.request.Request(search_url)
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode())
    
    results = []
    for item in data.get("results", [])[:num_results]:
        result = {
            "title": item.get("title", ""),
            "url": item.get("url", ""),
            "snippet": item.get("content", ""),
            "engine": item.get("engine", ""),
        }
        
        if fetch_content and result["url"]:
            try:
                result["content"] = fetch_markdown(result["url"], mode=fetch_mode)
            except Exception as e:
                result["content"] = f"[Error fetching: {e}]"
        
        results.append(result)
    
    return results


def search_and_extract(
    query: str,
    schema: Any,
    *,
    num_results: int = 3,
    fetch_mode: Optional[str] = None,
    deep: bool = False,
) -> List[Dict[str, Any]]:
    """
    Search for a query, fetch top results, and extract structured data from each.
    
    This is the power combo: SearXNG search → Scrapling fetch → Gemini extraction.
    Uses concurrent execution to stay within MCP timeout limits.
    
    Args:
        query: Search query
        schema: Extraction schema (string, list, or dict)
        num_results: Number of results to process
        fetch_mode: Fetch mode (fast/stealth/dynamic)
        deep: Use deep Gemini model for extraction
    
    Returns:
        List of extracted data with source URLs
    """
    from concurrent.futures import ThreadPoolExecutor, as_completed
    import sys

    results = search(query, num_results=num_results)
    
    def _extract_one(result: Dict[str, Any]) -> Dict[str, Any]:
        url = result.get("url", "")
        if not url:
            return {"_source_url": "", "error": "no url"}
        try:
            data = extract(url, schema, mode=fetch_mode, deep=deep)
            data["_source_url"] = url
            data["_source_title"] = result.get("title", "")
            return data
        except Exception as e:
            return {
                "_source_url": url,
                "_source_title": result.get("title", ""),
                "error": str(e)
            }

    # Run all extractions concurrently — I/O bound (network), not CPU bound
    extracted = []
    with ThreadPoolExecutor(max_workers=min(num_results, 4)) as pool:
        futures = {pool.submit(_extract_one, r): i for i, r in enumerate(results)}
        # Collect in original order
        ordered = [None] * len(results)
        for future in as_completed(futures):
            idx = futures[future]
            ordered[idx] = future.result()
        extracted = [r for r in ordered if r is not None]

    sys.stderr.write(f"🔥 search_and_extract: {len(extracted)} results extracted concurrently\n")
    sys.stderr.flush()
    
    return extracted
