"""
CRM Retrieval Agent — loads call history from sales_calls.csv and synthesizes it.
"""

import json
from dotenv import load_dotenv
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser

from schemas.state import SalesAgentState
from tools.crm_connector import get_full_crm_context
from tools.llm_client import get_llm, invoke_with_retry

load_dotenv()

SYSTEM_PROMPT = """You are a CRM analyst for a B2B sales team.
You are given raw CRM data including sales call history, deal stages, objections, and outcomes.
Synthesize this into actionable sales intelligence.

The data uses "call_history" (not "deals") — each entry is a sales call record with:
call_date, deal_stage, deal_outcome, sentiment, key_pain_points, main_objections,
budget_status, competitors_mentioned, deal_score, buyer_intent_score, urgency_level.

Return a JSON object with these exact keys:
- past_deals: list of objects summarizing each call/deal with:
    "deal_name", "outcome", "deal_stage", "deal_score", "buyer_intent_score",
    "key_objections" (list), "winning_factors" (list), "contact_name", "urgency"
- common_objections: list of most common objections raised
- successful_talking_points: list of talking points that worked in positive calls
- average_deal_cycle: estimated timeline string or null
- relationship_notes: paragraph summarizing history and relationship context
- stakeholders_identified: list of known stakeholder names/titles
- confidence: float 0.0-1.0

Return ONLY valid JSON. No markdown."""

USER_PROMPT = """Target company: {company_name}

CRM data (sales call history):
{crm_data}

Synthesize the CRM history and return JSON."""


def run_crm_retrieval(state: SalesAgentState) -> SalesAgentState:
    company = state.get("target_company", "")
    if not company:
        return {**state, "errors": state.get("errors", []) + ["CRMRetrieval: No target_company"]}

    print(f"[CRMRetrieval] Loading CRM history...")
    crm_context = get_full_crm_context(company)

    has_history = crm_context.get("has_direct_history", False)
    call_count = len(crm_context.get("call_history", []))
    print(f"[CRMRetrieval] Direct history: {has_history} | {call_count} calls found")

    crm_data_str = json.dumps(crm_context, indent=2)[:5000]

    llm = get_llm(tier="fast", temperature=0)
    prompt = ChatPromptTemplate.from_messages([("system", SYSTEM_PROMPT), ("human", USER_PROMPT)])
    chain = prompt | llm | JsonOutputParser()

    try:
        result = invoke_with_retry(chain, {"company_name": company, "crm_data": crm_data_str})
        print(f"[CRMRetrieval] Synthesized {len(result.get('past_deals', []))} deals, "
              f"{len(result.get('common_objections', []))} objections")
        return {**state, "crm_history": result,
                "steps_completed": state.get("steps_completed", []) + ["crm_retrieval"]}
    except Exception as e:
        print(f"[CRMRetrieval] Error: {e}")
        return {**state, "crm_history": {"relationship_notes": "No CRM history available", "error": str(e)},
                "errors": state.get("errors", []) + [f"CRMRetrieval: {str(e)}"],
                "steps_completed": state.get("steps_completed", []) + ["crm_retrieval"]}
