"""
Fireling CLI — command-line interface.

Usage:
    fireling fetch <url> [--mode fast|stealth|dynamic]
    fireling extract <url> --schema "product name, price"
    fireling search <query> [--num 5] [--fetch]
    fireling serve [--port 3002]
"""

import argparse
import json
import sys


def cmd_fetch(args):
    from fireling.fetch import fetch_markdown
    content = fetch_markdown(args.url, mode=args.mode)
    print(content)


def cmd_extract(args):
    from fireling.extract import extract
    data = extract(args.url, args.schema, mode=args.mode, deep=args.deep)
    print(json.dumps(data, indent=2))


def cmd_search(args):
    from fireling.search import search
    results = search(
        args.query,
        num_results=args.num,
        fetch_content=args.fetch_content
    )
    for r in results:
        print(f"  [{r.get('engine', '?')}] {r['title']}")
        print(f"  {r['url']}")
        print(f"  {r.get('snippet', '')[:120]}")
        if r.get('content'):
            print(f"  Content: {r['content'][:200]}...")
        print()


def cmd_search_extract(args):
    from fireling.search import search_and_extract
    results = search_and_extract(
        args.query,
        args.schema,
        num_results=args.num
    )
    print(json.dumps(results, indent=2))


def cmd_serve(args):
    try:
        import uvicorn
        from fireling.api import app
        print(f"🔥 Fireling API starting on {args.host}:{args.port}")
        uvicorn.run(app, host=args.host, port=args.port)
    except ImportError:
        print("Error: uvicorn not installed. Run: pip install uvicorn fastapi")
        sys.exit(1)


def cmd_mcp(args):
    from fireling.mcp_server import main as mcp_main
    mcp_main()


def main():
    parser = argparse.ArgumentParser(
        description="🔥 Fireling — Unified Stealth Scraping + LLM Extraction",
        prog="fireling"
    )
    subparsers = parser.add_subparsers(dest="command", help="Available commands")
    
    # fetch
    p_fetch = subparsers.add_parser("fetch", help="Fetch a URL and return markdown content")
    p_fetch.add_argument("url", help="URL to fetch")
    p_fetch.add_argument("--mode", choices=["fast", "stealth", "dynamic"], default="fast")
    p_fetch.set_defaults(func=cmd_fetch)
    
    # extract
    p_extract = subparsers.add_parser("extract", help="Extract structured data from a URL")
    p_extract.add_argument("url", help="URL to extract from")
    p_extract.add_argument("--schema", "-s", required=True, help="What to extract")
    p_extract.add_argument("--mode", choices=["fast", "stealth", "dynamic"], default="fast")
    p_extract.add_argument("--deep", action="store_true", help="Use deep model")
    p_extract.set_defaults(func=cmd_extract)
    
    # search
    p_search = subparsers.add_parser("search", help="Search via SearXNG")
    p_search.add_argument("query", help="Search query")
    p_search.add_argument("--num", type=int, default=5)
    p_search.add_argument("--fetch-content", action="store_true", help="Fetch page content too")
    p_search.set_defaults(func=cmd_search)
    
    # search-extract
    p_se = subparsers.add_parser("search-extract", help="Search + extract combo")
    p_se.add_argument("query", help="Search query")
    p_se.add_argument("--schema", "-s", required=True, help="What to extract")
    p_se.add_argument("--num", type=int, default=3)
    p_se.set_defaults(func=cmd_search_extract)
    
    # serve
    p_serve = subparsers.add_parser("serve", help="Start REST API server")
    p_serve.add_argument("--host", default="0.0.0.0")
    p_serve.add_argument("--port", type=int, default=3002)
    p_serve.set_defaults(func=cmd_serve)
    
    # mcp
    p_mcp = subparsers.add_parser("mcp", help="Start MCP server (stdio)")
    p_mcp.set_defaults(func=cmd_mcp)
    
    args = parser.parse_args()
    if not args.command:
        parser.print_help()
        sys.exit(0)
    
    args.func(args)


if __name__ == "__main__":
    main()
