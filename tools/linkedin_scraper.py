"""
LinkedIn Scraper — Playwright-based
Scrapes personal profiles of key executives at the target company.

Flow:
  1. Login to LinkedIn
  2. Search for executives at the target company (CEO, CMO, VP Marketing, CRO, etc.)
  3. For each executive found (up to 4):
       - Scrape their profile (name, headline, location, about, experience)
       - Scrape their recent posts/activity (with infinite scroll)
  4. Return structured intelligence ready for the LinkedIn agent

Falls back gracefully if Playwright is not installed or login fails.
"""

import os
import time
from typing import Dict, Any, List, Optional
from dotenv import load_dotenv

load_dotenv()

LINKEDIN_EMAIL    = os.getenv("LINKEDIN_EMAIL", "")
LINKEDIN_PASSWORD = os.getenv("LINKEDIN_PASSWORD", "")

# Executive titles to search for (in priority order)
EXEC_TITLES = [
    "CMO",
    "VP Marketing",
    "VP of Marketing",
    "Chief Marketing Officer",
    "CRO",
    "VP Sales",
    "Head of Marketing",
    "Director of Marketing",
    "CEO",
]

try:
    from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout
    PLAYWRIGHT_AVAILABLE = True
except ImportError:
    PLAYWRIGHT_AVAILABLE = False


# ── Login ────────────────────────────────────────────────────────────────────

def _login(page) -> bool:
    """Log into LinkedIn. Returns True on success."""
    if not LINKEDIN_EMAIL or not LINKEDIN_PASSWORD:
        print("[LinkedInScraper] No credentials in .env")
        return False
    try:
        page.goto("https://www.linkedin.com/login", timeout=15000)
        page.fill('input[name="session_key"]',      LINKEDIN_EMAIL)
        page.fill('input[name="session_password"]', LINKEDIN_PASSWORD)
        page.click('button[type="submit"]')
        page.wait_for_timeout(3000)

        if "login" in page.url or "checkpoint" in page.url:
            print("[LinkedInScraper] Login failed or CAPTCHA triggered")
            return False

        print("[LinkedInScraper] Login successful")
        return True
    except Exception as e:
        print(f"[LinkedInScraper] Login error: {e}")
        return False


# ── Find Executive Profile URLs ──────────────────────────────────────────────

def _find_executive_profiles(page, company_name: str) -> List[Dict[str, str]]:
    """
    Search LinkedIn for key executives at the company.
    Returns list of {"name": ..., "title": ..., "url": ...}
    """
    found = []
    seen_urls = set()

    for title in EXEC_TITLES:
        if len(found) >= 4:
            break
        try:
            query = f"{company_name} {title}"
            search_url = (
                f"https://www.linkedin.com/search/results/people/"
                f"?keywords={query.replace(' ', '%20')}"
                f"&origin=GLOBAL_SEARCH_HEADER"
            )
            page.goto(search_url, timeout=15000)
            page.wait_for_timeout(2000)

            # Grab person cards from search results
            cards = page.query_selector_all("li.reusable-search__result-container")
            for card in cards[:3]:
                try:
                    # Profile link
                    link_el = card.query_selector("a[href*='/in/']")
                    if not link_el:
                        continue
                    href = link_el.get_attribute("href") or ""
                    slug = href.split("/in/")[1].split("?")[0].rstrip("/")
                    profile_url = f"https://www.linkedin.com/in/{slug}/"

                    if profile_url in seen_urls:
                        continue

                    # Name and subtitle
                    name_el     = card.query_selector("span[aria-hidden='true']")
                    subtitle_el = card.query_selector("div.entity-result__primary-subtitle")
                    name     = name_el.inner_text().strip()     if name_el     else ""
                    subtitle = subtitle_el.inner_text().strip() if subtitle_el else ""

                    # Only include if subtitle mentions the company
                    if company_name.lower() in subtitle.lower() or not subtitle:
                        seen_urls.add(profile_url)
                        found.append({"name": name, "title": subtitle, "url": profile_url})
                        print(f"  [LinkedInScraper] Found exec: {name} — {subtitle}")

                    if len(found) >= 4:
                        break
                except Exception:
                    continue
        except Exception as e:
            print(f"  [LinkedInScraper] Search error for '{title}': {e}")
            continue

    return found


# ── Scrape Personal Profile ──────────────────────────────────────────────────

