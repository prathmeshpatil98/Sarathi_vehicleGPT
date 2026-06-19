class IngestionError(Exception):
    """Base exception for all ingestion-related errors."""
    pass


class ValidationError(IngestionError):
    """Raised when file validation (extension, size, schema, MIME) fails."""
    pass


class ParserError(IngestionError):
    """Raised when parsing fails due to malformed file structure or data type issues."""
    pass


class NormalizationError(IngestionError):
    """Raised when signal values or timestamps cannot be normalized to system standard."""
    pass


class StorageError(IngestionError):
    """Raised when writing parsed signals or metadata to database fails."""
    pass
