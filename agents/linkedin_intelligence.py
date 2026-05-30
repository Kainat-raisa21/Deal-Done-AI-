"""
LinkedIn Intelligence Agent
- Live Playwright scrape of executive personal profiles (if available)
- Falls back to Tavily web search
- Prints raw posts + profile data to terminal for transparency
- Collects LinkedIn URLs as citations
"""

from dotenv import load_dotenv
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser

from schemas.state import SalesAgentState
from tools.search import web_search
from tools.llm_client import get_llm, invoke_with_retry
from tools.linkedin_scraper import (
    scrape_linkedin_company,
    get_linkedin_intelligence_summary,
    PLAYWRIGHT_AVAILABLE,
    LINKEDIN_EMAIL,
)

load_dotenv()

SYSTEM_PROMPT = """You are a LinkedIn intelligence analyst for a B2B sales team.
Analyse LinkedIn-sourced information about company executives.
Pay special attention to AI product mentions, strategic priorities, and GTM signals.

Return a JSON object with these exact keys:
- key_executives: list of objects {"name", "title"}
- exec_posts_analysis: list of objects {"executive", "topic", "key_insight", "url"}
- company_post_themes: list of themes executives post about
- hiring_trends: list of active hiring signals
- gtm_focus_signals: list of GTM strategy signals with evidence
- expansion_initiatives: list of growth/expansion signals
- organizational_focus: list of internal priorities
- ai_mentions: list of AI tools/products mentioned by executives
- scraped_live: false
- confidence: float 0.0-1.0

Return ONLY valid JSON. No markdown."""

USER_PROMPT = """Company: {company_name}

Search results (LinkedIn-sourced):
{search_results}

Extract LinkedIn intelligence and return JSON."""


def _print_raw_linkedin(company: str, raw_data: dict = None, search_results: list = None):
    """Print raw LinkedIn data to terminal."""
    print(f"\n{'─'*60}")
    print(f"  RAW DATA — LinkedIn Intelligence for: {company}")
    print(f"{'─'*60}")

    if raw_data and raw_data.get("scraped"):
        print(f"  Mode: LIVE PLAYWRIGHT SCRAPE")
        for exec in raw_data.get("executives", []):
            print(f"\n  👤 {exec.get('name','?')} — {exec.get('headline','')[:80]}")
            print(f"     Location: {exec.get('location','')}")
            if exec.get("about"):
                print(f"     About: {exec.get('about','')[:150]}...")
            posts = exec.get("recent_posts", [])
            if posts:
                print(f"     Recent posts ({len(posts)} found):")
                for i, post in enumerate(posts[:3], 1):
                    print(f"       [{i}] {post[:180].strip()}...")
    elif search_results:
        print(f"  Mode: TAVILY WEB SEARCH FALLBACK")
        print(f"  ({len(search_results)} results found)")
        for i, r in enumerate(search_results[:6], 1):
            print(f"\n  [{i}] {r.get('title','')}")
            print(f"       URL: {r.get('url','')}")
            print(f"       → {r.get('content','')[:150].strip()}...")
    print(f"\n{'─'*60}\n")


def _fallback_web_search(company: str):
    """Tavily-based fallback when Playwright is unavailable or fails."""
    print("[LinkedInIntelligence] Using Tavily fallback...")
    all_results, seen_urls = [], set()
    for results in [
        web_search(f"{company} CEO CMO VP Marketing LinkedIn post AI 2025"),
        web_search(f"{company} executive leadership AI strategy announcement"),
        web_search(f"{company} LinkedIn hiring growth 2025"),
        web_search(f"site:linkedin.com {company} executive post"),
    ]:
        for r in results:
            url = r.get("url", "")
            if url not in seen_urls:
                seen_urls.add(url)
                all_results.append(r)
    return all_results


def run_linkedin_intelligence(state: SalesAgentState) -> SalesAgentState:
    company = state.get("target_company", "")
    if not company:
        return {**state, "errors": state.get("errors", []) + ["LinkedInIntelligence: No target_company"]}

    print(f"[LinkedInIntelligence] Extracting LinkedIn signals for: {company}")

    result       = {}
    new_sources  = []
    scraper_used = False
    raw_data     = None
    search_results = None

    # ── Path 1: Live Playwright scrape ────────────────────────────────────
    if PLAYWRIGHT_AVAILABLE and LINKEDIN_EMAIL:
        try:
            print("[LinkedInIntelligence] Attempting live LinkedIn scrape...")
            raw_data = scrape_linkedin_company(company_name=company, headless=True)
            if raw_data.get("scraped"):
                result = get_linkedin_intelligence_summary(raw_data)
                scraper_used = True
                # Build sources from executive profile URLs
                for exec in raw_data.get("executives", []):
                    if exec.get("url"):
                        new_sources.append({
                            "agent":      "linkedin_intelligence",
                            "type":       "linkedin_profile",
                            "title":      f"{exec.get('name','')} — {exec.get('headline','')[:60]}",
                            "url":        exec.get("url", ""),
                            "snippet":    "\n".join(exec.get("recent_posts", [])[:2])[:300],
                            "confidence": 0.92,
                        })
            else:
                print(f"[LinkedInIntelligence] Scraper returned no data — falling back")
        except Exception as e:
            print(f"[LinkedInIntelligence] Scraper error: {e} — falling back")

    # ── Path 2: Tavily fallback ───────────────────────────────────────────
    if not scraper_used:
        search_results = _fallback_web_search(company)
        formatted = "\n\n".join([
            f"[{i+1}] TITLE: {r.get('title','')}\n"
            f"     URL: {r.get('url','')}\n"
            f"     CONTENT: {r.get('content','')[:400]}"
            for i, r in enumerate(search_results[:12])
        ])
        llm = get_llm(tier="fast", temperature=0.1)
        prompt = ChatPromptTemplate.from_messages([("system", SYSTEM_PROMPT), ("human", USER_PROMPT)])
        chain = prompt | llm | JsonOutputParser()
        try:
            result = invoke_with_retry(chain, {"company_name": company, "search_results": formatted})
        except Exception as e:
            print(f"[LinkedInIntelligence] Fallback LLM error: {e}")
            result = {"error": str(e), "confidence": 0.0}

        for r in (search_results or []):
            if r.get("url"):
                new_sources.append({
                    "agent":      "linkedin_intelligence",
                    "type":       "web_search",
                    "title":      r.get("title", ""),
                    "url":        r.get("url", ""),
                    "snippet":    r.get("content", "")[:250],
                    "confidence": r.get("score", 0.7),
                })

    # ── Print raw data ────────────────────────────────────────────────────
    _print_raw_linkedin(company, raw_data=raw_data, search_results=search_results)

    # Print AI mentions if found
    ai_mentions = result.get("ai_mentions", [])
    if ai_mentions:
        print(f"  🤖 AI MENTIONS FROM LINKEDIN:")
        for m in ai_mentions:
            print(f"     • {m}")
        print()

    print(f"[LinkedInIntelligence] {len(result.get('key_executives', []))} executives, "
          f"{len(result.get('gtm_focus_signals', []))} GTM signals "
          f"({'live scrape' if scraper_used else 'web search'})")

    return {
        **state,
        "linkedin_intelligence": result,
        "collected_sources":     state.get("collected_sources", []) + new_sources,
        "steps_completed":       state.get("steps_completed", []) + ["linkedin_intelligence"],
    }
