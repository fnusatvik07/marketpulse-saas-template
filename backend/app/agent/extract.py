"""The extraction service — what /v1/extract runs.

A single-turn ReAct agent: it takes a natural-language query, uses the Amazon
tools to fetch real (or mock) data, and returns an answer plus the structured
tool results. Stateless (no conversation memory) — each API call is independent.
"""
import json

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from langgraph.prebuilt import create_react_agent

from . import config, oxylabs_client
from .tools import ALL_TOOLS

SYSTEM_PROMPT = """You are MarketPulse, an expert e-commerce market analyst.
You help sellers research products, prices and competitors on Amazon ({domain}).

Rules:
- Use your tools to fetch real data before answering. Never invent prices.
- Quote prices with their currency.
- When comparing products, present a short table or bullet list.
- Be concise and analytical, like a sharp colleague, not a brochure."""


def run(query: str, marketplace: str = "in") -> dict:
    """Run one extraction query and return {answer, steps, ...}."""
    oxylabs_client.set_marketplace(marketplace)
    label = config.MARKETPLACES.get(marketplace, {}).get("label", f"amazon.{marketplace}")

    llm = ChatOpenAI(model=config.OPENAI_MODEL, temperature=0)
    agent = create_react_agent(llm, ALL_TOOLS)

    result = agent.invoke({
        "messages": [
            SystemMessage(content=SYSTEM_PROMPT.format(domain=label)),
            HumanMessage(content=query),
        ]
    })

    messages = result["messages"]
    answer = messages[-1].content if messages else ""

    # Collect the structured data the tools returned along the way.
    steps = []
    for m in messages:
        if getattr(m, "type", None) == "tool":
            try:
                payload = json.loads(m.content)
            except (json.JSONDecodeError, TypeError):
                payload = m.content
            steps.append({"tool": getattr(m, "name", None), "result": payload})

    return {
        "query": query,
        "marketplace": marketplace,
        "answer": answer,
        "steps": steps,
        "mock": config.OXYLABS_MOCK,
    }
