"""
Autonomous GTM Intelligence Operating System
Main entry point.

Usage:
    python main.py
    python main.py --query "How should we sell our AI agent to Zoom?"
    python main.py --check  # Import/syntax check only
"""

import sys
import json
import argparse
from pathlib import Path


def check_imports() -> bool:
    """Verify all modules import correctly."""
    print("Checking imports...")
    errors = []

    modules = [
        ("schemas.state", "SalesAgentState"),
        ("schemas.outputs", "QueryUnderstandingOutput"),
        ("tools.search", "web_search"),
        ("tools.scraper", "scrape_company"),
        ("tools.crm_connector", "get_full_crm_context"),
        ("agents.query_understanding", "run_query_understanding"),
        ("agents.task_planning", "run_task_planning"),
        ("agents.brand_intelligence", "run_brand_intelligence"),
        ("agents.web_research", "run_web_research"),
        ("agents.linkedin_intelligence", "run_linkedin_intelligence"),
        ("agents.crm_retrieval", "run_crm_retrieval"),
        ("agents.competitor_analysis", "run_competitor_analysis"),
        ("agents.supervisor", "run_supervisor_validation"),
        ("agents.strategy_reasoning", "run_strategy_reasoning"),
        ("agents.opportunity_mapping", "run_opportunity_mapping"),
        ("agents.sales_strategy", "run_sales_strategy"),
        ("agents.outreach_generator", "run_outreach_generator"),
        ("memory.vector_store", "get_vector_store"),
        ("graphs.sales_graph", "run_gtm_intelligence"),
    ]

    for module_path, symbol in modules:
        try:
            module = __import__(module_path, fromlist=[symbol])
            getattr(module, symbol)
            print(f"  ✓ {module_path}.{symbol}")
        except ImportError as e:
            errors.append(f"  ✗ {module_path}: ImportError — {e}")
        except AttributeError as e:
            errors.append(f"  ✗ {module_path}.{symbol}: AttributeError — {e}")
        except Exception as e:
            errors.append(f"  ✗ {module_path}: {type(e).__name__} — {e}")

    if errors:
        print("\nImport errors found:")
        for err in errors:
            print(err)
        return False

    print(f"\nAll {len(modules)} modules imported successfully.")
    return True


def _print_sources_section(collected_sources: list):
    """
    Print a formatted RAW DATA & SOURCES section to the terminal.
    Groups sources by agent type and shows title, URL, and snippet for each.
    """
    if not collected_sources:
        print("\n  (No sources collected — all agents may have used mock data)")
        return

    from collections import defaultdict

    AGENT_LABELS = {
        "brand_intelligence":   "🌐  WEBSITE SCRAPE",
        "web_research":         "🔍  WEB SEARCH",
        "linkedin_intelligence":"💼  LINKEDIN",
        "crm_retrieval":        "📋  CRM HISTORY",
        "competitor_analysis":  "⚔️   COMPETITOR RESEARCH",
    }

    groups = defaultdict(list)
    for s in collected_sources:
        groups[s.get("agent", "other")].append(s)

    for agent_key, label in AGENT_LABELS.items():
        sources = groups.get(agent_key, [])
        if not sources:
            continue
        print(f"\n  {label}  ({len(sources)} source{'s' if len(sources) != 1 else ''})")
        print(f"  {'─' * 56}")
        for i, s in enumerate(sources, 1):
            title = s.get("title", "(no title)")
            url   = s.get("url", "")
            snip  = s.get("snippet", "").replace("\n", " ").strip()[:160]
            conf  = s.get("confidence", 0)
            stype = s.get("type", "")
            print(f"\n  [{i}] {title}")
            if url:
                print(f"       🔗 {url}")
            if snip:
                print(f"       → {snip}...")
            print(f"       (type: {stype} | confidence: {conf:.2f})")


def run_pipeline(query: str, output_file: str = None) -> dict:
    """Run the full GTM intelligence pipeline."""
    from graphs.sales_graph import run_gtm_intelligence
    from memory.vector_store import get_vector_store

    result = run_gtm_intelligence(query)

    # Store the final report in vector store for future reference
    if result.get("final_report") and result.get("target_company"):
        store = get_vector_store()
        store.store_final_report(
            company=result["target_company"],
            report=result["final_report"],
            metadata={"query": query, "analysis_type": result.get("analysis_type", "")},
        )

    # ── RAW DATA & SOURCES ────────────────────────────────────────────────
    collected_sources = result.get("collected_sources", [])
    print("\n" + "="*60)
    print(f"RAW DATA & SOURCES  ({len(collected_sources)} total sources used)")
    print("="*60)
    _print_sources_section(collected_sources)
    print()

    # ── FINAL REPORT ──────────────────────────────────────────────────────
    print("\n" + "="*60)
    print("FINAL INTELLIGENCE REPORT")
    print("="*60)
    print(result.get("final_report", "No report generated."))

    print("\n" + "="*60)
    print("COLD EMAIL")
    print("="*60)
    print(result.get("cold_email", "No email generated."))

    print("\n" + "="*60)
    print("LINKEDIN MESSAGE")
    print("="*60)
    print(result.get("linkedin_message", "No LinkedIn message generated."))

    # ── Optionally save full output to file ───────────────────────────────
    if output_file:
        output_path = Path(output_file)
        with open(output_path, "w") as f:
            json.dump({
                "query":              query,
                "target_company":     result.get("target_company"),
                "final_report":       result.get("final_report"),
                "cold_email":         result.get("cold_email"),
                "linkedin_message":   result.get("linkedin_message"),
                "call_script":        result.get("call_script"),
                "follow_up_sequence": result.get("follow_up_sequence"),
                "pain_points":        result.get("pain_points"),
                "opportunities":      result.get("opportunities"),
                "collected_sources":  result.get("collected_sources", []),
                "steps_completed":    result.get("steps_completed"),
                "errors":             result.get("errors"),
            }, f, indent=2)
        print(f"\nFull results saved to: {output_path}")

    return result


def main():
    parser = argparse.ArgumentParser(
        description="Autonomous GTM Intelligence Operating System"
    )
    parser.add_argument(
        "--query", "-q",
        type=str,
        default=None,
        help='Sales query, e.g. "How should we sell our AI agent to Zoom?"',
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Run import check only (no API calls)",
    )
    parser.add_argument(
        "--output", "-o",
        type=str,
        default=None,
        help="Save output to JSON file",
    )

    args = parser.parse_args()

    if args.check:
        ok = check_imports()
        sys.exit(0 if ok else 1)

    query = args.query
    if not query:
        print("GTM Intelligence Operating System")
        print("-" * 40)
        print("Enter your sales query (e.g. 'How should we sell our AI marketing agent to Zoom?')")
        query = input("> ").strip()
        if not query:
            print("No query provided. Exiting.")
            sys.exit(1)

    run_pipeline(query, output_file=args.output)


if __name__ == "__main__":
    main()
