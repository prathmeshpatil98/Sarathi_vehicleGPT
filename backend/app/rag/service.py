import os
import re
import logging
from datetime import datetime, timezone
from typing import Dict, List, Optional, Any
from pydantic import BaseModel, Field
from qdrant_client import QdrantClient
from qdrant_client.http import models as qdrant_models
from langchain_qdrant import QdrantVectorStore
from langchain_core.messages import SystemMessage, HumanMessage
from langchain_ollama import ChatOllama

from app.rag.embeddings import get_embeddings_pipeline
from app.rag.retrieval import retrieve_context

logger = logging.getLogger(__name__)


class Citation(BaseModel):
    """
    Structured model representing a source document reference.
    """
    id: int = Field(description="The numeric citation identifier in the text (e.g. 1 matches [1]).")
    source_type: str = Field(description="The source category (e.g., dbc, obd, service_manual, repair_guide).")
    filename: str = Field(description="The source document filename.")
    snippet: str = Field(description="The relevant snippet of text matching this citation.")
    page_number: Optional[int] = Field(default=None, description="Page number inside the source document if available.")


class RAGQueryResponse(BaseModel):
    """
    Structured JSON response returned by the RAG service.
    """
    answer: str = Field(description="The cited natural language answer to the query.")
    citations: List[Citation] = Field(default_factory=list, description="Inline source citations corresponding to numbers in the answer.")


def init_qdrant_vector_store(
    collection_name: str = "sarathi_knowledge",
    location: Optional[str] = None,
    path: Optional[str] = None,
    url: Optional[str] = None,
) -> QdrantVectorStore:
    """
    Factory to initialize a QdrantVectorStore.
    Defaults to an in-memory client if no connection details are specified.
    """
    embeddings = get_embeddings_pipeline()
    
    # Read environment variables if not provided explicitly (bypass in pytest for test isolation)
    import sys
    is_testing = "pytest" in sys.modules or os.getenv("TESTING") == "true"
    
    if not is_testing:
        url = url or os.getenv("QDRANT_URL")
        location = location or os.getenv("QDRANT_LOCATION")
        path = path or os.getenv("QDRANT_PATH")
    
    if url:
        client = QdrantClient(url=url)
    elif path:
        client = QdrantClient(path=path)
    elif location:
        client = QdrantClient(location=location)
    else:
        # Default in-memory instance for test isolation and quick startup
        logger.info("Initializing in-memory Qdrant client for collection '%s'", collection_name)
        client = QdrantClient(location=":memory:")

    # Auto-create collection if it doesn't exist
    if not client.collection_exists(collection_name):
        try:
            # Measure dimension dynamically
            vector_size = len(embeddings.embed_query("test"))
        except Exception as e:
            logger.warning("Could not dynamically measure embedding size: %s. Using default 768.", str(e))
            vector_size = 768

        logger.info("Creating Qdrant collection '%s' with vector size %d", collection_name, vector_size)
        client.create_collection(
            collection_name=collection_name,
            vectors_config=qdrant_models.VectorParams(
                size=vector_size,
                distance=qdrant_models.Distance.COSINE
            )
        )

    return QdrantVectorStore(
        client=client,
        collection_name=collection_name,
        embedding=embeddings
    )


# RAG Prompt templates
RAG_SYSTEM_PROMPT = """
You are a vehicle diagnostics expert. Your job is to answer user questions using only the provided documentation context.

**INSTRUCTIONS**:
1. Answer the question accurately using ONLY the context blocks provided.
2. For every statement or fact you write, you MUST cite the context block it came from by writing the corresponding block number in brackets (e.g., [1], [2], [1, 3]).
3. If the context does not contain enough information to answer, state clearly: "I cannot find the answer to this question in the provided documentation." Do not make up any facts.
4. Keep the formatting professional and readable.

**CONTEXT BLOCKS**:
{context_blocks}
"""

RAG_USER_PROMPT = "Question: {question}"


