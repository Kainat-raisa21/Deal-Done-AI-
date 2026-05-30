"""Competitor Analysis Agent."""

from dotenv import load_dotenv
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser

from schemas.state import SalesAgentState
from tools.search import competitor_search, web_search
from tools.llm_client import get_llm, invoke_with_retry

load_dotenv()

SYSTEM_PROMPT = """You are a competitive intelligence analyst for a B2B sales team.
Analyse search results about a company's competitive landscape.

Return a JSON object with these exact keys:
- identified_competitors: list of competitor names
- competitor_strengths: list of strengths of the main competitors
- competitor_weaknesses: list of weaknesses we can exploit
- positioning_opportunities: list of gaps or opportunities for our product
- pricing_signals: list of any pricing intelligence found
- main_competitors: list of objects with "name", "strengths" (list), "weaknesses" (list), "our_differentiation"
- market_positioning: one sentence on how the target company positions itself
- white_space_opportunities: list of unmet needs we can address
- confidence: float 0.0-1.0

Return ONLY valid JSON. No markdown."""

USER_PROMPT = """Target company: {company_name}
Product we're selling: {product_being_sold}

Search results:
{search_results}

Extract competitive intelligence and return JSON."""


def _print_raw_competitor(company: str, results: list):
    """Print raw competitor search results to terminal."""
    print(f"\n{'─'*60}")
    print(f"  RAW DATA — Competitor Research for: {company}")
    print(f"{'─'*60}")
    print(f"  ({len(results)} results found)")
    for i, r in enumerate(results[:8], 1):
        print(f"\n  [{i}] {r.get('title', 'No title')}")
        print(f"       URL: {r.get('url', '')}")
        print(f"       → {r.get('content', '')[:150].strip()}...")
    print(f"\n{'─'*60}\n")


def run_competitor_analysis(state: SalesAgentState) -> SalesAgentState:
    company = state.get("target_company", "")
    product = state.get("product_being_sold", "")
    if not company:
        return {**state, "errors": state.get("errors", []) + ["CompetitorAnalysis: No target_company"]}

    print(f"[CompetitorAnalysis] Analyzing competitive landscape...")

    all_results, seen_urls = [], set()
    for results in [
        competitor_search(company),
        web_search(f"{company} competitors alternatives 2025"),
        web_search(f"best alternatives to {company} {product}"),
    ]:
        for r in results:
            url = r.get("url", "")
            if url not in seen_urls:
                seen_urls.add(url)
                all_results.append(r)

    # ── Print raw data ────────────────────────────────────────────────────
    _print_raw_competitor(company, all_results)

    formatted = "\n\n".join([
        f"[{i+1}] TITLE: {r.get('title','')}\n"
        f"     URL: {r.get('url','')}\n"
        f"     CONTENT: {r.get('content','')[:400]}"
        for i, r in enumerate(all_results[:8])
    ])

    llm = get_llm(tier="fast", temperature=0.1)
    prompt = ChatPromptTemplate.from_messages([("system", SYSTEM_PROMPT), ("human", USER_PROMPT)])
    chain = prompt | llm | JsonOutputParser()

    # ── Build sources ─────────────────────────────────────────────────────
    new_sources = [
        {
            "agent":      "competitor_analysis",
            "type":       "web_search",
            "title":      r.get("title", ""),
            "url":        r.get("url", ""),
            "snippet":    r.get("content", "")[:250],
            "confidence": r.get("score", 0.75),
        }
        for r in all_results if r.get("url")
    ]

    try:
        result = invoke_with_retry(chain, {
            "company_name":      company,
            "product_being_sold": product,
            "search_results":    formatted,
        })

        competitors = result.get("identified_competitors", [])
        print(f"[CompetitorAnalysis] Found {len(competitors)} competitors, "
              f"{len(result.get('positioning_opportunities', []))} opportunities")
        if competitors:
            print(f"  Competitors: {', '.join(competitors[:6])}")

        return {
            **state,
            "competitor_analysis": result,
            "collected_sources":   state.get("collected_sources", []) + new_sources,
            "steps_completed":     state.get("steps_completed", []) + ["competitor_analysis"],
        }
    except Exception as e:
        print(f"[CompetitorAnalysis] Error: {e}")
        return {
            **state,
            "competitor_analysis": {"error": str(e)},
            "collected_sources":   state.get("collected_sources", []) + new_sources,
            "errors":              state.get("errors", []) + [f"CompetitorAnalysis: {str(e)}"],
            "steps_completed":     state.get("steps_completed", []) + ["competitor_analysis"],
        }
