"""
LangGraph State Definition — Autonomous GTM Intelligence Operating System
Supports the full hierarchical supervisor/orchestrator pattern.
"""

from typing import Optional, List, Dict, Any
from typing_extensions import TypedDict


class SalesAgentState(TypedDict, total=False):

    # ── Layer 1: Input ──────────────────────────────────────────────────────
    user_query: str
    target_company: str
    product_being_sold: str
    analysis_type: str                     # cold_outreach | renewal | upsell | competitive_displacement
    required_research: List[str]           # From query understanding
    missing_information: List[str]         # From query understanding
    query_complexity: str                  # low | medium | high

    # ── Layer 1: Task Plan (Task Planning Agent) ────────────────────────────
    task_plan: Dict[str, Any]              # Execution plan with agent tasks + priorities
    research_objectives: List[str]         # What we need to find out
    execution_strategy: str               # parallel_research | sequential | hybrid

    # ── Layer 2: Parallel Worker Intelligence ──────────────────────────────
    brand_intelligence: Dict[str, Any]
    web_research: Dict[str, Any]
    linkedin_intelligence: Dict[str, Any]
    crm_history: Dict[str, Any]
    competitor_analysis: Dict[str, Any]

    # ── Layer 1: Supervisor Validation ─────────────────────────────────────
    supervisor_review: Dict[str, Any]      # Quality assessment of collected intelligence
    confidence_scores: Dict[str, float]    # Per-agent confidence scores
    gaps_detected: List[str]               # Missing intelligence identified by supervisor
    research_quality: str                  # sufficient | insufficient | partial
    retry_count: int                       # Number of retry loops completed
    max_retries: int                       # Maximum allowed retries (default 2)

    # ── Layer 3: Reasoning ─────────────────────────────────────────────────
    normalized_context: Dict[str, Any]     # Unified company intelligence profile
    strategic_insights: List[str]          # Key insights from Strategic Reasoning Agent
    pain_points: List[str]
    opportunities: List[str]
    opportunity_mapping: List[Dict]        # pain_point → product_capability → business_impact
    sales_strategy: str                    # Full sales strategy narrative

    # ── Layer 4: Generation ────────────────────────────────────────────────
    cold_email: str
    linkedin_message: str
    call_script: str
    follow_up_sequence: List[str]
    final_report: str

    # ── Sources & Citations ────────────────────────────────────────────────
    collected_sources: List[Dict[str, Any]]  # All raw data sources with snippets + URLs
    # Each entry: {agent, type, title, url, snippet, confidence}

    # ── Meta ───────────────────────────────────────────────────────────────
    errors: List[str]
    steps_completed: List[str]
