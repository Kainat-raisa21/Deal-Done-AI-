"""
Deal Done AI — FastAPI Backend
Wraps the LangGraph pipeline and streams agent progress via Server-Sent Events.
"""

import sys
import json
import queue
import threading
import traceback
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import StreamingResponse, FileResponse
from pydantic import BaseModel

# ── Add project root to Python path ───────────────────────────────────────
ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

app = FastAPI(title="Deal Done AI", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# One pipeline at a time (MVP — single user)
_pipeline_lock = threading.Lock()


class QueryRequest(BaseModel):
    query: str


# ── Agent prefix → (id, display label, emoji) ────────────────────────────
AGENT_MAP = {
    "[QueryUnderstanding]":   ("query_understanding",   "Query Understanding",   "🧠"),
    "[TaskPlanning]":         ("task_planning",          "Task Planning",         "📋"),
    "[ParallelResearch]":     ("parallel_research",      "Parallel Research",     "⚡"),
    "[BrandIntelligence]":    ("brand_intelligence",     "Website Intelligence",  "🌐"),
    "[WebResearch]":          ("web_research",           "Web Research",          "🔍"),
    "[LinkedInIntelligence]": ("linkedin_intelligence",  "LinkedIn Intelligence", "💼"),
    "[CRMRetrieval]":         ("crm_retrieval",          "CRM History",           "📂"),
    "[CompetitorAnalysis]":   ("competitor_analysis",    "Competitor Analysis",   "⚔️"),
    "[Supervisor]":           ("supervisor",              "Supervisor Validation", "🔎"),
    "[StrategyReasoning]":    ("strategy_reasoning",     "Strategic Reasoning",   "💡"),
    "[OpportunityMapping]":   ("opportunity_mapping",    "Opportunity Mapping",   "🎯"),
    "[SalesStrategy]":        ("sales_strategy",         "Sales Strategy",        "🗺️"),
    "[OutreachGenerator]":    ("outreach_generator",     "Outreach Generation",   "✉️"),
}


class StdoutRouter:
    """
    Replaces sys.stdout during pipeline execution.
    Tees output to the original stdout AND emits structured events to a queue.
    """

    def __init__(self, event_queue: queue.Queue, original_stdout):
        self.q = event_queue
        self.real = original_stdout

    def write(self, text: str):
        self.real.write(text)
        self.real.flush()
        text = text.strip()
        if not text:
            return

        # Check if this line is from a known agent
        for prefix, (agent_id, label, emoji) in AGENT_MAP.items():
            if text.startswith(prefix):
                message = text[len(prefix):].strip()
                self.q.put({
                    "type":    "agent_log",
                    "agent":   agent_id,
                    "label":   label,
                    "emoji":   emoji,
                    "message": message,
                })
                return

        # Raw data separator lines (─── blocks) — forward as raw output
        if text.startswith("─") or text.startswith("RAW DATA") or text.startswith("  ["):
            self.q.put({"type": "raw", "text": text})
        elif text.startswith("  🤖") or text.startswith("  •") or text.startswith("  ["):
            self.q.put({"type": "raw", "text": text})
        else:
            self.q.put({"type": "log", "text": text})

    def flush(self):
        self.real.flush()

    def isatty(self):
        return False


def _run_pipeline(query: str, event_queue: queue.Queue):
    """Runs the full LangGraph pipeline in a background thread."""
    try:
        from graphs.sales_graph import run_gtm_intelligence

        event_queue.put({"type": "pipeline_start", "query": query})
        result = run_gtm_intelligence(query)

        # Emit the final result as a single structured event
        event_queue.put({
            "type": "result",
            "data": {
                "target_company":     result.get("target_company", ""),
                "analysis_type":      result.get("analysis_type", ""),
                "final_report":       result.get("final_report", ""),
                "cold_email":         result.get("cold_email", ""),
                "linkedin_message":   result.get("linkedin_message", ""),
                "call_script":        result.get("call_script", ""),
                "follow_up_sequence": result.get("follow_up_sequence", []),
                "pain_points":        result.get("pain_points", []),
                "opportunities":      result.get("opportunities", []),
                "collected_sources":  result.get("collected_sources", []),
                "steps_completed":    result.get("steps_completed", []),
                "errors":             result.get("errors", []),
            },
        })

    except Exception as e:
        event_queue.put({
            "type":      "error",
            "message":   str(e),
            "traceback": traceback.format_exc(),
        })
    finally:
        event_queue.put({"type": "done"})


@app.post("/api/analyze")
def analyze(request: QueryRequest):
    """
    Stream pipeline progress and results via Server-Sent Events.
    Returns text/event-stream — each event is a JSON payload prefixed with 'data: '.
    """
    if not _pipeline_lock.acquire(blocking=False):
        def busy():
            yield f"data: {json.dumps({'type': 'error', 'message': 'Another analysis is already running. Please wait.'})}\n\n"
            yield f"data: {json.dumps({'type': 'done'})}\n\n"
        return StreamingResponse(busy(), media_type="text/event-stream")

    event_queue: queue.Queue = queue.Queue()

    def stream():
        original_stdout = sys.stdout
        router = StdoutRouter(event_queue, original_stdout)
        sys.stdout = router

        thread = threading.Thread(
            target=_run_pipeline,
            args=(request.query, event_queue),
            daemon=True,
        )
        thread.start()

        try:
            while True:
                try:
                    event = event_queue.get(timeout=180)
                    yield f"data: {json.dumps(event)}\n\n"
                    if event.get("type") == "done":
                        break
                except queue.Empty:
                    # keepalive ping so the connection stays open
                    yield f"data: {json.dumps({'type': 'ping'})}\n\n"
        finally:
            sys.stdout = original_stdout
            _pipeline_lock.release()
            thread.join(timeout=5)

    return StreamingResponse(
        stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control":    "no-cache",
            "X-Accel-Buffering": "no",
            "Connection":       "keep-alive",
        },
    )


@app.get("/api/health")
def health():
    return {"status": "ok", "service": "Deal Done AI"}


# ── Serve the built React frontend ────────────────────────────────────────
DIST = ROOT / "frontend" / "dist"
if DIST.exists():
    app.mount("/assets", StaticFiles(directory=str(DIST / "assets")), name="assets")

    @app.get("/{full_path:path}")
    def serve_spa(full_path: str):
        """Serve index.html for all non-API routes (SPA routing)."""
        return FileResponse(str(DIST / "index.html"))
