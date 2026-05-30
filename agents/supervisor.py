"""
Supervisor Agent — Layer 1 (Control Layer)
The orchestration and quality-control brain of the system.

Responsibilities:
1. Output Validation — evaluates completeness, confidence, relevance
2. Gap Detection — identifies missing intelligence
3. Confidence Scoring — assigns per-domain quality scores
4. Data Synthesis — normalizes all agent outputs into unified intelligence
5. Retry Decision — decides whether to re-trigger agents or proceed

This agent does NOT scrape websites, search the web, or retrieve CRM data.
It coordinates, validates, synthesizes, and manages retries.
"""

import os
import json
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser

from schemas.state import SalesAgentState

load_dotenv()

# ── Validation Prompt ───────────────────────────────────────────────────────

VALIDATION_SYSTEM = """You are a GTM Intelligence Supervisor — the quality control layer of an
autonomous sales intelligence system.

Your job is to evaluate the research collected by specialized agents and determine if it's
sufficient to generate high-quality, non-generic sales intelligence.

Evaluate each agent's output for:
- completeness (did it answer its research objectives?)
- confidence (is the data specific and evidence-based, not vague?)
- relevance (does it connect to the sales opportunity?)
- evidence quality (are there concrete signals, not generic statements?)

A "weak" output example: "No major marketing challenges identified."
A "strong" output example: "Zoom is hiring lifecycle marketing specialists and their job posts
mention challenges with enterprise personalization at scale."

Return a JSON object with these exact keys:
- agent_scores: object mapping agent names to confidence scores (0.0-1.0)
  Keys: brand_intelligence | web_research | linkedin_intelligence | crm_history | competitor_analysis
- overall_confidence: float 0.0-1.0 (weighted average)
- gaps_detected: list of specific missing intelligence items
- weak_agents: list of agent names that produced insufficient output
- research_quality: "sufficient" | "partial" | "insufficient"
- supervisor_notes: brief assessment of overall research quality
- proceed_to_reasoning: boolean — true if quality is sufficient, false if retry needed

Return ONLY valid JSON. No markdown, no explanation."""

VALIDATION_USER = """Target company: {company}
Product: {product}
Research objectives: {objectives}
Minimum confidence threshold: {threshold}

Agent outputs:

=== BRAND INTELLIGENCE ===
{brand_intelligence}

=== WEB RESEARCH ===
{web_research}

=== LINKEDIN INTELLIGENCE ===
{linkedin_intelligence}

=== CRM HISTORY ===
{crm_history}

=== COMPETITOR ANALYSIS ===
{competitor_analysis}

Evaluate quality and return JSON."""

# ── Synthesis Prompt ────────────────────────────────────────────────────────

SYNTHESIS_SYSTEM = """You are synthesizing multiple intelligence sources into a unified
company intelligence profile.

Combine and deduplicate intelligence from all agent outputs.
Resolve contradictions by prioritizing higher-confidence sources.
Extract the most actionable intelligence for sales.

Return a JSON object with these exact keys:
- unified_company_profile: comprehensive dict with company summary, products, strategy, signals
- aggregated_pain_points: list of specific, evidence-backed pain points
- strategic_signals: list of strategic signals that create sales opportunities
- market_positioning: brief description of company's market position
- confidence_summary: object mapping intelligence domain to confidence level

Return ONLY valid JSON. No markdown, no explanation."""

SYNTHESIS_USER = """Company: {company}
Product being sold: {product}

All intelligence:
Brand: {brand}
Web: {web}
LinkedIn: {linkedin}
CRM: {crm}
Competitors: {competitors}

Synthesize into unified intelligence and return JSON."""