def _scrape_profile(page, profile_url: str) -> Dict[str, Any]:
    """
    Scrape a LinkedIn personal profile — matches the structure of your original code.
    Extracts: name, headline, location, about, experience/skills, recent posts.
    """
    result = {
        "url":          profile_url,
        "name":         "",
        "headline":     "",
        "location":     "",
        "about":        "",
        "experience":   "",
        "recent_posts": [],
    }

    try:
        page.goto(profile_url, timeout=15000)
        page.wait_for_timeout(2500)

        # ── Name ─────────────────────────────────────────────────────────────
        for sel in ["h1.text-heading-xlarge", "h1.inline", "h1"]:
            el = page.query_selector(sel)
            if el:
                result["name"] = el.inner_text().strip()
                break

        # ── Headline ─────────────────────────────────────────────────────────
        for sel in ["div.text-body-medium.break-words", "div.text-body-medium",
                    ".pv-text-details__left-panel .text-body-medium"]:
            el = page.query_selector(sel)
            if el:
                result["headline"] = el.inner_text().strip()
                break

        # ── Location ─────────────────────────────────────────────────────────
        for sel in ["span.text-body-small.inline", "span.text-body-small",
                    ".pv-text-details__left-panel span.t-black--light"]:
            el = page.query_selector(sel)
            if el:
                text = el.inner_text().strip()
                # Location is usually short (city, country) — filter out long text
                if text and len(text) < 80:
                    result["location"] = text
                    break

        # ── About ─────────────────────────────────────────────────────────────
        for sel in ["div#about ~ div div.display-flex span[aria-hidden='true']",
                    "section.pv-about-section div.pv-shared-text-with-see-more span",
                    "div.pv-about__summary-text"]:
            el = page.query_selector(sel)
            if el:
                result["about"] = el.inner_text().strip()
                break

        # ── Experience / Skills ───────────────────────────────────────────────
        for sel in ["section#experience div.pvs-list__container",
                    "section.pv-profile-section.experience-section",
                    "div#experience ~ div"]:
            el = page.query_selector(sel)
            if el:
                result["experience"] = el.inner_text().strip()[:800]
                break

        print(f"  [LinkedInScraper] Profile: {result['name']} | {result['headline'][:60]}")

    except Exception as e:
        print(f"  [LinkedInScraper] Profile scrape error ({profile_url}): {e}")

    # ── Recent Posts (separate activity page) ────────────────────────────────
    try:
        activity_url = profile_url.rstrip("/") + "/recent-activity/all/"
        page.goto(activity_url, timeout=15000)

        posts = []
        last_height = 0

        for _ in range(4):   # max 4 scrolls
            try:
                page.wait_for_selector("div.update-components-text", timeout=6000)
            except PlaywrightTimeout:
                break

            # Collect visible posts
            for el in page.query_selector_all("div.update-components-text"):
                text = el.inner_text().strip()
                if text and len(text) > 20 and text not in posts:
                    posts.append(text)

            # Scroll down
            page.evaluate("window.scrollBy(0, document.body.scrollHeight)")
            page.wait_for_timeout(2000)

            new_height = page.evaluate("document.body.scrollHeight")
            if new_height == last_height:
                break
            last_height = new_height

        result["recent_posts"] = posts[:8]
        print(f"  [LinkedInScraper] Scraped {len(result['recent_posts'])} posts for {result['name']}")

    except Exception as e:
        print(f"  [LinkedInScraper] Activity scrape error: {e}")

    return result


# ── Main Public Function ─────────────────────────────────────────────────────

def scrape_linkedin_company(
    company_name: str,
    headless: bool = True,
) -> Dict[str, Any]:
    """
    Scrape LinkedIn personal profiles of key executives at a company.

    Returns:
    {
        "company": str,
        "executives": [
            {
                "name": str,
                "headline": str,
                "location": str,
                "about": str,
                "experience": str,
                "recent_posts": [str, ...]
            },
            ...
        ],
        "scraped": bool
    }
    """
    if not PLAYWRIGHT_AVAILABLE:
        return {"error": "playwright_not_installed", "company": company_name, "scraped": False}

    if not LINKEDIN_EMAIL or not LINKEDIN_PASSWORD:
        return {"error": "no_credentials", "company": company_name, "scraped": False}

    result = {"company": company_name, "executives": [], "scraped": False}

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=headless)
        context = browser.new_context(
            user_agent=(
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/124.0.0.0 Safari/537.36"
            )
        )
        page = context.new_page()

        if not _login(page):
            browser.close()
            return {**result, "error": "login_failed"}

        try:
            # Step 1: Find executive profile URLs
            print(f"[LinkedInScraper] Searching for {company_name} executives...")
            exec_list = _find_executive_profiles(page, company_name)

            if not exec_list:
                print(f"[LinkedInScraper] No executives found for {company_name}")
                browser.close()
                return {**result, "error": "no_executives_found"}

            # Step 2: Scrape each executive's personal profile
            for exec_info in exec_list:
                profile_data = _scrape_profile(page, exec_info["url"])
                # Merge the search-result title with the scraped headline
                if not profile_data.get("headline") and exec_info.get("title"):
                    profile_data["headline"] = exec_info["title"]
                result["executives"].append(profile_data)

            result["scraped"] = True
            print(f"[LinkedInScraper] Done — scraped {len(result['executives'])} executive profiles")

        except Exception as e:
            print(f"[LinkedInScraper] Error: {e}")
            result["error"] = str(e)
        finally:
            browser.close()

    return result


def get_linkedin_intelligence_summary(scraped: Dict[str, Any]) -> Dict[str, Any]:
    """
    Convert raw scraped executive profile data into structured intelligence
    for the LinkedIn Intelligence Agent.
    """
    if not scraped.get("scraped"):
        return {}

    executives = scraped.get("executives", [])

    key_executives = [
        {"name": e.get("name", ""), "title": e.get("headline", "")}
        for e in executives if e.get("name")
    ]

    exec_post_analysis = []
    for e in executives:
        posts = e.get("recent_posts", [])
        for post in posts[:2]:   # Top 2 posts per exec
            exec_post_analysis.append({
                "executive": f"{e.get('name', '')} — {e.get('headline', '')[:60]}",
                "topic":     "Recent LinkedIn Post",
                "key_insight": post[:300],
            })

    # Extract GTM signals from all posts
    all_posts = []
    for e in executives:
        all_posts.extend(e.get("recent_posts", []))

    gtm_signals = [p[:200] for p in all_posts[:5]]

    return {
        "key_executives":       key_executives,
        "exec_posts_analysis":  exec_post_analysis,
        "company_post_themes":  [],   # Would need company page scrape
        "hiring_trends":        [],
        "gtm_focus_signals":    gtm_signals,
        "expansion_initiatives": [],
        "organizational_focus": [e.get("about", "")[:200] for e in executives if e.get("about")][:3],
        "scraped_live":         True,
        "confidence":           0.92,
    }
