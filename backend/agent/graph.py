"""
Wires the five nodes into a LangGraph state machine:

    greeting ──▶ kyc ──▶ intent ──▶ fetch ──▶ decision ──▶ END
        ▲                  │           │
        └── (loops while a slot / consent is still missing) ──┘

The conditional edges let the agent stay on a stage until it has what it needs,
exactly like a real conversation.
"""
from langgraph.graph import StateGraph, END
from .state import AgentState
from .nodes import (
    greeting_node, kyc_node, intent_node, fetch_node, decision_node,
)


def _route(state: AgentState) -> str:
    """Pick the next node from the current stage."""
    return state.get("stage", "greeting")


def build_graph():
    g = StateGraph(AgentState)
    g.add_node("greeting", greeting_node)
    g.add_node("kyc", kyc_node)
    g.add_node("intent", intent_node)
    g.add_node("fetch", fetch_node)
    g.add_node("decision", decision_node)

    g.set_entry_point("greeting")

    # after each node, route by the stage it set
    for node in ("greeting", "kyc", "intent", "fetch"):
        g.add_conditional_edges(
            node, _route,
            {"greeting": "greeting", "kyc": "kyc", "intent": "intent",
             "fetch": "fetch", "decision": "decision", "done": END},
        )
    g.add_edge("decision", END)
    return g.compile()


# a module-level singleton the API imports
agent = build_graph()
