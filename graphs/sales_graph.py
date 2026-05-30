"""
Autonomous GTM Intelligence Operating System — LangGraph Orchestration

Flow:
  query_understanding
    → task_planning
    → parallel_research  (all 5 workers in one node via ThreadPoolExecutor)
    → supervisor_validation
        ├─ [retry]   → increment_retry → parallel_research  (max 2 loops)
        └─ [proceed] → supervisor_synthesis
    → strategic_reasoning
    → opportunity_mapping
    → sales_strategy
    → outreach_generation
    → END
"""

from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver

from schemas.state import SalesAgentState

from agents.query_understanding import run_query_understanding
from agents.task_planning import run_task_planning
from agents.parallel_workers import run_parallel_research
from agents.supervisor import (
    run_supervisor_validation,
    run_supervisor_synthesis,
    should_retry_research,
    increment_retry_count,
)
from agents.strategy_reasoning import run_strategy_reasoning
from agents.opportunity_mapping import run_opportunity_mapping
from agents.sales_strategy import run_sales_strategy
from agents.outreach_generator import run_outreach_generator


def build_sales_graph():
    workflow = StateGraph(SalesAgentState)

    # ── Nodes ────────────────────────────────────────────────────────────────
    workflow.add_node("query_understanding",  run_query_understanding)
    workflow.add_node("task_planning",        run_task_planning)
    workflow.add_node("parallel_research",    run_parallel_research)
    workflow.add_node("supervisor_validation",run_supervisor_validation)
    workflow.add_node("increment_retry",      increment_retry_count)
    workflow.add_node("supervisor_synthesis", run_supervisor_synthesis)
    workflow.add_node("strategic_reasoning",  run_strategy_reasoning)
    workflow.add_node("opportunity_mapping",  run_opportunity_mapping)
    workflow.add_node("sales_strategy",       run_sales_strategy)
    workflow.add_node("outreach_generation",  run_outreach_generator)

    # ── Edges ────────────────────────────────────────────────────────────────
    workflow.set_entry_point("query_understanding")
    workflow.add_edge("query_understanding",  "task_planning")
    workflow.add_edge("task_planning",        "parallel_research")
    workflow.add_edge("parallel_research",    "supervisor_validation")

    # Conditional: retry or proceed
    workflow.add_conditional_edges(
        "supervisor_validation",
        should_retry_research,
        {
            "retry":   "increment_retry",
            "proceed": "supervisor_synthesis",
        },
    )
    workflow.add_edge("increment_retry",      "parallel_research")

    # Reasoning layer
    workflow.add_edge("supervisor_synthesis", "strategic_reasoning")
    workflow.add_edge("strategic_reasoning",  "opportunity_mapping")
    workflow.add_edge("opportunity_mapping",  "sales_strategy")

    # Generation layer
    workflow.add_edge("sales_strategy",       "outreach_generation")
    workflow.add_edge("outreach_generation",  END)

    memory = MemorySaver()
    return workflow.compile(checkpointer=memory)


_graph = None

def get_sales_graph():
    global _graph
    if _graph is None:
        _graph = build_sales_graph()
    return _graph


def run_gtm_intelligence(user_query: str, thread_id: str = "default") -> SalesAgentState:
    """Run the full GTM intelligence pipeline for a sales query."""
    graph = get_sales_graph()

    initial_state: SalesAgentState = {
        "user_query": user_query,
        "errors": [],
        "steps_completed": [],
    }

    config = {"configurable": {"thread_id": thread_id}}

    print(f"\n{'='*60}")
    print(f"GTM Intelligence System — Starting")
    print(f"Query: {user_query}")
    print(f"{'='*60}\n")

    final_state = graph.invoke(initial_state, config=config)

    print(f"\n{'='*60}")
    print(f"Pipeline complete.")
    print(f"Steps:  {final_state.get('steps_completed', [])}")
    if final_state.get("errors"):
        print(f"Errors: {final_state['errors']}")
    print(f"{'='*60}\n")

    return final_state
