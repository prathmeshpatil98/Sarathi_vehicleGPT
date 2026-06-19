from typing import Any, List, Dict, Union, BinaryIO
import cantools

from app.ingestion.parsers.base import BaseParser
from app.ingestion.exceptions import ParserError


class DBCParser(BaseParser):
    """
    Parses CAN Database (.dbc) files to extract network messages and signal definitions.
    Outputs a list of signal metadata configurations.
    """

    def parse(self, file_source: Union[str, BinaryIO], **kwargs: Any) -> List[Dict[str, Any]]:
        try:
            # 1. Load DBC database
            if isinstance(file_source, str):
                db = cantools.database.load_file(file_source)
            else:
                # Read stream content and decode to string
                content = file_source.read()
                # Reset stream pointer
                file_source.seek(0)
                
                text_content = content.decode("ascii", errors="ignore")
                db = cantools.database.load_string(text_content)

            # 2. Extract signals definitions
            definitions: List[Dict[str, Any]] = []
            
            for message in db.messages:
                for sig in message.signals:
                    # Infer data type from bit configuration
                    if sig.is_float:
                        data_type = "float"
                    elif sig.choices:
                        data_type = "string"  # choice maps to categorical string labels
                    elif sig.length == 1:
                        data_type = "boolean"
                    else:
                        data_type = "integer"

                    desc = sig.comment or f"CAN signal '{sig.name}' from message '{message.name}' (ID: 0x{message.frame_id:X})"
                    
                    definitions.append({
                        "name": sig.name,
                        "unit": sig.unit if sig.unit else None,
                        "data_type": data_type,
                        "description": desc
                    })

            return definitions

        except Exception as e:
            raise ParserError(f"Failed to parse DBC file: {str(e)}") from e
