import os
from langchain_ollama import OllamaEmbeddings

# Default Ollama embeddings configurations (overridable via environment)
OLLAMA_EMBED_MODEL = os.getenv("OLLAMA_EMBED_MODEL", "nomic-embed-text")
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")


def get_embeddings_pipeline() -> OllamaEmbeddings:
    """
    Initializes and returns a LangChain OllamaEmbeddings instance.
    """
    return OllamaEmbeddings(
        model=OLLAMA_EMBED_MODEL,
        base_url=OLLAMA_BASE_URL
    )
