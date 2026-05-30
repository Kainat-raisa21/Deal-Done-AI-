"""
Web Research Agent
- Searches for company news, campaigns, industry trends
- Dedicated AI product/initiative search (new products, features, roadmap)
- Prints raw search results to terminal so user can verify real data
- Collects citations (title + url + snippet) for every claim
"""

from dotenv import load_dotenv
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser

from schemas.state import SalesAgentState
from tools.search import web_search, news_search, ai_product_search
from tools.llm_client import get_llm, invoke_with_retry

load_dotenv()

SYSTEM_PROMPT = """You are a market intelligence analyst for a B2B sales team.
Analyse web search results about a target company. Pay special attention to:
- Recent AI product launches or features (VERY important — cite the exact product name)
- Strategic technology investments and roadmap
- Marketing campaigns and go-to-market signals
- Competitive pressures and news

For every insight you include, reference the specific source evidence.

Return a JSON object with these exact keys:
- recent_news: list of objects {"headline", "summary", "relevance", "url", "date"}
- ai_products_and_initiatives: list of objects {"product_name", "description", "launch_date", "significance", "url"}
- recent_campaigns: list of recent marketing campaigns or themes
- market_trends: list of broader industry trends
- public_sentiment: brief summary of public perception
- industry_pressure: list of competitive/market pressures
- news_highlights: list of key highlights relevant to selling to them
- sources: list of objects {"title", "url", "key_finding"}
- confidence: float 0.0-1.0

Return ONLY valid JSON. No markdown."""

USER_PROMPT = """Company: {company_name}
Product we're selling: {product_being_sold}

=== GENERAL NEWS & STRATEGY ===
{general_results}

=== AI PRODUCTS & INITIATIVES ===
{ai_results}

Extract all intelligence with citations and return JSON."""


def _print_raw_data(company: str, general: list, ai_results: list):
    """Print raw search results to terminal for transparency."""
    print(f"\n{'─'*60}")
    print(f"  RAW DATA — Web Research for: {company}")
    print(f"{'─'*60}")

    print(f"\n  📰 GENERAL SEARCH RESULTS ({len(general)} found):")
    for i, r in enumerate(general[:6], 1):
        print(f"  [{i}] {r.get('title', 'No title')}")
        print(f"      URL: {r.get('url', '')}")
        print(f"      → {r.get('content', '')[:150].strip()}...")
        print()

    print(f"\n  🤖 AI PRODUCTS & INITIATIVES ({len(ai_results)} found):")
    for i, r in enumerate(ai_results[:6], 1):
        print(f"  [{i}] {r.get('title', 'No title')}")
        print(f"      URL: {r.get('url', '')}")
        print(f"      → {r.get('content', '')[:150].strip()}...")
        print()
    print(f"{'─'*60}\n")


def run_web_research(state: SalesAgentState) -> SalesAgentState:
    company = state.get("target_company", "")
    product = state.get("product_being_sold", "")
    if not company:
        return {**state, "errors": state.get("errors", []) + ["WebResearch: No target_company"]}

    print(f"[WebResearch] Searching for company intelligence + AI initiatives...")

    # ── Gather search results ─────────────────────────────────────────────
    all_general, seen_urls = [], set()
    for results in [
        news_search(company),
        web_search(f"{company} company strategy marketing 2025"),
        web_search(f"{company} challenges pain points {product}"),
    ]:
        for r in results:
            url = r.get("url", "")
            if url not in seen_urls:
                seen_urls.add(url)
                all_general.append(r)

    ai_results = ai_product_search(company)

    # ── Print raw data to terminal ────────────────────────────────────────
    _print_raw_data(company, all_general, ai_results)

    # ── Format for LLM ───────────────────────────────────────────────────
    def fmt(results, limit=8):
        return "\n\n".join([
            f"[{i+1}] TITLE: {r.get('title','')}\n"
            f"     URL: {r.get('url','')}\n"
            f"     CONTENT: {r.get('content','')[:600]}"
            for i, r in enumerate(results[:limit])
        ])

    llm = get_llm(tier="fast", temperature=0.1)
    prompt = ChatPromptTemplate.from_messages([("system", SYSTEM_PROMPT), ("human", USER_PROMPT)])
    chain = prompt | llm | JsonOutputParser()

    try:
        result = invoke_with_retry(chain, {
            "company_name":       company,
            "product_being_sold": product,
            "general_results":    fmt(all_general),
            "ai_results":         fmt(ai_results),
        })

        # ── Build collected_sources entries ───────────────────────────────
        new_sources = []
        for r in (all_general + ai_results):
            if r.get("url"):
                new_sources.append({
                    "agent":      "web_research",
                    "type":       "web_search",
                    "title":      r.get("title", ""),
                    "url":        r.get("url", ""),
                    "snippet":    r.get("content", "")[:300],
                    "confidence": r.get("score", 0.8),
                })

        ai_products = result.get("ai_products_and_initiatives", [])
        print(f"[WebResearch] Found {len(result.get('recent_news', []))} news items, "
              f"{len(ai_products)} AI initiatives, "
              f"{len(result.get('market_trends', []))} trends")

        if ai_products:
            print(f"\n  🤖 AI PRODUCTS IDENTIFIED:")
            for p in ai_products:
                print(f"     • {p.get('product_name','?')} — {p.get('description','')[:100]}")
                if p.get("url"):
                    print(f"       Source: {p.get('url')}")
            print()

        return {
            **state,
            "web_research":       result,
            "collected_sources":  state.get("collected_sources", []) + new_sources,
            "steps_completed":    state.get("steps_completed", []) + ["web_research"],
        }

    except Exception as e:
        print(f"[WebResearch] Error: {e}")
        return {
            **state,
            "web_research": {"error": str(e)},
            "errors": state.get("errors", []) + [f"WebResearch: {str(e)}"],
            "steps_completed": state.get("steps_completed", []) + ["web_research"],
        }
