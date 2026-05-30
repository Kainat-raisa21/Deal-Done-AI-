"""Query Understanding Agent — parses user query into structured sales intent."""

import os
import json
from dotenv import load_dotenv
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser

from schemas.state import SalesAgentState
from schemas.outputs import QueryUnderstandingOutput
from tools.llm_client import get_llm, invoke_with_retry

load_dotenv()

SYSTEM_PROMPT = """You are a sales intelligence assistant. Parse the user's sales query
and extract structured information about their intent.

Return ONLY a valid JSON object with these exact keys:
- target_company: the company they want to research/sell to
- product_being_sold: what product or service they are selling
- analysis_type: one of: cold_outreach | renewal | upsell | competitive_displacement | general_research
- required_research: list of research areas needed (e.g. company_marketing, pain_points, decision_makers, competitor_analysis, previous_sales_history)
- missing_information: list of anything unclear or missing from the query
- query_complexity: "low" | "medium" | "high"
- confidence: float 0.0-1.0

No markdown, no explanation."""

USER_PROMPT = "User query: {user_query}\n\nExtract the sales intent and return JSON."


def run_query_understanding(state: SalesAgentState) -> SalesAgentState:
    print("[QueryUnderstanding] Parsing user query...")
    user_query = state.get("user_query", "")
    if not user_query:
        return {**state, "errors": state.get("errors", []) + ["QueryUnderstanding: No user_query provided"],
                "steps_completed": state.get("steps_completed", []) + ["query_understanding"]}

    llm = get_llm(tier="fast", temperature=0)
    prompt = ChatPromptTemplate.from_messages([("system", SYSTEM_PROMPT), ("human", USER_PROMPT)])
    chain = prompt | llm | JsonOutputParser()

    try:
        result = invoke_with_retry(chain, {"user_query": user_query})
        print(f"[QueryUnderstanding] Target: {result.get('target_company')} | "
              f"Type: {result.get('analysis_type')} | Complexity: {result.get('query_complexity')}")
        return {
            **state,
            "target_company":    result.get("target_company", ""),
            "product_being_sold": result.get("product_being_sold", ""),
            "analysis_type":     result.get("analysis_type", "cold_outreach"),
            "required_research": result.get("required_research", []),
            "missing_information": result.get("missing_information", []),
            "query_complexity":  result.get("query_complexity", "high"),
            "steps_completed":   state.get("steps_completed", []) + ["query_understanding"],
        }
    except Exception as e:
        print(f"[QueryUnderstanding] Error: {e} — using heuristic fallback")
        words = user_query.split()
        fallback = next((w for w in words if w[0].isupper() and len(w) > 2), "Unknown")
        return {
            **state,
            "target_company": fallback,
            "product_being_sold": "our product",
            "analysis_type": "cold_outreach",
            "required_research": ["company_marketing", "pain_points", "competitor_analysis"],
            "query_complexity": "high",
            "errors": state.get("errors", []) + [f"QueryUnderstanding: {str(e)}"],
            "steps_completed": state.get("steps_completed", []) + ["query_understanding"],
        }
