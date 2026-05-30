"""
Outreach Generation Agent
The final creative layer. Uses the sales strategy to generate:
- Personalized cold email
- LinkedIn connection message
- Call opening script
- Follow-up sequence (3 emails)
- Final sales intelligence report with inline citations
"""

import os
import json
from collections import defaultdict
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser

from schemas.state import SalesAgentState
from tools.llm_client import invoke_with_retry

load_dotenv()

SYSTEM_PROMPT = """You are a world-class B2B sales copywriter — think of the best cold email you've ever replied to. That's the bar.

Your job is to write outreach that feels like it came from a smart, curious human who actually did their homework — not a sales robot copy-pasting a template.

TONE RULES (non-negotiable):
- Write like a real person talking to another real person. Conversational, warm, a little witty.
- Open with a genuine observation or a lightly unexpected hook — NOT "I noticed you're in [industry]..."
- Avoid all buzzwords: "synergy", "leverage", "circle back", "touch base", "reach out", "hope this finds you well", "game-changing", "revolutionary"
- No flattery. Nobody believes "I love what you're doing at [Company]." Skip it.
- Short sentences beat long ones. White space is your friend.
- One idea per message. One CTA per email. Don't stuff it.

COLD EMAIL rules:
- Subject line: 4–7 words max, curiosity-driven or benefit-led, no exclamation marks
- Body: max 120 words. First line is the hook — make it about THEM, not you.
- Reference ONE specific and real detail from the intelligence (a product they launched, a recent move, a pain that matches what you sell)
- CTA: low-friction ask — "worth a 15-min chat?" or "open to a quick look?" — not "I'd love to schedule a call at your earliest convenience"
- Sign off naturally: "Cheers," / "Best," / "Talk soon," — nothing formal

LINKEDIN MESSAGE rules:
- Max 280 characters (shorter is better — they read it on mobile)
- Start with the most interesting or specific thing you know about them
- Sound like you're messaging a professional acquaintance, not pitching a stranger
- End with a soft question or a reason to respond — never "Let me know if you're interested"

CALL SCRIPT rules:
- First 5 seconds: say your name + one sentence on why this specific person, not just their company
- Next 10 seconds: lead with the insight/problem, not your product
- Close the opening with an open question that makes them want to talk

FOLLOW-UP rules:
- Day 3: different angle, new piece of value (stat, insight, customer story)
- Day 7: shorter, lighter, a little self-aware about following up
- Day 14: the "breakup" — graceful, leaves the door open, no guilt-tripping

Return a JSON object with these exact keys:
- cold_email: full email as a string (include "Subject: ..." on first line)
- linkedin_message: LinkedIn connection request message
- call_opening_script: call opening script as a string
- follow_up_sequence: list of 3 follow-up email strings (Day 3 / Day 7 / Day 14)
- key_talking_points: list of 5 sharp, specific talking points — not generic benefits

Return ONLY valid JSON. No markdown, no explanation."""

USER_PROMPT = """Target company: {company_name}
Product being sold: {product_being_sold}
Analysis type: {analysis_type}

Sales strategy:
{sales_strategy}

Pain points identified:
{pain_points}

Opportunities:
{opportunities}

Key brand intelligence (use these specifics to personalise — pick the most interesting ones):
{brand_intelligence_summary}

CRM context (past interactions, objections, what worked):
{crm_summary}

Now write outreach that a real human would actually reply to. Make it sharp, warm, and specific.
Return JSON."""

REPORT_SYSTEM_PROMPT = """You are a senior sales intelligence analyst.
Create a comprehensive, executive-ready sales intelligence report.
The report should read as a professional briefing document for an SDR or AE preparing for an account.

IMPORTANT — CITATIONS: Every specific claim, product name, executive quote, news item, or data point
MUST be followed by a citation in this exact format: [Source: <url>]
Use the provided source list to match claims to URLs. If a claim comes from a scraped page or
search result, cite it. Uncited specific facts are not acceptable.

Return a single JSON object with key "final_report" containing a markdown-formatted report string.
Include these sections:
1. Executive Summary
2. Company Overview & Recent Developments (cite every news item and product mention)
3. Key Intelligence Highlights (cite AI products, hiring signals, GTM moves)
4. Pain Points & Opportunities
5. Sales Strategy
6. Outreach Materials (include the actual email/LinkedIn/call script)
7. Recommended Next Steps
8. Sources (deduplicated list of all URLs cited in this report)

Return ONLY valid JSON."""


def _format_sources_for_llm(collected_sources: list, max_sources: int = 20) -> str:
    """Format collected_sources into a concise list for the LLM to use as citation targets."""
    if not collected_sources:
        return "No sources collected."
    lines = []
    for i, s in enumerate(collected_sources[:max_sources], 1):
        url   = s.get("url", "")
        title = s.get("title", "")
        snip  = s.get("snippet", "")[:120].replace("\n", " ").strip()
        agent = s.get("agent", "")
        lines.append(f"[{i}] [{agent}] {title}\n     URL: {url}\n     → {snip}")
    return "\n\n".join(lines)


