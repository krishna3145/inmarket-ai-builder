"""
MCP Server - News API Wrapper
Wraps NewsAPI endpoints as clean tool-callable microservice endpoints.
"""

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
import httpx
import os
from typing import Optional

# Load from environment directly - works with both .env and PowerShell $env:
NEWS_API_KEY = os.environ.get("NEWS_API_KEY")

# Try loading from .env file manually as fallback
if not NEWS_API_KEY:
    try:
        env_path = os.path.join(os.path.dirname(__file__), ".env")
        if os.path.exists(env_path):
            with open(env_path) as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith("#") and "=" in line:
                        key, val = line.split("=", 1)
                        if key.strip() == "NEWS_API_KEY":
                            NEWS_API_KEY = val.strip()
                            break
    except Exception:
        pass

NEWS_API_BASE = "https://newsapi.org/v2"

app = FastAPI(
    title="News MCP Server",
    description="MCP wrapper around NewsAPI for LLM agent tool calling",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def check_api_key():
    if not NEWS_API_KEY:
        raise HTTPException(
            status_code=500,
            detail="NEWS_API_KEY not configured in environment"
        )


@app.get("/health")
async def health():
    return {
        "status": "ok",
        "service": "news-mcp-server",
        "api_key_configured": bool(NEWS_API_KEY)
    }


@app.get("/news/top-headlines")
async def get_top_headlines(
    query: Optional[str] = Query(None),
    category: Optional[str] = Query(None),
    country: str = Query("us"),
    page_size: int = Query(5)
):
    check_api_key()
    params = {
        "apiKey": NEWS_API_KEY,
        "country": country,
        "pageSize": min(page_size, 10)
    }
    if query:
        params["q"] = query
    if category:
        params["category"] = category

    async with httpx.AsyncClient(timeout=15) as client:
        response = await client.get(f"{NEWS_API_BASE}/top-headlines", params=params)
        if response.status_code != 200:
            raise HTTPException(status_code=response.status_code, detail=response.text)
        data = response.json()
        articles = data.get("articles", [])
        return {
            "total_results": data.get("totalResults", 0),
            "articles": [
                {
                    "title": a.get("title"),
                    "description": a.get("description"),
                    "source": a.get("source", {}).get("name"),
                    "published_at": a.get("publishedAt"),
                    "url": a.get("url")
                }
                for a in articles
                if a.get("title") and "[Removed]" not in a.get("title", "")
            ]
        }


@app.get("/news/search")
async def search_news(
    query: str = Query(...),
    sort_by: str = Query("publishedAt"),
    page_size: int = Query(5)
):
    check_api_key()
    params = {
        "apiKey": NEWS_API_KEY,
        "q": query,
        "sortBy": sort_by,
        "pageSize": min(page_size, 10),
        "language": "en"
    }
    async with httpx.AsyncClient(timeout=15) as client:
        response = await client.get(f"{NEWS_API_BASE}/everything", params=params)
        if response.status_code != 200:
            raise HTTPException(status_code=response.status_code, detail=response.text)
        data = response.json()
        articles = data.get("articles", [])
        return {
            "total_results": data.get("totalResults", 0),
            "query": query,
            "articles": [
                {
                    "title": a.get("title"),
                    "description": a.get("description"),
                    "source": a.get("source", {}).get("name"),
                    "published_at": a.get("publishedAt"),
                    "url": a.get("url")
                }
                for a in articles
                if a.get("title") and "[Removed]" not in a.get("title", "")
            ]
        }


@app.get("/news/sources")
async def get_sources(
    category: Optional[str] = Query(None),
    country: Optional[str] = Query(None)
):
    check_api_key()
    params = {"apiKey": NEWS_API_KEY}
    if category:
        params["category"] = category
    if country:
        params["country"] = country

    async with httpx.AsyncClient(timeout=15) as client:
        response = await client.get(f"{NEWS_API_BASE}/top-headlines/sources", params=params)
        if response.status_code != 200:
            raise HTTPException(status_code=response.status_code, detail=response.text)
        data = response.json()
        return {
            "sources": [
                {
                    "id": s.get("id"),
                    "name": s.get("name"),
                    "description": s.get("description"),
                    "category": s.get("category"),
                    "country": s.get("country")
                }
                for s in data.get("sources", [])
            ]
        }