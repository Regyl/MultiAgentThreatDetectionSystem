import logging
from typing import Final

import graph_builder
from src.commons.util import utils
from src.commons.model import graph_state

log: Final = logging.getLogger(__name__)
TRACK_NUM: Final = 5

@utils.log_execution_time
def main():
    logging.basicConfig(level=logging.DEBUG)

    graph = graph_builder.build_graph()
    state = graph_state.default_graph_state()
    state["track_num"] = TRACK_NUM
    while True:
        query = input("\nQuestion:").strip()
        if query.lower() in ("exit", "quit"):
            break
        state["mid_state"] = query
        answer = graph.invoke(state)["summary"]
        print(answer)

if __name__ == "__main__":
    main()