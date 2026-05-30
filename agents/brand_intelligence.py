"""
Brand Intelligence Agent
- Scrapes company website pages
- Prints raw scraped content to terminal so user can verify real data
- Collects page URLs as citations
"""

from dotenv import load_dotenv
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser

from schemas.state import SalesAgentState
from tools.scraper import scrape_company
from tools.llm_client import get_llm, invoke_with_retry

load_dotenv()

SYSTEM_PROMPT = """You are a brand intelligence analyst for a B2B sales team.
Analyse scraped website content and extract actionable sales intelligence.
Pay close attention to AI products, new features, technology initiatives, and strategic messaging.

Return a JSON object with these exact keys:
- company_summary: 2-3 sentence overview
- core_products: list of main products/services (include recent AI products!)
- recent_ai_products: list of objects {"name", "description", "url"} for any AI features/tools found
- pricing_model: how they charge or null
- strategic_messaging: list of key value propositions from their site
- hiring_signals: list of objects with "role" and "signal"
- growth_indicators: list of growth signals
- tech_stack_clues: list of technologies mentioned
- identified_pain_points: list of pain points visible from their messaging
- sources: list of objects {"page", "url", "key_finding"}

Return ONLY valid JSON. No markdown."""

USER_PROMPT = """Company: {company_name}

Scraped website content:
{scraped_content}

Extract brand intelligence with citations and return JSON."""


def _print_raw_scrape(company: str, scraped: dict):
    """Print what was actually scraped from each page."""
    print(f"\n{'─'*60}")
    print(f"  RAW DATA — Website Scrape for: {company}")
    print(f"{'─'*60}")
    for page_key, data in scraped.items():
        if not data:
            continue
        status = "✓ live" if data.get("success") else "⚠ mock"
        print(f"\n  [{status}] {page_key.upper()} PAGE")
        print(f"  URL: {data.get('url', 'N/A')}")
        if data.get("title"):
            print(f"  Title: {data.get('title')}")
        if data.get("meta_description"):
            print(f"  Meta: {data.get('meta_description')[:120]}")
        headings = data.get("headings", [])
        if headings:
            print(f"  Headings: {' | '.join(headings[:5])}")
        body = data.get("body_text", "")
        if body:
            print(f"  Content preview: {body[:200].strip()}...")
    print(f"\n{'─'*60}\n")


def run_brand_intelligence(state: SalesAgentState) -> SalesAgentState:
    company = state.get("target_company", "")
    if not company:
        return {**state, "errors": state.get("errors", []) + ["BrandIntelligence: No target_company"]}

    print(f"[BrandIntelligence] Scraping company website...")
    scraped = scrape_company(company)

    # ── Print raw scraped data ────────────────────────────────────────────
    _print_raw_scrape(company, scraped)

    # ── Build prompt content + sources ───────────────────────────────────
    content_parts, new_sources = [], []
    for page_key, data in scraped.items():
        if not data:
            continue
        content_parts.append(f"=== {page_key.upper()} PAGE ===")
        content_parts.append(f"URL: {data.get('url', '')}")
        content_parts.append(f"Title: {data.get('title', '')}")
        content_parts.append(f"Description: {data.get('meta_description', '')}")
        content_parts.append(f"Headings: {' | '.join(data.get('headings', []))}")
        content_parts.append(f"Content: {data.get('body_text', '')[:1200]}")
        if data.get("url"):
            new_sources.append({
                "agent":      "brand_intelligence",
                "type":       "website_scrape",
                "title":      f"{company} — {page_key} page",
                "url":        data.get("url", ""),
                "snippet":    data.get("body_text", "")[:250],
                "confidence": 0.95 if data.get("success") else 0.5,
            })

    scraped_content = "\n".join(content_parts)[:5500]

    llm = get_llm(tier="fast", temperature=0.1)
    prompt = ChatPromptTemplate.from_messages([("system", SYSTEM_PROMPT), ("human", USER_PROMPT)])
    chain = prompt | llm | JsonOutputParser()

    try:
        result = invoke_with_retry(chain, {"company_name": company, "scraped_content": scraped_content})

        # Print AI products found
        ai_products = result.get("recent_ai_products", [])
        print(f"[BrandIntelligence] Extracted {len(result.get('core_products', []))} products, "
              f"{len(result.get('hiring_signals', []))} hiring signals, "
              f"{len(ai_products)} AI products")
        if ai_products:
            print(f"\n  🤖 AI PRODUCTS FROM WEBSITE:")
            for p in ai_products:
                print(f"     • {p.get('name','?')} — {p.get('description','')[:100]}")
                if p.get("url"):
                    print(f"       Source: {p.get('url')}")
            print()

        return {
            **state,
            "brand_intelligence": result,
            "collected_sources":  state.get("collected_sources", []) + new_sources,
            "steps_completed":    state.get("steps_completed", []) + ["brand_intelligence"],
        }
    except Exception as e:
        print(f"[BrandIntelligence] Error: {e}")
        return {
            **state,
            "brand_intelligence": {"company_summary": f"Could not analyze {company}", "error": str(e)},
            "errors": state.get("errors", []) + [f"BrandIntelligence: {str(e)}"],
            "steps_completed": state.get("steps_completed", []) + ["brand_intelligence"],
        }
