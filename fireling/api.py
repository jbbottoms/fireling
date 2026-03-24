"""
Fireling REST API — FastAPI server replacing Firecrawl's API.
Serves on port 3002 by default.

Start: python3 -m fireling.api
       or: fireling serve
"""

from __future__ import annotations
import json
from typing import Optional, Dict, Any

try:
    from fastapi import FastAPI, HTTPException, Header, Request
    from fastapi.responses import JSONResponse
    from pydantic import BaseModel
except ImportError:
    raise ImportError("FastAPI required. Run: pip install fastapi uvicorn")

from fireling.config import get_config

app = FastAPI(
    title="Fireling API 🔥",
    description="Unified Stealth Scraping + LLM Extraction",
    version="0.1.0",
)


# --- Auth ---

def verify_auth(authorization: Optional[str] = None):
    config = get_config()
    if not config.api_key:
        return  # No auth required
    if not authorization:
        raise HTTPException(401, "Authorization header required")
    token = authorization.replace("Bearer ", "")
    if token != config.api_key:
        raise HTTPException(403, "Invalid API key")


# --- Models ---

class ScrapeRequest(BaseModel):
    url: str
    mode: str = "fast"

class ExtractRequest(BaseModel):
    url: str
    schema_: str  # 'schema' is reserved in Pydantic
    mode: str = "fast"
    deep: bool = False
    
    class Config:
        fields = {"schema_": "schema"}

class SearchRequest(BaseModel):
    query: str
    num_results: int = 5
    fetch_content: bool = False

class SearchExtractRequest(BaseModel):
    query: str
    schema_: str
    num_results: int = 3
    
    class Config:
        fields = {"schema_": "schema"}


# --- Endpoints ---

@app.get("/")
async def root():
    return {"service": "Fireling 🔥", "version": "0.1.0", "status": "online"}


@app.post("/scrape")
async def scrape(req: ScrapeRequest, authorization: Optional[str] = Header(None)):
    verify_auth(authorization)
    from fireling.fetch import fetch_markdown
    try:
        content = fetch_markdown(req.url, mode=req.mode)
        return {"success": True, "data": {"content": content, "url": req.url}}
    except Exception as e:
        return JSONResponse(status_code=500, content={"success": False, "error": str(e)})


@app.post("/extract")
async def extract_endpoint(request: Request, authorization: Optional[str] = Header(None)):
    verify_auth(authorization)
    body = await request.json()
    from fireling.extract import extract
    try:
        data = extract(
            body["url"],
            body.get("schema", ""),
            mode=body.get("mode"),
            deep=body.get("deep", False)
        )
        return {"success": True, "data": data}
    except Exception as e:
        return JSONResponse(status_code=500, content={"success": False, "error": str(e)})


@app.post("/search")
async def search_endpoint(req: SearchRequest, authorization: Optional[str] = Header(None)):
    verify_auth(authorization)
    from fireling.search import search
    try:
        results = search(
            req.query,
            num_results=req.num_results,
            fetch_content=req.fetch_content
        )
        return {"success": True, "data": results}
    except Exception as e:
        return JSONResponse(status_code=500, content={"success": False, "error": str(e)})


@app.post("/search-extract")
async def search_extract_endpoint(request: Request, authorization: Optional[str] = Header(None)):
    verify_auth(authorization)
    body = await request.json()
    from fireling.search import search_and_extract
    try:
        results = search_and_extract(
            body["query"],
            body.get("schema", ""),
            num_results=body.get("num_results", 3)
        )
        return {"success": True, "data": results}
    except Exception as e:
        return JSONResponse(status_code=500, content={"success": False, "error": str(e)})


if __name__ == "__main__":
    import uvicorn
    config = get_config()
    print(f"🔥 Fireling API starting on {config.api_host}:{config.api_port}")
    uvicorn.run(app, host=config.api_host, port=config.api_port)
