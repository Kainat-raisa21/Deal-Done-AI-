"""Strategic Reasoning Agent — synthesizes all intelligence into strategy."""

import json
from dotenv import load_dotenv
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser

from schemas.state import SalesAgentState
from tools.llm_client import get_llm, invoke_with_retry

load_dotenv()

SYSTEM_PROMPT = """You are a senior B2B sales strategist with 15 years of enterprise experience.
Synthesize multi-source intelligence into a clear, evidence-backed sales strategy.
Avoid generic advice — every recommendation must reference specific data provided.

Return a JSON object with these exact keys:
- strategic_insights: list of specific insights (e.g. "Zoom struggles with enterprise personalization at scale")
- pain_points: list of specific, evidence-backed pain points
- identified_opportunities: list of concrete sales opportunities
- high_priority_pain_points: list of the top 3 most urgent pain points
- recommended_sales_angles: list of positioning angles
- sales_strategy: detailed narrative (4-5 paragraphs) covering timing, positioning, entry strategy, deal progression, risk factors

Return ONLY valid JSON. No markdown."""

USER_PROMPT = """Company: {company_name} | Product: {product_being_sold} | Type: {analysis_type}

Brand Intelligence: {brand_intelligence}
Web Research: {web_research}
LinkedIn: {linkedin_intelligence}
CRM History: {crm_history}
Competitors: {competitor_analysis}
Normalized Context: {normalized_context}

Synthesize and return JSON."""


def run_strategy_reasoning(state: SalesAgentState) -> SalesAgentState:
    print("[StrategyReasoning] Synthesizing intelligence into strategy...")

    def s(key, n=1800):
        v = state.get(key, {})
        try: return json.dumps(v)[:n]
        except: return str(v)[:n]

    llm = get_llm(tier="large", temperature=0.3)
    prompt = ChatPromptTemplate.from_messages([("system", SYSTEM_PROMPT), ("human", USER_PROMPT)])
    chain = prompt | llm | JsonOutputParser()

    try:
        result = invoke_with_retry(chain, {
            "company_name":       state.get("target_company", ""),
            "product_being_sold": state.get("product_being_sold", ""),
            "analysis_type":      state.get("analysis_type", "cold_outreach"),
            "brand_intelligence": s("brand_intelligence"),
            "web_research":       s("web_research"),
            "linkedin_intelligence": s("linkedin_intelligence"),
            "crm_history":        s("crm_history"),
            "competitor_analysis":s("competitor_analysis"),
            "normalized_context": s("normalized_context"),
        })
        print(f"[StrategyReasoning] Identified {len(result.get('pain_points', []))} pain points, "
              f"{len(result.get('identified_opportunities', []))} opportunities")
        return {
            **state,
            "strategic_insights": result.get("strategic_insights", []),
            "pain_points":        result.get("pain_points", []),
            "opportunities":      result.get("identified_opportunities", []),
            "sales_strategy":     result.get("sales_strategy", ""),
            "normalized_context": {**state.get("normalized_context", {}), **result},
            "steps_completed":    state.get("steps_completed", []) + ["strategy_reasoning"],
        }
    except Exception as e:
        print(f"[StrategyReasoning] Error: {e}")
        return {**state, "pain_points": [], "opportunities": [],
                "sales_strategy": f"Strategy error: {str(e)}",
                "errors": state.get("errors", []) + [f"StrategyReasoning: {str(e)}"],
                "steps_completed": state.get("steps_completed", []) + ["strategy_reasoning"]}
