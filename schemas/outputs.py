"""
Pydantic structured output schemas for each agent.
Every agent returns one of these validated objects.
"""

from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field


# ── Query Understanding ─────────────────────────────────────────────────────

class QueryUnderstandingOutput(BaseModel):
    target_company: str = Field(description="The company being researched")
    product_being_sold: str = Field(description="The product/service being sold")
    analysis_type: str = Field(description="Type of sales motion: cold_outreach | renewal | upsell | competitive_displacement")
    confidence: float = Field(ge=0.0, le=1.0, description="Confidence in the extraction")


# ── Brand Intelligence ──────────────────────────────────────────────────────

class HiringSignal(BaseModel):
    role: str
    signal: str  # e.g. "hiring 5 AI engineers → scaling ML team"

class BrandIntelligenceOutput(BaseModel):
    company_summary: str
    core_products: List[str]
    pricing_model: Optional[str]
    strategic_messaging: List[str]  # Key value props from their site
    hiring_signals: List[HiringSignal]
    growth_indicators: List[str]
    tech_stack_clues: List[str]
    sources: List[str]


# ── Web Research ────────────────────────────────────────────────────────────

class NewsItem(BaseModel):
    headline: str
    summary: str
    relevance: str  # Why this matters for the sale
    url: Optional[str]

class WebResearchOutput(BaseModel):
    recent_news: List[NewsItem]
    marketing_campaigns: List[str]
    industry_trends: List[str]
    public_sentiment: str
    competitive_mentions: List[str]
    sources: List[str]


# ── LinkedIn Intelligence ───────────────────────────────────────────────────

class ExecPost(BaseModel):
    executive: str
    topic: str
    key_insight: str

class LinkedInIntelligenceOutput(BaseModel):
    key_executives: List[str]
    exec_posts_analysis: List[ExecPost]
    company_post_themes: List[str]
    hiring_trends: List[str]
    gtm_focus_signals: List[str]


# ── CRM History ─────────────────────────────────────────────────────────────

class PastDeal(BaseModel):
    deal_name: str
    outcome: str  # won | lost | stalled
    deal_value: Optional[str]
    key_objections: List[str]
    winning_factors: List[str]
    contact_name: Optional[str]

class CRMHistoryOutput(BaseModel):
    past_deals: List[PastDeal]
    common_objections: List[str]
    successful_talking_points: List[str]
    average_deal_cycle: Optional[str]
    relationship_notes: str


# ── Competitor Analysis ─────────────────────────────────────────────────────

class Competitor(BaseModel):
    name: str
    strengths: List[str]
    weaknesses: List[str]
    our_differentiation: str

class CompetitorAnalysisOutput(BaseModel):
    main_competitors: List[Competitor]
    market_positioning: str
    white_space_opportunities: List[str]


# ── Strategic Reasoning ─────────────────────────────────────────────────────

class StrategicReasoningOutput(BaseModel):
    pain_points: List[str]
    opportunities: List[str]
    recommended_positioning: str
    stakeholder_map: Dict[str, str]  # role → why they care
    objection_handling: Dict[str, str]  # objection → counter
    sales_strategy: str


# ── Outreach Generation ─────────────────────────────────────────────────────

class OutreachOutput(BaseModel):
    cold_email: str
    linkedin_message: str
    call_opening_script: str
    follow_up_sequence: List[str]
    key_talking_points: List[str]


# ── Final Report ────────────────────────────────────────────────────────────

class FinalReportOutput(BaseModel):
    executive_summary: str
    company_overview: str
    intelligence_highlights: List[str]
    sales_strategy: str
    outreach_materials: OutreachOutput
    recommended_next_steps: List[str]
