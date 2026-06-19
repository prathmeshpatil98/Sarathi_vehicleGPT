import os
import logging
from typing import Dict, Optional, Any
from fastapi import APIRouter, Depends, status
from langchain_ollama import ChatOllama
from pydantic import BaseModel, Field

from app.auth.security import get_current_user
from app.rag import init_qdrant_vector_store, RAGService, RAGQueryResponse

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/chat", tags=["chat"])

OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3:8b")
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")


class ChatRequest(BaseModel):
    """RAG question-answering request payload."""
    question: str = Field(..., description="Technical diagnostics question to ask the database.")
    filters: Optional[Dict[str, Any]] = Field(default=None, description="Metadata filters (e.g. source_type, filename).")
    k: int = Field(default=4, description="Top K context chunks to retrieve.")


@router.post("", response_model=RAGQueryResponse, status_code=status.HTTP_200_OK)
async def chat_knowledge_base(
    payload: ChatRequest,
    current_user: str = Depends(get_current_user)
) -> RAGQueryResponse:
    """
    Queries the vector database knowledge base (DBCs, OBDs, Service Manuals)
    and returns a cited answer using RAG.
    Requires JWT authorization.
    """
    logger.info("Technician %s chatting with RAG: '%s'", current_user, payload.question)

    try:
        # Initialize store (in-memory by default or remote based on config)
        vector_store = init_qdrant_vector_store()
        
        llm = ChatOllama(
            model=OLLAMA_MODEL,
            base_url=OLLAMA_BASE_URL,
            temperature=0.0
        )
        
        service = RAGService(vector_store, llm)
        response = await service.query(
            question=payload.question,
            filters=payload.filters,
            k=payload.k
        )
        return response

    except Exception as e:
        logger.error("RAG chat operation failed: %s", str(e))
        return RAGQueryResponse(
            answer=f"Failed to query knowledge base: {str(e)}",
            citations=[]
        )