class RAGService:
    """
    RAG Service that retrieves matching context chunks from Qdrant,
    calls Ollama LLM with source context, and extracts active citations.
    """

    def __init__(self, vector_store: QdrantVectorStore, llm: ChatOllama):
        self.vector_store = vector_store
        self.llm = llm

    async def query(self, question: str, filters: Optional[Dict[str, Any]] = None, k: int = 4) -> RAGQueryResponse:
        """
        Retrieves context matching the question, invokes Ollama, parses citations, and returns JSON.
        """
        if not question or not question.strip():
            return RAGQueryResponse(
                answer="Question cannot be empty.",
                citations=[]
            )

        # 1. Retrieve top K context documents
        docs = await retrieve_context(
            query=question,
            vector_store=self.vector_store,
            k=k,
            filters=filters
        )

        if not docs:
            return RAGQueryResponse(
                answer="I cannot find the answer to this question in the provided documentation.",
                citations=[]
            )

        # 2. Format context blocks for LLM
        context_blocks = ""
        citation_map = {}
        
        for idx, doc in enumerate(docs):
            block_id = idx + 1
            context_blocks += f"--- BLOCK {block_id} (Source: {doc.metadata.get('filename')}) ---\n"
            context_blocks += f"{doc.page_content}\n\n"
            
            # Map block ID to the source citation
            citation_map[block_id] = Citation(
                id=block_id,
                source_type=doc.metadata.get("source_type", "unknown"),
                filename=doc.metadata.get("filename", "unknown"),
                snippet=doc.page_content[:200] + "..." if len(doc.page_content) > 200 else doc.page_content,
                page_number=doc.metadata.get("page_number")
            )

        # 3. Construct message payload and invoke LLM
        system_content = RAG_SYSTEM_PROMPT.format(context_blocks=context_blocks)
        user_content = RAG_USER_PROMPT.format(question=question)

        try:
            logger.info("Executing RAG query with %d context blocks", len(docs))
            response = await self.llm.ainvoke([
                SystemMessage(content=system_content),
                HumanMessage(content=user_content)
            ])
            answer_text = response.content
        except Exception as e:
            logger.warning("RAG LLM invocation failed: %s. Using programmatic fallback from retrieved context blocks.", str(e))
            
            fallback_sentences = []
            active_citations = []
            
            for idx, doc in enumerate(docs):
                block_id = idx + 1
                source_name = doc.metadata.get("filename", "Manual")
                source_type = doc.metadata.get("source_type", "reference")
                
                snippet = doc.page_content.strip()
                snippet_clean = " ".join(snippet.split())
                if len(snippet_clean) > 180:
                    snippet_summary = snippet_clean[:180] + "..."
                else:
                    snippet_summary = snippet_clean
                
                fallback_sentences.append(
                    f"According to technical reference '{source_name}' ({source_type.upper()}): "
                    f"\"{snippet_summary}\" [{block_id}]"
                )
                
                active_citations.append(Citation(
                    id=block_id,
                    source_type=source_type,
                    filename=source_name,
                    snippet=snippet,
                    page_number=doc.metadata.get("page_number")
                ))
            
            answer_text = (
                f"Adaptive Offline Mode: Retained search context references from vector library due to server connection availability. "
                f"Excerpts:\n\n" + "\n\n".join(fallback_sentences)
            )
            
            return RAGQueryResponse(
                answer=answer_text,
                citations=active_citations
            )

        # 4. Extract which citations were actually referenced in the answer text
        # Finds brackets containing numbers (e.g. [1], [2], [1, 2])
        bracket_matches = re.findall(r"\[(\d+(?:\s*,\s*\d+)*)\]", answer_text)
        cited_ids = set()
        
        for match in bracket_matches:
            for part in match.split(","):
                try:
                    cited_ids.add(int(part.strip()))
                except ValueError:
                    pass

        # 5. Build final list of active citations
        active_citations = []
        for block_id in sorted(cited_ids):
            if block_id in citation_map:
                active_citations.append(citation_map[block_id])

        return RAGQueryResponse(
            answer=answer_text,
            citations=active_citations
        )
