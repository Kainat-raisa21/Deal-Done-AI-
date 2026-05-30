"""
Website scraping tool — BeautifulSoup + smart URL discovery.
Tries common URL patterns and falls back gracefully on 404s.
"""

import re
from typing import Dict, Any, List, Optional
from urllib.parse import urljoin, urlparse

try:
    import requests
    from bs4 import BeautifulSoup
    SCRAPING_AVAILABLE = True
except ImportError:
    SCRAPING_AVAILABLE = False

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    )
}
TIMEOUT = 10


def scrape_url(url: str) -> Dict[str, Any]:
    """Scrape a single URL. Returns empty dict on 404/error (no fallback noise)."""
    if not SCRAPING_AVAILABLE:
        return {}
    if not url.startswith("http"):
        url = "https://" + url
    try:
        resp = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
        if resp.status_code == 404:
            return {}          # Silent — page just doesn't exist
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")
        for tag in soup(["script", "style", "nav", "footer", "header"]):
            tag.decompose()
        title    = soup.title.string.strip() if soup.title else ""
        meta     = soup.find("meta", attrs={"name": "description"})
        meta_desc = meta.get("content", "") if meta else ""
        headings = [h.get_text(strip=True) for h in soup.find_all(["h1", "h2", "h3"])[:15]]
        body     = " ".join(soup.get_text(separator=" ").split())[:4000]
        return {"url": url, "title": title, "meta_description": meta_desc,
                "headings": headings, "body_text": body, "success": True}
    except Exception:
        return {}


def discover_base_url(company_name: str) -> Optional[str]:
    """Try a few common URL patterns and return the first one that responds."""
    if not SCRAPING_AVAILABLE:
        return None
    slug = company_name.lower().replace(" ", "").replace(".", "")
    candidates = [
        f"https://www.{slug}.com",
        f"https://{slug}.com",
        f"https://www.{slug}.io",
        f"https://{slug}.io",
    ]
    for url in candidates:
        try:
            resp = requests.get(url, headers=HEADERS, timeout=8, allow_redirects=True)
            if resp.status_code < 400:
                # Use the final URL after redirects
                return resp.url.rstrip("/")
        except Exception:
            continue
    return None


def scrape_company(company_name: str, base_url: Optional[str] = None) -> Dict[str, Any]:
    """
    Scrape multiple pages of a company website.
    Auto-discovers the base URL if not provided.
    Only attempts pages that actually exist (silently skips 404s).
    """
    if base_url is None:
        base_url = discover_base_url(company_name)

    if base_url is None:
        # Can't find the site — return mock data
        return {"home": _mock_scrape(company_name)}

    # Common page paths to try — ordered by value
    paths = {
        "home":     "",
        "about":    "/about",
        "product":  "/product",
        "products": "/products",
        "solutions":"/solutions",
        "pricing":  "/pricing",
        "blog":     "/blog",
        "careers":  "/careers",
        "press":    "/press",
    }

    results = {}
    for key, path in paths.items():
        url = base_url + path if path else base_url
        page = scrape_url(url)
        if page:  # Only keep pages that returned content
            results[key] = page

    # Always ensure at least the homepage is present
    if not results:
        home = scrape_url(base_url)
        results["home"] = home if home else _mock_scrape(company_name)

    return results


def extract_hiring_signals(page: Dict[str, Any]) -> List[str]:
    signals = []
    text = page.get("body_text", "") + " ".join(page.get("headings", []))
    for pattern in [r"hiring\s+([\w\s]+?)(?:engineer|manager|lead)", r"(\d+)\s+open positions?",
                    r"join\s+our\s+([\w\s]+?)\s+team", r"we.re\s+(?:growing|expanding)"]:
        for m in re.findall(pattern, text, re.IGNORECASE):
            s = m.strip() if isinstance(m, str) else " ".join(m).strip()
            if s and len(s) > 2:
                signals.append(s)
    return signals[:8]


def _mock_scrape(company_name: str) -> Dict[str, Any]:
    name = company_name.title()
    return {
        "url": f"https://www.{company_name.lower()}.com",
        "title": f"{name} — AI-Powered Platform",
        "meta_description": f"{name} helps enterprises automate workflows and accelerate growth.",
        "headings": [f"Welcome to {name}", "Built for Enterprise Scale",
                     "Trusted by 500+ companies", "Pricing for every team", "Join our team"],
        "body_text": (
            f"{name} is a fast-growing SaaS platform helping enterprise teams automate "
            "repetitive workflows, reduce operational costs, and improve team productivity. "
            "Our AI-first approach integrates with your existing stack. "
            "Serving 500+ enterprise customers globally. Hiring across engineering, sales, and marketing."
        ),
        "success": False,
    }
