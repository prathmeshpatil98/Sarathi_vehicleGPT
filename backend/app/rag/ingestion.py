import os
import logging
from datetime import datetime, timezone
from typing import Dict, List, Optional, Any
from qdrant_client import QdrantClient
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_qdrant import QdrantVectorStore

logger = logging.getLogger(__name__)


def chunk_document(
    text: str, 
    metadata: Dict[str, Any], 
    chunk_size: int = 1000, 
    chunk_overlap: int = 200
) -> List[Document]:
    """
    Splits text contents into smaller overlapping chunks and attaches metadata.
    """
    if not text or not text.strip():
        return []

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        length_function=len
    )
    chunks = splitter.split_text(text)

    docs = []
    for idx, chunk in enumerate(chunks):
        chunk_metadata = metadata.copy()
        chunk_metadata["chunk_index"] = idx
        # Ensure timestamp is string for serialization safety
        if "ingested_at" not in chunk_metadata:
            chunk_metadata["ingested_at"] = datetime.now(timezone.utc).isoformat()
            
        docs.append(Document(page_content=chunk, metadata=chunk_metadata))

    return docs


async def ingest_document(
    text: str,
    metadata: Dict[str, Any],
    vector_store: QdrantVectorStore,
    chunk_size: int = 1000,
    chunk_overlap: int = 200
) -> List[str]:
    """
    Chunks document text and indexes it into the Qdrant vector store.
    Uses synchronous upsert under the hood if running on QdrantLocal to bypass async limitations.
    """
    docs = chunk_document(text, metadata, chunk_size, chunk_overlap)
    if not docs:
        return []
        
    client_name = vector_store.client._client.__class__.__name__
    if client_name == "QdrantLocal":
        # Run sync since local client does not support async additions
        return vector_store.add_documents(docs)
    else:
        return await vector_store.aadd_documents(docs)


async def ingest_directory(
    directory_path: str,
    vector_store: QdrantVectorStore,
    source_type: str,
    chunk_size: int = 1000,
    chunk_overlap: int = 200
) -> Dict[str, int]:
    """
    Crawls a target directory, parsing all text/markdown files and indexing them.
    Returns a dict mapping filenames to count of chunks ingested (or -1 on error).
    """
    if not os.path.exists(directory_path) or not os.path.isdir(directory_path):
        logger.error("Ingestion directory does not exist: %s", directory_path)
        raise ValueError(f"Directory path '{directory_path}' is not a valid directory.")

    results = {}
    for filename in os.listdir(directory_path):
        file_path = os.path.join(directory_path, filename)
        
        # Only parse text files, markdown, JSON configuration/documentation files
        if os.path.isfile(file_path) and filename.endswith((".txt", ".md", ".json", ".csv")):
            try:
                with open(file_path, "r", encoding="utf-8") as f:
                    content = f.read()

                metadata = {
                    "source_type": source_type,
                    "filename": filename,
                    "ingested_at": datetime.now(timezone.utc).isoformat()
                }

                client_name = vector_store.client._client.__class__.__name__
                docs = chunk_document(content, metadata, chunk_size, chunk_overlap)
                if docs:
                    if client_name == "QdrantLocal":
                        vector_store.add_documents(docs)
                    else:
                        await vector_store.aadd_documents(docs)
                    results[filename] = len(docs)
                else:
                    results[filename] = 0
            except Exception as e:
                logger.error("Failed to ingest file %s: %s", filename, str(e))
                results[filename] = -1

    return results
