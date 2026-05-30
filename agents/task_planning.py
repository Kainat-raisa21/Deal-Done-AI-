"""
Task Planning Agent — Layer 1 (Control Layer)
Dynamically determines:
- Which agents to invoke
- Execution order and parallelization
- Research depth required
- Success criteria
"""

import os
import json
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser

from schemas.state import SalesAgentState

load_dotenv()

SYSTEM_PROMPT = """You are a GTM research planner. Given a parsed sales query, create a precise
execution plan for a team of specialized intelligence agents.

Return a JSON object with these exact keys:
- execution_strategy: "parallel_research" (always use this for efficiency)
- research_objectives: list of specific things we need to find out (3-5 items)
- agent_execution_plan: list of agent task objects, each with:
    - agent: agent name (Brand Intelligence Agent | Web Research Agent | LinkedIn Intelligence Agent | CRM Retrieval Agent | Competitor Analysis Agent)
    - task: specific task description for this agent
    - priority: "critical" | "high" | "medium"
    - depends_on: [] (list of agent names this depends on, usually empty for parallel)
    - expected_output: list of 2-3 expected output fields
- success_criteria: list of criteria that indicate sufficient research quality
- minimum_confidence_threshold: float between 0.70 and 0.90

Always include all 5 agents unless there is a very strong reason to skip one.
Return ONLY valid JSON. No markdown, no explanation."""

USER_PROMPT = """Target company: {target_company}
Product being sold: {product_being_sold}
Analysis type: {analysis_type}
Required research areas: {required_research}
Query complexity: {query_complexity}

Create the execution plan and return the JSON."""


def run_task_planning(state: SalesAgentState) -> SalesAgentState:
    """LangGraph node: Create dynamic execution plan for the intelligence agents."""
    print("[TaskPlanning] Creating execution plan...")

    company = state.get("target_company", "")
    product = state.get("product_being_sold", "")
    analysis_type = state.get("analysis_type", "cold_outreach")
    required_research = state.get("required_research", ["company_marketing", "pain_points", "competitor_analysis"])
    complexity = state.get("query_complexity", "high")

    llm = ChatGroq(
        model="llama-3.3-70b-versatile",
        temperature=0,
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
            "target_company": company,
            "product_being_sold": product,
            "analysis_type": analysis_type,
            "required_research": json.dumps(required_research),
            "query_complexity": complexity,
        })

        objectives = result.get("research_objectives", [])
        plan = result.get("agent_execution_plan", [])
        print(f"[TaskPlanning] Plan created: {len(plan)} agents, {len(objectives)} objectives")

        return {
            **state,
            "task_plan": result,
            "research_objectives": objectives,
            "execution_strategy": result.get("execution_strategy", "parallel_research"),
            "retry_count": 0,
            "max_retries": 2,
            "steps_completed": state.get("steps_completed", []) + ["task_planning"],
        }

    except Exception as e:
        print(f"[TaskPlanning] Error: {e} — using default plan")
        default_plan = {
            "execution_strategy": "parallel_research",
            "research_objectives": [
                f"Identify {company}'s marketing pain points",
                f"Analyze enterprise GTM strategy",
                "Retrieve historical objections and deal outcomes",
                "Map competitive landscape",
                "Identify key decision makers",
            ],
            "agent_execution_plan": [
                {"agent": "Brand Intelligence Agent", "task": f"Analyze {company} website and positioning", "priority": "high"},
                {"agent": "Web Research Agent", "task": f"Research {company} news and campaigns", "priority": "high"},
                {"agent": "LinkedIn Intelligence Agent", "task": f"Analyze {company} executive messaging", "priority": "medium"},
                {"agent": "CRM Retrieval Agent", "task": f"Retrieve previous {company} sales history", "priority": "critical"},
                {"agent": "Competitor Analysis Agent", "task": f"Analyze {company} competitive landscape", "priority": "high"},
            ],
            "success_criteria": ["Company pain points identified", "Historical objections retrieved", "Competitive positioning analyzed"],
            "minimum_confidence_threshold": 0.75,
        }
        return {
            **state,
            "task_plan": default_plan,
            "research_objectives": default_plan["research_objectives"],
            "execution_strategy": "parallel_research",
            "retry_count": 0,
            "max_retries": 2,
            "errors": state.get("errors", []) + [f"TaskPlanning: {str(e)} (using default)"],
            "steps_completed": state.get("steps_completed", []) + ["task_planning"],
        }
