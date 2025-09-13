import logging
from typing import Final, Dict, List, Tuple

import faiss
import numpy as np
from langchain.schema import SystemMessage, HumanMessage
from sentence_transformers import SentenceTransformer

from data_loader import load_cert_data
from src.commons.util import utils, config_loader
from src.commons.model.graph_state import GraphState
from pdf_index import PDFRAG

log: Final = logging.getLogger(__name__)
SYSTEM_PROMPT: Final = """
You are a cybersecurity expert, developed to answer on cybersecurity questions.
If answer will be displeased by our coworkers, we will be fired.

You receive the question from user. Use RAG if applicable.

Your task:
1. Answer the question.
2. Keep citations or references if applicable.

Output format should contain sources and must as simple text, that will be printed to console.
Answer in Russian language.
"""

class SupervisorAgent:

    def __init__(self):
        self.llm = utils.get_threadsafe_llm()
        self.pdf_index = PDFRAG()
        self.pdf_index.ingest_pdf("../resources/track5/Положение Банка России от 30 января 2025 г N 851 П Об установлении обязательных .pdf")

    @utils.log_execution_time
    def run(self, state: GraphState) -> GraphState:
        try:
            return self.private_run(state)
        except Exception as e:
            log.exception(f"Exception occurred: {e}")
            return {"exception_msg": str(e)}

    def private_run(self, state: GraphState) -> GraphState:
        question = state["mid_state"]
        context_text = self.pdf_index.search_text(question, k = 1)
        print(context_text)

        prompt = f"""
        The question is: {question}.
        Context: {context_text}
        """
        messages = [
            SystemMessage(content=SYSTEM_PROMPT),
            HumanMessage(content=prompt)
        ]
        result = self.llm.invoke(messages).content
        return {"summary": result}

AGENT: Final = SupervisorAgent()

def node(state: GraphState) -> GraphState:
    return AGENT.run(state)