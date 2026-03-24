"""
Fireling crawl module — spider/crawl wrapper around Scrapling's spider framework.
"""

from __future__ import annotations
from typing import Optional, List, Dict, Any, Callable, Awaitable
import json
import os

from scrapling.spiders import Spider, Request, Response

from fireling.config import get_config


class FirelingSpider(Spider):
    """
    Pre-configured spider with Fireling defaults.
    
    Usage:
        spider = FirelingSpider(
            start_urls=["https://example.com"],
            name="my_crawl",
            parse_fn=my_parser,
        )
        result = spider.start()
        result.items.to_json("output.json")
    """
    
    def __init__(
        self,
        start_urls: List[str],
        name: str = "fireling",
        parse_fn: Optional[Callable] = None,
        concurrent_requests: int = 5,
        download_delay: float = 0.5,
        crawldir: Optional[str] = None,
        **kwargs
    ):
        self.start_urls = start_urls
        self.name = name
        self._parse_fn = parse_fn
        self.concurrent_requests = concurrent_requests
        self.download_delay = download_delay
        
        if crawldir:
            super().__init__(crawldir=crawldir, **kwargs)
        else:
            super().__init__(**kwargs)
    
    async def parse(self, response: Response):
        if self._parse_fn:
            result = self._parse_fn(response)
            if hasattr(result, '__aiter__'):
                async for item in result:
                    yield item
            elif hasattr(result, '__iter__'):
                for item in result:
                    yield item
            elif result is not None:
                yield result
        else:
            # Default: extract all text and links
            yield {
                "url": str(response.url) if hasattr(response, 'url') else "",
                "title": response.css("title::text").get(""),
                "text": " ".join(response.css("body *::text").getall()[:50]),
                "links": response.css("a::attr(href)").getall()[:20],
            }


def crawl(
    start_urls: List[str],
    parse_fn: Optional[Callable] = None,
    *,
    name: str = "fireling",
    concurrent_requests: int = 5,
    download_delay: float = 0.5,
    output_file: Optional[str] = None,
    crawldir: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """
    Crawl URLs and return extracted items.
    
    Args:
        start_urls: URLs to start crawling from
        parse_fn: Custom parse function (receives Scrapling Response, yields dicts)
        name: Spider name
        concurrent_requests: Max concurrent requests
        download_delay: Delay between requests (seconds)
        output_file: Save results to JSON file
        crawldir: Directory for pause/resume checkpoints
    
    Returns:
        List of extracted items
    """
    spider = FirelingSpider(
        start_urls=start_urls,
        name=name,
        parse_fn=parse_fn,
        concurrent_requests=concurrent_requests,
        download_delay=download_delay,
        crawldir=crawldir,
    )
    
    result = spider.start()
    items = list(result.items) if hasattr(result, 'items') else []
    
    if output_file:
        os.makedirs(os.path.dirname(output_file) or ".", exist_ok=True)
        with open(output_file, 'w') as f:
            json.dump(items, f, indent=2, default=str)
    
    return items
