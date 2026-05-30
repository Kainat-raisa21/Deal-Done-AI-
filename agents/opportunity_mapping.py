"""
Opportunity Mapping Agent — Layer 3 (Reasoning Layer)
Maps company pain points → our product capabilities → business impact.

Example mapping:
  Pain Point: "Low personalization in enterprise campaigns"
  Product Capability: "AI-driven adaptive segmentation"
  Business Impact: "Improved enterprise conversion rates by 30-40%"
"""

import os
import json
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser

from schemas.state import SalesAgentState

load_dotenv()

SYSTEM_PROMPT = """You are an opportunity mapping specialist for a B2B sales team.
Your job is to create explicit mappings between a target company's pain points
and the seller's product capabilities, with clear business impact statements.

Each mapping should be:
- Specific (reference actual company signals, not generic statements)
- Evidence-backed (cite what you observed in the intelligence)
- Impact-quantified (estimate business impact where possible)

Return a JSON object with key "opportunity_mapping" containing a list of mapping objects.
Each mapping object has:
- pain_point: specific pain point identified (with evidence)
- product_capability: which product feature/capability addresses this
- business_impact: the measurable outcome the buyer can expect
- priority: "critical" | "high" | "medium"
- evidence: specific signal from the research that supports this mapping
- stakeholder: which role in the company cares most about this

Return ONLY valid JSON. No markdown, no explanation."""

USER_PROMPT = """Target company: {company}
Product being sold: {product}

Strategic insights from analysis:
{strategic_insights}

Aggregated pain points:
{pain_points}

Normalized company intelligence:
{normalized_context}

Create the opportunity mapping and return JSON."""


def run_opportunity_mapping(state: SalesAgentState) -> SalesAgentState:
    """LangGraph node: Map company pain points to product capabilities."""
    print("[OpportunityMapping] Mapping pain points to product capabilities...")

    company = state.get("target_company", "")
    product = state.get("product_being_sold", "")
    strategic_insights = state.get("strategic_insights", [])
    pain_points = state.get("pain_points", [])

    normalized = state.get("normalized_context", {})
    try:
        normalized_str = json.dumps(normalized, indent=2)[:2000]
    except Exception:
        normalized_str = str(normalized)[:2000]

    llm = ChatGroq(
        model="llama-3.3-70b-versatile",
        temperature=0.2,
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
            "strategic_insights": json.dumps(strategic_insights[:5]),
            "pain_points": json.dumps(pain_points[:5]),
            "normalized_context": normalized_str,
        })

        mappings = result.get("opportunity_mapping", [])
        print(f"[OpportunityMapping] Created {len(mappings)} opportunity mappings")

        # Also extract opportunities list for downstream agents
        opportunities = [
            f"{m.get('product_capability', '')} → {m.get('business_impact', '')}"
            for m in mappings
        ]

        return {
            **state,
            "opportunity_mapping": mappings,
            "opportunities": opportunities,
            "steps_completed": state.get("steps_completed", []) + ["opportunity_mapping"],
        }

    except Exception as e:
        print(f"[OpportunityMapping] Error: {e}")
        return {
            **state,
            "opportunity_mapping": [],
            "opportunities": [],
            "errors": state.get("errors", []) + [f"OpportunityMapping: {str(e)}"],
            "steps_completed": state.get("steps_completed", []) + ["opportunity_mapping"],
        }