def run_supervisor_validation(state: SalesAgentState) -> SalesAgentState:
    """
    LangGraph node: Validate research quality and detect gaps.
    Sets research_quality to 'sufficient' | 'partial' | 'insufficient'.
    """
    print("[Supervisor] Validating research quality...")

    company = state.get("target_company", "")
    product = state.get("product_being_sold", "")
    objectives = state.get("research_objectives", [])
    threshold = state.get("task_plan", {}).get("minimum_confidence_threshold", 0.75)

    def safe_json(key: str) -> str:
        val = state.get(key, {})
        if not val:
            return "{}"
        try:
            return json.dumps(val, indent=2)[:1500]
        except Exception:
            return str(val)[:1500]

    llm = ChatGroq(
        model="llama-3.3-70b-versatile",
        temperature=0,
        api_key=os.getenv("GROQ_API_KEY"),
    )

    prompt = ChatPromptTemplate.from_messages([
        ("system", VALIDATION_SYSTEM),
        ("human", VALIDATION_USER),
    ])
    parser = JsonOutputParser()
    chain = prompt | llm | parser

    try:
        result = chain.invoke({
            "company": company,
            "product": product,
            "objectives": json.dumps(objectives),
            "threshold": threshold,
            "brand_intelligence": safe_json("brand_intelligence"),
            "web_research": safe_json("web_research"),
            "linkedin_intelligence": safe_json("linkedin_intelligence"),
            "crm_history": safe_json("crm_history"),
            "competitor_analysis": safe_json("competitor_analysis"),
        })

        quality = result.get("research_quality", "partial")
        overall_conf = result.get("overall_confidence", 0.7)
        gaps = result.get("gaps_detected", [])
        weak = result.get("weak_agents", [])

        print(f"[Supervisor] Quality: {quality} | Confidence: {overall_conf:.2f} | "
              f"Gaps: {len(gaps)} | Weak agents: {weak}")

        return {
            **state,
            "supervisor_review": result,
            "confidence_scores": result.get("agent_scores", {}),
            "gaps_detected": gaps,
            "research_quality": quality,
            "steps_completed": state.get("steps_completed", []) + ["supervisor_validation"],
        }

    except Exception as e:
        print(f"[Supervisor] Validation error: {e} — defaulting to sufficient")
        return {
            **state,
            "supervisor_review": {"supervisor_notes": f"Validation error: {e}"},
            "confidence_scores": {},
            "gaps_detected": [],
            "research_quality": "sufficient",  # Don't block on error
            "errors": state.get("errors", []) + [f"Supervisor: {str(e)}"],
            "steps_completed": state.get("steps_completed", []) + ["supervisor_validation"],
        }


def run_supervisor_synthesis(state: SalesAgentState) -> SalesAgentState:
    """
    LangGraph node: Synthesize all agent outputs into unified intelligence.
    Called after validation passes (or max retries reached).
    """
    print("[Supervisor] Synthesizing unified intelligence...")

    company = state.get("target_company", "")
    product = state.get("product_being_sold", "")

    def safe_json(key: str) -> str:
        val = state.get(key, {})
        try:
            return json.dumps(val, indent=2)[:1500]
        except Exception:
            return str(val)[:1500]

    llm = ChatGroq(
        model="llama-3.3-70b-versatile",
        temperature=0.1,
        api_key=os.getenv("GROQ_API_KEY"),
    )

    prompt = ChatPromptTemplate.from_messages([
        ("system", SYNTHESIS_SYSTEM),
        ("human", SYNTHESIS_USER),
    ])
    parser = JsonOutputParser()
    chain = prompt | llm | parser

    try:
        result = chain.invoke({
            "company": company,
            "product": product,
            "brand": safe_json("brand_intelligence"),
            "web": safe_json("web_research"),
            "linkedin": safe_json("linkedin_intelligence"),
            "crm": safe_json("crm_history"),
            "competitors": safe_json("competitor_analysis"),
        })

        print(f"[Supervisor] Synthesis complete: "
              f"{len(result.get('aggregated_pain_points', []))} pain points, "
              f"{len(result.get('strategic_signals', []))} signals")

        return {
            **state,
            "normalized_context": result,
            "steps_completed": state.get("steps_completed", []) + ["supervisor_synthesis"],
        }

    except Exception as e:
        print(f"[Supervisor] Synthesis error: {e}")
        return {
            **state,
            "normalized_context": {
                "unified_company_profile": {"company": company},
                "aggregated_pain_points": [],
                "strategic_signals": [],
            },
            "errors": state.get("errors", []) + [f"SupervisorSynthesis: {str(e)}"],
            "steps_completed": state.get("steps_completed", []) + ["supervisor_synthesis"],
        }


def should_retry_research(state: SalesAgentState) -> str:
    """
    LangGraph conditional edge: Decide whether to retry research or proceed.
    Returns: "retry" | "proceed"
    """
    quality = state.get("research_quality", "sufficient")
    retry_count = state.get("retry_count", 0)
    max_retries = state.get("max_retries", 2)

    if quality == "sufficient":
        print(f"[Supervisor] Research sufficient — proceeding to reasoning")
        return "proceed"

    if retry_count >= max_retries:
        print(f"[Supervisor] Max retries ({max_retries}) reached — proceeding with partial data")
        return "proceed"

    print(f"[Supervisor] Research {quality} — triggering retry #{retry_count + 1}")
    return "retry"


def increment_retry_count(state: SalesAgentState) -> SalesAgentState:
    """LangGraph node: Increment retry counter before re-running research."""
    current = state.get("retry_count", 0)
    gaps = state.get("gaps_detected", [])
    print(f"[Supervisor] Retry #{current + 1} — addressing gaps: {gaps[:3]}")
    return {
        **state,
        "retry_count": current + 1,
        "steps_completed": state.get("steps_completed", []) + [f"retry_{current + 1}"],
    }
