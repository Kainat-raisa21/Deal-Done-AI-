"""
Shared LLM client with automatic retry + exponential backoff for Groq rate limits.
All agents import get_llm() from here instead of instantiating ChatGroq directly.
"""

import os
import time
import random
from dotenv import load_dotenv
from langchain_groq import ChatGroq

load_dotenv()

# Model tiers — heavier agents use the large model, lighter ones use fast
MODEL_LARGE = "llama-3.3-70b-versatile"   # strategic reasoning, outreach
MODEL_FAST  = "llama-3.1-8b-instant"      # research agents (faster, lower TPM cost)


def get_llm(tier: str = "fast", temperature: float = 0.1) -> ChatGroq:
    """
    Return a ChatGroq instance for the given tier.
    tier: "fast" | "large"
    """
    model = MODEL_LARGE if tier == "large" else MODEL_FAST
    return ChatGroq(
        model=model,
        temperature=temperature,
        api_key=os.getenv("GROQ_API_KEY"),
    )


def invoke_with_retry(chain, inputs: dict, max_retries: int = 4, base_delay: float = 6.0):
    """
    Invoke a LangChain chain with exponential backoff on Groq 429 rate-limit errors.

    Retry schedule (seconds): 6 → 12 → 24 → 48
    """
    for attempt in range(max_retries):
        try:
            return chain.invoke(inputs)
        except Exception as e:
            err = str(e)
            is_rate_limit = "429" in err or "rate_limit_exceeded" in err
            is_last = attempt == max_retries - 1

            if is_rate_limit and not is_last:
                delay = base_delay * (2 ** attempt) + random.uniform(0, 2)
                print(f"  [LLM] Rate limit hit — retrying in {delay:.1f}s (attempt {attempt + 1}/{max_retries})")
                time.sleep(delay)
            else:
                raise
