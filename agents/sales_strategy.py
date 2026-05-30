"""
Sales Strategy Agent — Layer 3 (Reasoning Layer)
Generates the full strategic sales plan using all upstream intelligence.

Outputs:
- Strategic sales plan
- Stakeholder targeting map
- Objection handling guide
- Positioning strategy
- Personalized call preparation notes
"""

import os
import json
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser

from schemas.state import SalesAgentState

load_dotenv()

SYSTEM_PROMPT = """You are a senior enterprise sales strategist with 15 years of experience
closing complex B2B deals. You have access to deep, specific intelligence about a target company.

Generate a comprehensive, actionable sales strategy. Avoid all generic advice.
Every recommendation must reference specific intelligence from the data provided.

Return a JSON object with these exact keys:
- sales_strategy: a detailed strategic narrative (4-6 paragraphs) covering:
    * why NOW is the right time to engage
    * how to position the product for this specific company
    * the account entry strategy
    * deal progression approach
    * risk factors and mitigation
- stakeholder_targeting: list of objects with "role", "why_they_care", "approach", "first_message_angle"
- objection_handling: list of objects with "objection", "counter_argument", "supporting_evidence"
- positioning_strategy: one clear paragraph on how to position vs their current situation
- call_preparation: list of 5 specific, non-generic talking points for the first call
- recommended_entry_point: which stakeholder to reach first and why
- deal_timeline_estimate: realistic timeline estimate with milestones

Return ONLY valid JSON. No markdown, no explanation."""

USER_PROMPT = """Target company: {company}
Product being sold: {product}
Analysis type: {analysis_type}

Normalized company intelligence:
{normalized_context}

Strategic insights:
{strategic_insights}

Opportunity mappings:
{opportunity_mapping}

CRM history (past deals & patterns):
{crm_history}

Competitor landscape:
{competitor_analysis}

Generate the full sales strategy and return JSON."""


def run_sales_strategy(state: SalesAgentState) -> SalesAgentState:
    """LangGraph node: Generate the full strategic sales plan."""
    print("[SalesStrategy] Generating comprehensive sales strategy...")

    company = state.get("target_company", "")
    product = state.get("product_being_sold", "")
    analysis_type = state.get("analysis_type", "cold_outreach")

    def safe_json(key: str, max_len: int = 1500) -> str:
        val = state.get(key, {})
        if not val:
            return "{}"
        try:
            return json.dumps(val, indent=2)[:max_len]
        except Exception:
            return str(val)[:max_len]

    llm = ChatGroq(
        model="llama-3.3-70b-versatile",
        temperature=0.3,
        api_key=os.getenv("GROQ_API_KEY"),
    )

    prompt = ChatPromptTemplate.from_messages([
        ("system", SYSTEM_PROMPT),
        ("human", USER_PROMPT),
    ])
    parser = JsonOutputParser()
    chain = prompt | llm | parser

    try:
        result = chain.invoke({
            "company": company,
            "product": product,
            "analysis_type": analysis_type,
            "normalized_context": safe_json("normalized_context"),
            "strategic_insights": json.dumps(state.get("strategic_insights", [])[:5]),
            "opportunity_mapping": safe_json("opportunity_mapping"),
            "crm_history": safe_json("crm_history"),
            "competitor_analysis": safe_json("competitor_analysis"),
        })

        strategy = result.get("sales_strategy", "")
        stakeholders = result.get("stakeholder_targeting", [])
        print(f"[SalesStrategy] Strategy generated: {len(stakeholders)} stakeholders mapped, "
              f"{len(result.get('objection_handling', []))} objections addressed")

        return {
            **state,
            "sales_strategy": strategy,
            "normalized_context": {
                **state.get("normalized_context", {}),
                "stakeholder_targeting": stakeholders,
                "objection_handling": result.get("objection_handling", []),
                "positioning_strategy": result.get("positioning_strategy", ""),
                "call_preparation": result.get("call_preparation", []),
                "recommended_entry_point": result.get("recommended_entry_point", ""),
                "deal_timeline_estimate": result.get("deal_timeline_estimate", ""),
            },
            "steps_completed": state.get("steps_completed", []) + ["sales_strategy"],
        }

    except Exception as e:
        print(f"[SalesStrategy] Error: {e}")
        return {
            **state,
            "sales_strategy": f"Sales strategy generation failed: {str(e)}",
            "errors": state.get("errors", []) + [f"SalesStrategy: {str(e)}"],
            "steps_completed": state.get("steps_completed", []) + ["sales_strategy"],
        }
