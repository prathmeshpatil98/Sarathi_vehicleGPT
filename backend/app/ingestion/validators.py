import os
from typing import BinaryIO, Set
from app.ingestion.exceptions import ValidationError

ALLOWED_EXTENSIONS: Set[str] = {"csv", "json", "xlsx", "xls", "dbc", "asc", "blf"}

# Ingestion limits
MAX_TELEMETRY_SIZE_BYTES = 50 * 1024 * 1024  # 50 MB
MAX_DBC_SIZE_BYTES = 5 * 1024 * 1024        # 5 MB


class FileValidator:
    """
    Validates files uploaded for ingestion, ensuring security, size limits,
    and format signature verification.
    """
    
    @staticmethod
    def validate_metadata(filename: str, file_size: int) -> None:
        """
        Validates basic metadata (extension and file size) before reading content.
        """
        # Validate Extension
        ext = filename.split(".")[-1].lower() if "." in filename else ""
        if ext not in ALLOWED_EXTENSIONS:
            raise ValidationError(
                f"Unsupported file extension '{ext}'. Allowed extensions: {', '.join(sorted(ALLOWED_EXTENSIONS))}"
            )

        # Validate Size Limits
        if ext == "dbc":
            if file_size > MAX_DBC_SIZE_BYTES:
                raise ValidationError(
                    f"DBC database file exceeds maximum allowed size of {MAX_DBC_SIZE_BYTES / (1024 * 1024)}MB"
                )
        else:
            if file_size > MAX_TELEMETRY_SIZE_BYTES:
                raise ValidationError(
                    f"Telemetry log file exceeds maximum allowed size of {MAX_TELEMETRY_SIZE_BYTES / (1024 * 1024)}MB"
                )

    @staticmethod
    def validate_content_signature(filename: str, file_stream: BinaryIO) -> None:
        """
        Reads file headers/signatures (magic bytes) to prevent extension spoofing.
        Resets file stream position after reading.
        """
        ext = filename.split(".")[-1].lower() if "." in filename else ""
        
        # Read the first 4 bytes for magic signature checks
        header = file_stream.read(4)
        file_stream.seek(0)  # Always reset stream pointer
        
        if len(header) == 0:
            raise ValidationError("File content is empty.")

        # Vector BLF files start with "LOGG" signature
        if ext == "blf" and header != b"LOGG":
            raise ValidationError("Invalid binary structure. File is not a valid Vector BLF log.")

        # Vector ASC logs are text and typically start with date/timestamps or 'date'
        if ext == "asc" and not (header.startswith(b"date") or header.startswith(b"//") or header.startswith(b" ") or header[0:1].isdigit()):
            raise ValidationError("Invalid text structure. File is not a valid Vector ASC log.")

        # Excel (XLSX) files are ZIP archives starting with PK\x03\x04
        if ext == "xlsx" and header != b"PK\x03\x04":
            raise ValidationError("Invalid spreadsheet structure. File is not a valid Excel (.xlsx) file.")

        # DBC files typically start with 'VERSION' or 'NS_' or double slashes
        if ext == "dbc" and not (header.startswith(b"VERSION") or header.startswith(b"NS_") or header.startswith(b"BS_") or header.startswith(b"//") or header.strip().startswith(b"VERSION")):
            raise ValidationError("Invalid DBC database file structure.")
            
        # JSON validation: first char should be '{' or '[' (ignoring whitespace)
        if ext == "json":
            stripped_header = header.strip()
            if len(stripped_header) > 0 and stripped_header[0:1] not in (b"{", b"["):
                raise ValidationError("Invalid JSON document structure.")
