import pytest
from typing import List, Dict, Any
from unittest.mock import AsyncMock, MagicMock, patch
from langchain_core.embeddings import Embeddings
from langchain_core.documents import Document
from langchain_ollama import ChatOllama
from langchain_qdrant import QdrantVectorStore

from app.rag.embeddings import get_embeddings_pipeline
from app.rag.ingestion import chunk_document, ingest_document, ingest_directory
from app.rag.retrieval import build_qdrant_filter, retrieve_context
from app.rag.service import (
    Citation,
    RAGQueryResponse,
    RAGService,
    init_qdrant_vector_store,
)


class MockEmbeddings(Embeddings):
    """
    Fake embeddings provider to avoid calling external LLM services in tests.
    """
    def __init__(self, size: int = 4):
        self.size = size

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        return [[0.1] * self.size for _ in texts]

    def embed_query(self, text: str) -> List[float]:
        return [0.1] * self.size

    async def aembed_documents(self, texts: List[str]) -> List[List[float]]:
        return [[0.1] * self.size for _ in texts]

    async def aembed_query(self, text: str) -> List[float]:
        return [0.1] * self.size


def test_chunk_document() -> None:
    """Tests chunking document text into chunks and adding metadata."""
    text = "Line A\n" * 100  # large text
    metadata = {"source_type": "service_manual", "filename": "test.txt"}
    
    docs = chunk_document(text, metadata, chunk_size=100, chunk_overlap=20)
    
    assert len(docs) > 0
    assert docs[0].metadata["source_type"] == "service_manual"
    assert docs[0].metadata["filename"] == "test.txt"
    assert "chunk_index" in docs[0].metadata
    assert "ingested_at" in docs[0].metadata


@pytest.mark.asyncio
async def test_ingest_and_retrieve_qdrant() -> None:
    """Tests loading documents into Qdrant in-memory and retrieving with metadata filtering."""
    # 1. Initialize mock embeddings & in-memory store
    mock_embed = MockEmbeddings()
    
    with patch("app.rag.service.get_embeddings_pipeline", return_value=mock_embed):
        vector_store = init_qdrant_vector_store(collection_name="test_collection")
        assert isinstance(vector_store, QdrantVectorStore)
        
        # 2. Ingest test documents
        doc_a_text = "The coolant temperature limit for Tesla Model 3 is 95C."
        doc_a_meta = {"source_type": "service_manual", "filename": "model3_specs.txt"}
        
        doc_b_text = "OBD code P0300 represents Engine Misfire Detected."
        doc_b_meta = {"source_type": "obd", "filename": "obd_codes.txt"}
        
        await ingest_document(doc_a_text, doc_a_meta, vector_store)
        await ingest_document(doc_b_text, doc_b_meta, vector_store)
        
        # 3. Retrieve without filters
        results_all = await retrieve_context("coolant temperature", vector_store, k=2)
        assert len(results_all) == 2
        
        # 4. Retrieve with metadata filters (service_manual)
        results_manual = await retrieve_context(
            "coolant", 
            vector_store, 
            k=2, 
            filters={"source_type": "service_manual"}
        )
        assert len(results_manual) == 1
        assert results_manual[0].metadata["filename"] == "model3_specs.txt"
        assert "Tesla Model 3 is 95C" in results_manual[0].page_content
        
        # 5. Retrieve with metadata filters (obd)
        results_obd = await retrieve_context(
            "coolant", 
            vector_store, 
            k=2, 
            filters={"source_type": "obd"}
        )
        assert len(results_obd) == 1
        assert results_obd[0].metadata["filename"] == "obd_codes.txt"
        assert "Engine Misfire" in results_obd[0].page_content


@pytest.mark.asyncio
async def test_rag_service_citations() -> None:
    """Tests the full RAG query pipeline including inline citation generation."""
    mock_embed = MockEmbeddings()
    
    with patch("app.rag.service.get_embeddings_pipeline", return_value=mock_embed):
        vector_store = init_qdrant_vector_store(collection_name="test_citations")
        assert isinstance(vector_store, QdrantVectorStore)
        
        # Ingest docs
        await ingest_document(
            "The coolant temperature limit for Tesla Model 3 is 95C.",
            {"source_type": "service_manual", "filename": "model3_specs.txt", "page_number": 42},
            vector_store
        )
        await ingest_document(
            "Engine misfire is mapped to P0300.",
            {"source_type": "obd", "filename": "obd_codes.txt"},
            vector_store
        )

        # Mock LLM response citing block [1]
        mock_llm = MagicMock(spec=ChatOllama)
        mock_response = MagicMock()
        mock_response.content = "For the Tesla Model 3, the coolant limit is 95C [1]. There was no OBD mismatch reported."
        mock_llm.ainvoke = AsyncMock(return_value=mock_response)

        service = RAGService(vector_store, mock_llm)
        query_response = await service.query("What is the coolant limit?", filters={"source_type": "service_manual"})

        assert isinstance(query_response, RAGQueryResponse)
        assert "coolant limit is 95C [1]" in query_response.answer
        
        # Verify citations were extracted and resolved
        assert len(query_response.citations) == 1
        citation = query_response.citations[0]
        assert citation.id == 1
        assert citation.filename == "model3_specs.txt"
        assert citation.source_type == "service_manual"
        assert citation.page_number == 42
        assert "coolant temperature limit" in citation.snippet
