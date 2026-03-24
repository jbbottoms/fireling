"""
Fireling fetch module — unified wrapper around Scrapling's fetchers.

Modes:
    fast    — HTTP requests with TLS fingerprint impersonation (fastest)
    stealth — Headless browser with anti-bot bypass (Cloudflare, etc.)
    dynamic — Full browser automation with DOM rendering
"""

from __future__ import annotations
from typing import Optional, Dict, Any
from contextlib import contextmanager

from scrapling.fetchers import (
    Fetcher, 
    StealthyFetcher, 
    DynamicFetcher,
    FetcherSession,
    StealthySession,
    DynamicSession,
)

from fireling.config import get_config


def fetch(
    url: str,
    mode: Optional[str] = None,
    *,
    headless: bool = True,
    timeout: int = 30,
    solve_cloudflare: bool = True,
    impersonate: str = "chrome",
    stealthy_headers: bool = True,
    network_idle: bool = True,
    **kwargs
) -> Any:
    """
    Fetch a URL using the appropriate scraping mode.
    
    Args:
        url: URL to fetch
        mode: Fetch mode — "fast", "stealth", or "dynamic". Auto-selects if None.
        headless: Run browser modes headlessly
        timeout: Request timeout in seconds
        solve_cloudflare: Attempt Cloudflare bypass in stealth mode
        impersonate: Browser to impersonate TLS fingerprint of
        stealthy_headers: Use browser-like headers in fast mode
        network_idle: Wait for network idle in dynamic mode
    
    Returns:
        Scrapling response object with CSS/XPath selectors, text extraction, etc.
    """
    config = get_config()
    mode = mode or config.default_mode
    
    if mode == "fast":
        return Fetcher.get(
            url,
            stealthy_headers=stealthy_headers,
            timeout=timeout,
            follow_redirects=True,
            **kwargs
        )
    elif mode == "stealth":
        return StealthyFetcher.fetch(
            url,
            headless=headless,
            solve_cloudflare=solve_cloudflare,
            **kwargs
        )
    elif mode == "dynamic":
        return DynamicFetcher.fetch(
            url,
            headless=headless,
            network_idle=network_idle,
            **kwargs
        )
    else:
        raise ValueError(f"Unknown fetch mode: {mode}. Use 'fast', 'stealth', or 'dynamic'.")


def fetch_markdown(url: str, mode: Optional[str] = None, **kwargs) -> str:
    """Fetch a URL and return its content as markdown text."""
    from markdownify import markdownify
    page = fetch(url, mode=mode, **kwargs)
    html = page.html_content if hasattr(page, 'html_content') else str(page)
    return markdownify(html, heading_style="ATX", strip=["script", "style", "nav"])


@contextmanager
def fetch_session(mode: str = "fast", **kwargs):
    """
    Create a persistent fetch session with cookie/state management.
    
    Usage:
        with fetch_session("stealth") as session:
            page1 = session.fetch("https://example.com/login")
            page2 = session.fetch("https://example.com/dashboard")
    """
    if mode == "fast":
        session_cls = FetcherSession
        with session_cls(impersonate=kwargs.get("impersonate", "chrome")) as session:
            yield session
    elif mode == "stealth":
        with StealthySession(
            headless=kwargs.get("headless", True),
            solve_cloudflare=kwargs.get("solve_cloudflare", True)
        ) as session:
            yield session
    elif mode == "dynamic":
        with DynamicSession(
            headless=kwargs.get("headless", True),
            network_idle=kwargs.get("network_idle", True)
        ) as session:
            yield session
    else:
        raise ValueError(f"Unknown session mode: {mode}")
