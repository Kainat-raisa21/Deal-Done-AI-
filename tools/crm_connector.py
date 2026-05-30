"""
CRM Connector
Primary source: data/sales_calls.csv (dummy sales call dataset)
Fallback:       data/mock_crm.json (aggregate insights)

Designed to be swapped for HubSpot/Salesforce in production.
"""

import csv
import json
from typing import Dict, Any, List, Optional
from pathlib import Path

DATA_DIR = Path(__file__).parent.parent / "data"
CALLS_CSV = DATA_DIR / "sales_calls.csv"
CRM_JSON  = DATA_DIR / "mock_crm.json"


# ── CSV Loader ──────────────────────────────────────────────────────────────

def load_sales_calls() -> List[Dict[str, Any]]:
    """Load all rows from sales_calls.csv as a list of dicts."""
    if not CALLS_CSV.exists():
        return []
    with open(CALLS_CSV, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = []
        for row in reader:
            # Cast numeric fields
            for field in ("call_duration_minutes", "deal_score", "buyer_intent_score", "competitor_threat_score"):
                if row.get(field):
                    try:
                        row[field] = int(row[field])
                    except ValueError:
                        pass
            rows.append(row)
    return rows


def _fuzzy_match(name_a: str, name_b: str) -> bool:
    """Case-insensitive substring match in either direction."""
    a, b = name_a.lower().strip(), name_b.lower().strip()
    return a in b or b in a


# ── Public API ──────────────────────────────────────────────────────────────

def get_calls_for_company(company_name: str) -> List[Dict[str, Any]]:
    """Return all sales calls for a specific company (fuzzy name match)."""
    return [
        row for row in load_sales_calls()
        if _fuzzy_match(company_name, row.get("company_name", ""))
    ]


def get_similar_calls(
    industry: str = "",
    deal_outcome: str = "",
    exclude_company: str = "",
    limit: int = 5,
) -> List[Dict[str, Any]]:
    """
    Return calls from similar companies when there is no direct match.
    Filters by industry or outcome; excludes the target company itself.
    """
    all_calls = load_sales_calls()
    results = []
    for row in all_calls:
        if exclude_company and _fuzzy_match(exclude_company, row.get("company_name", "")):
            continue
        if industry and industry.lower() not in row.get("industry", "").lower():
            continue
        if deal_outcome and deal_outcome.lower() not in row.get("deal_outcome", "").lower():
            continue
        results.append(row)
    return results[:limit]


def get_aggregate_insights() -> Dict[str, Any]:
    """Compute aggregate insights from all CSV calls + JSON fallback."""
    calls = load_sales_calls()

    if not calls:
        # Fall back to JSON
        if CRM_JSON.exists():
            with open(CRM_JSON) as f:
                return json.load(f).get("aggregate_insights", {})
        return {}

    # Tally outcomes
    outcomes: Dict[str, int] = {}
    all_objections: List[str] = []
    all_pain_points: List[str] = []
    won_calls: List[Dict] = []
    durations: List[int] = []
    deal_scores: List[int] = []
    competitor_counts: Dict[str, int] = {}

    for row in calls:
        outcome = row.get("deal_outcome", "Unknown")
        outcomes[outcome] = outcomes.get(outcome, 0) + 1

        # Split semi-colon separated fields
        for obj in row.get("main_objections", "").split(";"):
            obj = obj.strip()
            if obj:
                all_objections.append(obj)

        for pp in row.get("key_pain_points", "").split(";"):
            pp = pp.strip()
            if pp:
                all_pain_points.append(pp)

        if row.get("deal_outcome") in ("Won", "Advanced", "High Probability"):
            won_calls.append(row)

        try:
            durations.append(int(row.get("call_duration_minutes", 0)))
        except (ValueError, TypeError):
            pass

        try:
            ds = int(row.get("deal_score", 0))
            if ds:
                deal_scores.append(ds)
        except (ValueError, TypeError):
            pass

        for comp in row.get("competitors_mentioned", "").split(";"):
            comp = comp.strip()
            if comp:
                competitor_counts[comp] = competitor_counts.get(comp, 0) + 1

    total = len(calls)
    closed_won = outcomes.get("Won", 0)
    win_rate = f"{round(closed_won / total * 100)}%" if total else "N/A"
    avg_duration = f"{round(sum(durations)/len(durations))} min" if durations else "N/A"
    avg_deal_score = round(sum(deal_scores)/len(deal_scores)) if deal_scores else 0

    # Deduplicate + rank objections / pain points
    from collections import Counter
    top_objections = [obj for obj, _ in Counter(all_objections).most_common(5)]
    top_pain_points = [pp for pp, _ in Counter(all_pain_points).most_common(5)]
    top_competitors = [c for c, _ in Counter(competitor_counts).most_common(5)]

    return {
        "total_calls": total,
        "outcome_breakdown": outcomes,
        "win_rate": win_rate,
        "average_call_duration": avg_duration,
        "average_deal_score": avg_deal_score,
        "top_objections": top_objections,
        "top_pain_points": top_pain_points,
        "most_common_competitors": top_competitors,
        "high_value_deal_signals": [
            "Budget approved + Positive sentiment → 85%+ close rate",
            "Technical Evaluation stage → avg 67 min calls",
            "Executive Review stage → highest buyer intent scores",
        ],
        "best_performing_verticals": _get_best_verticals(calls),
        "hardest_objection_categories": _get_objection_categories(calls),
    }


def _get_best_verticals(calls: List[Dict]) -> List[str]:
    """Return industries with most advanced/won deals."""
    from collections import defaultdict, Counter
    industry_wins: defaultdict = defaultdict(int)
    for row in calls:
        if row.get("deal_outcome") in ("Advanced", "High Probability", "Won"):
            industry_wins[row.get("industry", "Unknown")] += 1
    return [ind for ind, _ in Counter(industry_wins).most_common(3)]


def _get_objection_categories(calls: List[Dict]) -> List[str]:
    """Return most common objection categories."""
    from collections import Counter
    cats = [
        row.get("objection_categories", "").strip()
        for row in calls
        if row.get("objection_categories", "").strip()
    ]
    return [c for c, _ in Counter(cats).most_common(5)]


def get_full_crm_context(company_name: str) -> Dict[str, Any]:
    """
    Return the complete CRM context for a company:
    - Direct calls (exact/fuzzy company name match)
    - Similar calls (same industry, if no direct match)
    - Aggregate insights across all calls
    """
    direct_calls = get_calls_for_company(company_name)

    # Infer industry from direct calls for similar-call lookup
    industry = direct_calls[0].get("industry", "") if direct_calls else ""
    similar_calls = (
        get_similar_calls(industry=industry, exclude_company=company_name, limit=3)
        if not direct_calls
        else []
    )

    aggregate = get_aggregate_insights()

    # Build a structured summary of direct call history
    call_summaries = []
    for call in direct_calls:
        call_summaries.append({
            "call_id": call.get("call_id"),
            "call_date": call.get("call_date"),
            "deal_stage": call.get("deal_stage"),
            "deal_outcome": call.get("deal_outcome"),
            "sentiment": call.get("sentiment"),
            "participants": call.get("participants"),
            "duration_minutes": call.get("call_duration_minutes"),
            "key_pain_points": [p.strip() for p in call.get("key_pain_points", "").split(";") if p.strip()],
            "main_objections": [o.strip() for o in call.get("main_objections", "").split(";") if o.strip()],
            "objection_category": call.get("objection_categories", ""),
            "budget_status": call.get("budget_status"),
            "next_step": call.get("next_step"),
            "competitors_mentioned": [c.strip() for c in call.get("competitors_mentioned", "").split(";") if c.strip()],
            "deal_score": call.get("deal_score"),
            "buyer_intent_score": call.get("buyer_intent_score"),
            "urgency_level": call.get("urgency_level"),
            "call_summary": call.get("call_summary"),
            "action_items": call.get("action_items"),
        })

    return {
        "company": company_name,
        "has_direct_history": len(direct_calls) > 0,
        "call_history": call_summaries,
        "similar_company_calls": [
            {
                "company": c.get("company_name"),
                "industry": c.get("industry"),
                "outcome": c.get("deal_outcome"),
                "pain_points": c.get("key_pain_points"),
                "objections": c.get("main_objections"),
            }
            for c in similar_calls
        ],
        "aggregate_insights": aggregate,
    }
