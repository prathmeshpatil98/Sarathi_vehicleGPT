import os
import logging
from typing import Dict, Any, Optional
from langchain_ollama import ChatOllama

from app.agents.contracts import AgentContract
from app.agents.state import AgentState
from app.rag.service import init_qdrant_vector_store, RAGService, RAGQueryResponse

logger = logging.getLogger(__name__)

OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3:8b")
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")


class RAGAgent(AgentContract):
    """
    RAG Agent that searches technical manuals, DBC documentation, and OBD guides
    stored in the Qdrant vector database to return structured cited diagnostics advice.
    """

    @property
    def name(self) -> str:
        return "rag_agent"

    async def answer_question(self, question: str, filters: Optional[Dict[str, Any]] = None, k: int = 4) -> RAGQueryResponse:
        """
        Queries the Qdrant database using RAGService.
        """
        logger.info("Executing RAGAgent Q&A for question: '%s'", question)
        vector_store = init_qdrant_vector_store()
        
        llm = ChatOllama(
            model=OLLAMA_MODEL,
            base_url=OLLAMA_BASE_URL,
            temperature=0.0
        )
        
        service = RAGService(vector_store, llm)
        return await service.query(question=question, filters=filters, k=k)

    async def call(self, state: AgentState) -> Dict[str, Any]:
        """
        Integrates with the LangGraph diagnostic flow.
        Uses diagnostic context to run an auto-lookup for repair steps.
        """
        logger.info("LangGraph Node: rag_lookup")
        faults = state.get("fault_codes", [])
        if not faults:
            return {"current_step": "rag_lookup"}

        # Perform query based on first active DTC fault code
        primary_fault = faults[0]
        query = f"What is the diagnostic troubleshooting procedure for fault code {primary_fault}?"

        try:
            rag_res = await self.answer_question(query)
            return {
                "rag_manual_reference": {
                    "query": query,
                    "answer": rag_res.answer,
                    "citations": [c.model_dump() for c in rag_res.citations]
                },
                "current_step": "rag_lookup"
            }
        except Exception as e:
            logger.error("RAG Agent execution node error: %s", str(e))
            return {
                "errors": [f"RAG lookup failed: {str(e)}"],
                "current_step": "rag_lookup"
            }
