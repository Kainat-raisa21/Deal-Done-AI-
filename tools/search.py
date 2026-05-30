"""
Web search tool powered by Tavily.
Falls back gracefully if TAVILY_API_KEY is not set.
"""

import os
from typing import List, Dict, Any, Optional
from dotenv import load_dotenv

load_dotenv()


def web_search(query: str, max_results: int = 5) -> List[Dict[str, Any]]:
    """
    Search the web using Tavily API.
    Returns a list of results with title, url, content, and score.
    """
    api_key = os.getenv("TAVILY_API_KEY")

    if not api_key or api_key == "your_tavily_api_key_here":
        print(f"[search] TAVILY_API_KEY not set — returning mock results for: {query}")
        return _mock_search_results(query)

    try:
        from tavily import TavilyClient
        client = TavilyClient(api_key=api_key)
        response = client.search(query=query, max_results=max_results)
        return response.get("results", [])
    except Exception as e:
        print(f"[search] Tavily error: {e} — falling back to mock results")
        return _mock_search_results(query)


def news_search(company: str, max_results: int = 5) -> List[Dict[str, Any]]:
    """Search for recent news about a company."""
    query = f"{company} news 2024 2025 latest announcement"
    return web_search(query, max_results=max_results)


def ai_product_search(company: str) -> List[Dict[str, Any]]:
    """Search for recent AI products, features, and tech initiatives by a company."""
    queries = [
        f"{company} AI product launch new feature 2024 2025",
        f"{company} artificial intelligence tool announcement",
        f"{company} AI strategy roadmap innovation",
    ]
    all_results, seen_urls = [], set()
    for query in queries:
        for r in web_search(query, max_results=4):
            url = r.get("url", "")
            if url not in seen_urls:
                seen_urls.add(url)
                all_results.append(r)
    return all_results


def competitor_search(company: str, industry: str = "") -> List[Dict[str, Any]]:
    """Search for competitor landscape."""
    query = f"{company} competitors alternatives {industry} comparison"
    return web_search(query, max_results=5)


def _mock_search_results(query: str) -> List[Dict[str, Any]]:
    """Mock search results for development/testing."""
    return [
        {
            "title": f"Mock result 1 for: {query}",
            "url": "https://example.com/article-1",
            "content": f"This is a mock search result about {query}. The company is expanding rapidly in Q4 2024.",
            "score": 0.95,
        },
        {
            "title": f"Mock result 2 for: {query}",
            "url": "https://example.com/article-2",
            "content": f"Industry analysis: {query} — key trends indicate growth in AI adoption and budget expansion.",
            "score": 0.87,
        },
        {
            "title": f"Mock result 3 for: {query}",
            "url": "https://example.com/article-3",
            "content": f"Recent hiring trends show {query} is investing heavily in engineering and GTM functions.",
            "score": 0.80,
        },
    ]
