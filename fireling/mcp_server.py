"""
Fireling MCP Server — Model Context Protocol server for AI agents.
Drop-in replacement for firecrawl-mcp.

Start: python3 -m fireling.mcp_server
"""

from __future__ import annotations
import json
import sys
import time
from typing import Any

# MCP protocol over stdio
# Uses the simple JSON-RPC over stdin/stdout pattern

# Eager imports — pay the cost at startup, not on first tool call
try:
    import httpx
    from fireling.config import get_config
    from fireling.fetch import fetch, fetch_markdown
    from fireling.search import search, search_and_extract
    from fireling.extract import extract
    sys.stderr.write("🔥 Fireling modules preloaded\n")
    sys.stderr.flush()
except Exception as e:
    sys.stderr.write(f"⚠️ Preload warning: {e}\n")
    sys.stderr.flush()


def handle_initialize(params: dict) -> dict:
    return {
        "protocolVersion": "2024-11-05",
        "capabilities": {
            "tools": {"listChanged": False}
        },
        "serverInfo": {
            "name": "fireling",
            "version": "0.1.0"
        }
    }


def get_tools() -> list:
    return [
        {
            "name": "fireling_fetch",
            "description": "Fetch a URL with stealth anti-bot bypass. Returns page content as markdown. Modes: fast (HTTP), stealth (Cloudflare bypass), dynamic (full browser).",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "url": {"type": "string", "description": "URL to fetch"},
                    "mode": {
                        "type": "string",
                        "enum": ["fast", "stealth", "dynamic"],
                        "default": "fast",
                        "description": "Fetch mode"
                    }
                },
                "required": ["url"]
            }
        },
        {
            "name": "fireling_extract",
            "description": "Extract structured data from a URL using Gemini LLM. Provide a schema describing what to extract.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "url": {"type": "string", "description": "URL to extract from"},
                    "schema": {"type": "string", "description": "What to extract, e.g. 'product name, price, description'"},
                    "mode": {
                        "type": "string",
                        "enum": ["fast", "stealth", "dynamic"],
                        "default": "fast"
                    },
                    "deep": {
                        "type": "boolean",
                        "default": False,
                        "description": "Use deep model (Gemini Pro) for complex extraction"
                    }
                },
                "required": ["url", "schema"]
            }
        },
        {
            "name": "fireling_search",
            "description": "Search the web via SearXNG and optionally fetch content from results.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Search query"},
                    "num_results": {
                        "type": "integer",
                        "default": 5,
                        "description": "Number of results"
                    },
                    "fetch_content": {
                        "type": "boolean",
                        "default": False,
                        "description": "Also fetch markdown content from each result"
                    }
                },
                "required": ["query"]
            }
        },
        {
            "name": "fireling_search_and_extract",
            "description": "Search the web, fetch top results, and extract structured data from each using Gemini.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Search query"},
                    "schema": {"type": "string", "description": "What to extract from each result"},
                    "num_results": {
                        "type": "integer",
                        "default": 3,
                        "description": "Number of results to process"
                    }
                },
                "required": ["query", "schema"]
            }
        }
    ]


def handle_tool_call(name: str, arguments: dict) -> dict:
    """Execute a tool and return results."""
    t0 = time.time()
    sys.stderr.write(f"🔧 Tool call: {name} ...\n")
    sys.stderr.flush()
    try:
        if name == "fireling_fetch":
            from fireling.fetch import fetch_markdown
            content = fetch_markdown(
                arguments["url"],
                mode=arguments.get("mode", "fast")
            )
            return {"content": [{"type": "text", "text": content}]}
        
        elif name == "fireling_extract":
            from fireling.extract import extract
            data = extract(
                arguments["url"],
                arguments["schema"],
                mode=arguments.get("mode"),
                deep=arguments.get("deep", False)
            )
            return {"content": [{"type": "text", "text": json.dumps(data, indent=2)}]}
        
        elif name == "fireling_search":
            from fireling.search import search
            results = search(
                arguments["query"],
                num_results=arguments.get("num_results", 5),
                fetch_content=arguments.get("fetch_content", False)
            )
            return {"content": [{"type": "text", "text": json.dumps(results, indent=2)}]}
        
        elif name == "fireling_search_and_extract":
            from fireling.search import search_and_extract
            results = search_and_extract(
                arguments["query"],
                arguments["schema"],
                num_results=arguments.get("num_results", 3)
            )
            return {"content": [{"type": "text", "text": json.dumps(results, indent=2)}]}
        
        else:
            return {"content": [{"type": "text", "text": f"Unknown tool: {name}"}], "isError": True}
    
    except Exception as e:
        elapsed = time.time() - t0
        sys.stderr.write(f"❌ {name} failed after {elapsed:.1f}s: {e}\n")
        sys.stderr.flush()
        return {"content": [{"type": "text", "text": f"Error: {str(e)}"}], "isError": True}


def process_message(msg: dict) -> dict | None:
    """Process a JSON-RPC message and return a response."""
    method = msg.get("method", "")
    msg_id = msg.get("id")
    params = msg.get("params", {})
    
    if method == "initialize":
        return {"jsonrpc": "2.0", "id": msg_id, "result": handle_initialize(params)}
    
    elif method == "notifications/initialized":
        return None  # No response for notifications
    
    elif method == "tools/list":
        return {"jsonrpc": "2.0", "id": msg_id, "result": {"tools": get_tools()}}
    
    elif method == "tools/call":
        result = handle_tool_call(params.get("name", ""), params.get("arguments", {}))
        return {"jsonrpc": "2.0", "id": msg_id, "result": result}
    
    elif method == "ping":
        return {"jsonrpc": "2.0", "id": msg_id, "result": {}}
    
    else:
        return {"jsonrpc": "2.0", "id": msg_id, "result": {}}


def main():
    """Run the MCP server over stdio."""
    sys.stderr.write("🔥 Fireling MCP Server v0.1.0 starting...\n")
    sys.stderr.flush()
    
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        
        try:
            msg = json.loads(line)
            response = process_message(msg)
            
            if response is not None:
                output = json.dumps(response)
                sys.stdout.write(output + "\n")
                sys.stdout.flush()
        
        except json.JSONDecodeError as e:
            sys.stderr.write(f"JSON decode error: {e}\n")
            sys.stderr.flush()
        except Exception as e:
            sys.stderr.write(f"Error: {e}\n")
            sys.stderr.flush()
            if msg.get("id"):
                error_resp = {
                    "jsonrpc": "2.0",
                    "id": msg.get("id"),
                    "error": {"code": -32603, "message": str(e)}
                }
                sys.stdout.write(json.dumps(error_resp) + "\n")
                sys.stdout.flush()


if __name__ == "__main__":
    main()
