"""
Fireling extract module — LLM-powered structured data extraction using Gemini.

Uses google-genai SDK directly for maximum model compatibility.
"""

from __future__ import annotations
import json
import os
from typing import Optional, Union, Dict, Any, List

from fireling.config import get_config
from fireling.fetch import fetch, fetch_markdown


def _get_genai_client():
    """Get the Gemini/GenAI client."""
    from google import genai
    config = get_config()
    api_key = config.google_api_key or os.environ.get("GOOGLE_API_KEY", "")
    if not api_key:
        raise RuntimeError("No Google API key. Set GOOGLE_API_KEY or FIRELING_GOOGLE_API_KEY.")
    return genai.Client(api_key=api_key)


def extract(
    url_or_html: str,
    schema: Union[str, Dict, List[str]],
    *,
    mode: Optional[str] = None,
    deep: bool = False,
    raw_html: bool = False,
) -> Dict[str, Any]:
    """
    Extract structured data from a URL or HTML using Gemini.
    
    Args:
        url_or_html: URL to fetch and extract from, or raw HTML if raw_html=True
        schema: What to extract. Can be:
            - A string: "product name, price, description"
            - A list: ["title", "author", "date", "summary"]
            - A dict: {"product": {"name": "str", "price": "float", "in_stock": "bool"}}
        mode: Fetch mode (fast/stealth/dynamic). Ignored if raw_html=True.
        deep: Use the deep Gemini model (3.1 Pro) instead of Flash Lite
        raw_html: If True, treat url_or_html as raw HTML instead of a URL
    
    Returns:
        Extracted data as a dictionary
    """
    config = get_config()
    
    # Get page content
    if raw_html:
        content = url_or_html
    else:
        content = fetch_markdown(url_or_html, mode=mode)
    
    # Truncate if too long (Gemini handles 1M tokens but no need to waste)
    if len(content) > 50000:
        content = content[:50000] + "\n\n[... content truncated ...]"
    
    # Build schema description
    if isinstance(schema, str):
        schema_desc = schema
    elif isinstance(schema, list):
        schema_desc = "Extract the following fields: " + ", ".join(schema)
    elif isinstance(schema, dict):
        schema_desc = f"Extract data matching this JSON schema:\n```json\n{json.dumps(schema, indent=2)}\n```"
    else:
        schema_desc = str(schema)
    
    # Build prompt
    prompt = (
        f"Extract structured data from the following web page content.\n\n"
        f"EXTRACTION SCHEMA: {schema_desc}\n\n"
        f"Return ONLY a valid JSON object (no markdown code blocks, no explanation). "
        f"If multiple items match, return a JSON array.\n\n"
        f"PAGE CONTENT:\n{content}"
    )
    
    # Call Gemini via google-genai SDK
    model_name = config.gemini_deep_model if deep else config.gemini_model
    
    try:
        client = _get_genai_client()
        response = client.models.generate_content(
            model=model_name,
            contents=prompt,
        )
        
        response_text = response.text.strip() if response.text else ""
        
        if not response_text:
            return {"error": "Empty response from Gemini", "parsed": False}
        
        # Strip markdown code blocks if present
        if response_text.startswith("```"):
            lines = response_text.split("\n")
            response_text = "\n".join(
                lines[1:-1] if lines[-1].strip() == "```" else lines[1:]
            )
        
        try:
            return json.loads(response_text)
        except json.JSONDecodeError:
            return {"raw_response": response_text, "parsed": False}
            
    except Exception as e:
        return {"error": str(e), "parsed": False}


def extract_batch(
    urls: List[str],
    schema: Union[str, Dict, List[str]],
    *,
    mode: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Extract structured data from multiple URLs."""
    results = []
    for url in urls:
        try:
            data = extract(url, schema, mode=mode)
            data["_source_url"] = url
            results.append(data)
        except Exception as e:
            results.append({"_source_url": url, "error": str(e)})
    return results
