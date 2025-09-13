import logging
from typing import Final

from langgraph.graph import StateGraph

import agent5_supervisor
from src.commons.model.graph_state import GraphState

log: Final = logging.getLogger(__name__)

def build_graph():
    """ Defines a graph of agents"""
    builder = StateGraph(GraphState)

    # Add nodes
    builder.add_node("supervisor", agent5_supervisor.node)

    # Define execution flow
    builder.set_entry_point("supervisor")
    builder.set_finish_point("supervisor")

    graph = builder.compile()
    log.info('\n' + graph.get_graph().draw_ascii())
    return graph