def run_outreach_generator(state: SalesAgentState) -> SalesAgentState:
    """LangGraph node: Generate all outreach materials and the final report."""
    print("[OutreachGenerator] Generating personalized outreach...")

    company      = state.get("target_company", "")
    product      = state.get("product_being_sold", "")
    analysis_type = state.get("analysis_type", "cold_outreach")

    def safe_json(key: str, max_len: int = 1500) -> str:
        val = state.get(key, {})
        try:
            return json.dumps(val, indent=2)[:max_len]
        except Exception:
            return str(val)[:max_len]

    brand = state.get("brand_intelligence", {})
    brand_summary = f"""
Company: {brand.get('company_summary', '')}
Products: {', '.join(brand.get('core_products', [])[:3])}
AI Products: {', '.join([p.get('name','') for p in brand.get('recent_ai_products', [])[:3]])}
Key messages: {', '.join(brand.get('strategic_messaging', [])[:3])}
Growth signals: {', '.join(brand.get('growth_indicators', [])[:3])}
""".strip()

    crm = state.get("crm_history", {})
    crm_summary = f"""
Common objections: {', '.join(crm.get('common_objections', [])[:3])}
Winning factors: {', '.join(crm.get('successful_talking_points', [])[:3])}
Context: {crm.get('relationship_notes', 'No prior history')}
""".strip()

    # Build source list for citation
    collected_sources = state.get("collected_sources", [])
    sources_text = _format_sources_for_llm(collected_sources)

    llm = ChatGroq(
        model="llama-3.3-70b-versatile",
        temperature=0.4,
        api_key=os.getenv("GROQ_API_KEY"),
    )

    # ── Step 1: Generate outreach materials ──────────────────────────────
    prompt = ChatPromptTemplate.from_messages([
        ("system", SYSTEM_PROMPT),
        ("human", USER_PROMPT),
    ])
    parser = JsonOutputParser()
    chain  = prompt | llm | parser

    try:
        outreach = invoke_with_retry(chain, {
            "company_name":            company,
            "product_being_sold":      product,
            "analysis_type":           analysis_type,
            "sales_strategy":          state.get("sales_strategy", "")[:2000],
            "pain_points":             json.dumps(state.get("pain_points", [])[:5]),
            "opportunities":           json.dumps(state.get("opportunities", [])[:5]),
            "brand_intelligence_summary": brand_summary,
            "crm_summary":             crm_summary,
        })

        print("[OutreachGenerator] Outreach materials generated. Building final report...")

        # ── Step 2: Generate the final consolidated report with citations ─
        report_prompt = ChatPromptTemplate.from_messages([
            ("system", REPORT_SYSTEM_PROMPT),
            ("human", """
Company: {company_name}
Product: {product_being_sold}

Full intelligence context:
Brand: {brand}
Web research: {web_research}
LinkedIn: {linkedin}
CRM: {crm}
Strategy: {strategy}
Outreach materials: {outreach}

SOURCES AVAILABLE FOR CITATION (use [Source: <url>] inline):
{sources}

Create the final sales intelligence report with inline citations."""),
        ])
        report_chain = report_prompt | llm | parser

        report_result = invoke_with_retry(report_chain, {
            "company_name":      company,
            "product_being_sold": product,
            "brand":             safe_json("brand_intelligence"),
            "web_research":      safe_json("web_research"),
            "linkedin":          safe_json("linkedin_intelligence"),
            "crm":               safe_json("crm_history"),
            "strategy":          state.get("sales_strategy", "")[:1500],
            "outreach":          json.dumps(outreach)[:1000],
            "sources":           sources_text,
        })

        final_report = report_result.get("final_report", "Report generation failed.")

        print(f"[OutreachGenerator] Report generated ({len(final_report)} chars). "
              f"Used {len(collected_sources)} source(s) for citations.")

        return {
            **state,
            "cold_email":         outreach.get("cold_email", ""),
            "linkedin_message":   outreach.get("linkedin_message", ""),
            "call_script":        outreach.get("call_opening_script", ""),
            "follow_up_sequence": outreach.get("follow_up_sequence", []),
            "final_report":       final_report,
            "steps_completed":    state.get("steps_completed", []) + ["outreach_generation"],
        }

    except Exception as e:
        print(f"[OutreachGenerator] Error: {e}")
        return {
            **state,
            "cold_email":   f"Outreach generation failed: {str(e)}",
            "final_report": f"Report generation failed: {str(e)}",
            "errors":        state.get("errors", []) + [f"OutreachGenerator: {str(e)}"],
            "steps_completed": state.get("steps_completed", []) + ["outreach_generation"],
        }
