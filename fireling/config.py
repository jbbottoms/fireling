"""
Fireling configuration.
"""

import os
from dataclasses import dataclass, field


@dataclass
class Config:
    """Central configuration for Fireling."""
    
    # SearXNG
    searxng_url: str = field(
        default_factory=lambda: os.environ.get("FIRELING_SEARXNG_URL", "http://localhost:8888")
    )
    
    # Gemini extraction
    gemini_model: str = field(
        default_factory=lambda: os.environ.get("FIRELING_GEMINI_MODEL", "gemini-3.1-flash-lite-preview")
    )
    gemini_deep_model: str = field(
        default_factory=lambda: os.environ.get("FIRELING_GEMINI_DEEP_MODEL", "gemini-3.1-pro-preview")
    )
    google_api_key: str = field(
        default_factory=lambda: os.environ.get(
            "FIRELING_GOOGLE_API_KEY",
            os.environ.get("GOOGLE_API_KEY", "")
        )
    )
    
    # API server
    api_host: str = field(
        default_factory=lambda: os.environ.get("FIRELING_HOST", "0.0.0.0")
    )
    api_port: int = field(
        default_factory=lambda: int(os.environ.get("FIRELING_PORT", "3002"))
    )
    api_key: str = field(
        default_factory=lambda: os.environ.get("FIRELING_API_KEY", "")
    )
    
    # Fetch defaults
    default_mode: str = "fast"  # fast, stealth, dynamic
    headless: bool = True
    timeout: int = 30
    
    # Crawl defaults
    concurrent_requests: int = 5
    download_delay: float = 0.5


# Singleton config
_config = None

def get_config() -> Config:
    global _config
    if _config is None:
        _config = Config()
    return _config
