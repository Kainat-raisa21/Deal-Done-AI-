"""
Parallel Research Workers — single LangGraph node that runs all 5 intelligence
agents and returns one combined state update.

Why: LangGraph's default LastValue channels don't support concurrent writes from
multiple nodes to the same key (e.g. steps_completed). Collapsing into one node
avoids state-write conflicts while keeping the agents fully independent.
"""

import concurrent.futures
import time
from typing import Dict, Any

from schemas.state import SalesAgentState
from agents.brand_intelligence import run_brand_intelligence
from agents.web_research import run_web_research
from agents.linkedin_intelligence import run_linkedin_intelligence
from agents.crm_retrieval import run_crm_retrieval
from agents.competitor_analysis import run_competitor_analysis


def run_parallel_research(state: SalesAgentState) -> SalesAgentState:
    """
    LangGraph node: run all 5 intelligence agents concurrently using threads,
    then merge their results into a single state update.
    """
    print("\n[ParallelResearch] Launching 5 intelligence agents concurrently...")

    # Each agent receives the same input state and returns a partial state dict
    agents = {
        "brand_intelligence":    run_brand_intelligence,
        "web_research":          run_web_research,
        "linkedin_intelligence": run_linkedin_intelligence,
        "crm_retrieval":         run_crm_retrieval,
        "competitor_analysis":   run_competitor_analysis,
    }

    results: Dict[str, Any] = {}
    errors = list(state.get("errors", []))
    steps = list(state.get("steps_completed", []))

    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
        futures = {}
        for i, (name, fn) in enumerate(agents.items()):
            time.sleep(i * 1.5)   # 1.5s stagger — prevents TPM spike on Groq free tier
            futures[executor.submit(fn, state)] = name
        for future in concurrent.futures.as_completed(futures):
            name = futures[future]
            try:
                agent_result = future.result()
                # Extract the field this agent is responsible for
                field_map = {
                    "brand_intelligence":    "brand_intelligence",
                    "web_research":          "web_research",
                    "linkedin_intelligence": "linkedin_intelligence",
                    "crm_retrieval":         "crm_history",
                    "competitor_analysis":   "competitor_analysis",
                }
                field = field_map[name]
                results[field] = agent_result.get(field, {})
                errors.extend(agent_result.get("errors", []))
                print(f"  ✓ {name} complete")
            except Exception as e:
                errors.append(f"ParallelResearch/{name}: {str(e)}")
                print(f"  ✗ {name} failed: {e}")

    steps.append("parallel_research")

    return {
        **state,
        "brand_intelligence":    results.get("brand_intelligence", {}),
        "web_research":          results.get("web_research", {}),
        "linkedin_intelligence": results.get("linkedin_intelligence", {}),
        "crm_history":           results.get("crm_history", {}),
        "competitor_analysis":   results.get("competitor_analysis", {}),
        "errors":                errors,
        "steps_completed":       steps,
    }
