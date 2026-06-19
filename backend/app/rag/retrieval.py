import logging
from typing import Dict, List, Optional, Any
from qdrant_client.http import models as qdrant_models
from langchain_qdrant import QdrantVectorStore
from langchain_core.documents import Document

logger = logging.getLogger(__name__)


def build_qdrant_filter(filter_dict: Optional[Dict[str, Any]]) -> Optional[qdrant_models.Filter]:
    """
    Compiles a simple key-value dictionary filter into a native Qdrant Filter object.
    Automatically prefixes metadata field names with 'metadata.' for LangChain compatibility.
    """
    if not filter_dict:
        return None

    must_conditions = []
    for key, val in filter_dict.items():
        field_path = f"metadata.{key}"
        if isinstance(val, list):
            # Matches any value in the provided list
            must_conditions.append(
                qdrant_models.FieldCondition(
                    key=field_path,
                    match=qdrant_models.MatchAny(any=val)
                )
            )
        else:
            # Matches exact single value
            must_conditions.append(
                qdrant_models.FieldCondition(
                    key=field_path,
                    match=qdrant_models.MatchValue(value=val)
                )
            )

    return qdrant_models.Filter(must=must_conditions)


async def retrieve_context(
    query: str,
    vector_store: QdrantVectorStore,
    k: int = 4,
    filters: Optional[Dict[str, Any]] = None
) -> List[Document]:
    """
    Performs similarity search on Qdrant and returns the top K matching chunks.
    Allows passing metadata filters.
    """
    qdrant_filter = build_qdrant_filter(filters)
    
    try:
        client_name = vector_store.client._client.__class__.__name__
        if client_name == "QdrantLocal":
            # Sync fallback for in-memory client
            return vector_store.similarity_search(
                query=query,
                k=k,
                filter=qdrant_filter
            )
        else:
            return await vector_store.asimilarity_search(
                query=query,
                k=k,
                filter=qdrant_filter
            )
    except Exception as e:
        logger.error("Error retrieving context from Qdrant: %s", str(e))
        return []
