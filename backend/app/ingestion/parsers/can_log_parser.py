from datetime import datetime, timezone
import os
import tempfile
from typing import Any, List, Dict, Union, BinaryIO, Optional
import can
import cantools

from app.ingestion.parsers.base import BaseParser
from app.ingestion.exceptions import ParserError


class CanLogParser(BaseParser):
    """
    Parses ASC (ASCII text) and BLF (Binary Logging Format) CAN logs using python-can.
    Decodes the raw CAN frame payloads using a DBC network definition file if provided.
    """

    def parse(self, file_source: Union[str, BinaryIO], **kwargs: Any) -> List[Dict[str, Any]]:
        """
        Parses CAN logs.
        Keyword Arguments:
            dbc_content (str): The ASCII text of a DBC file to decode CAN frames.
            dbc_path (str): The file path of a DBC file.
            dbc_db (cantools.database.Database): Already loaded cantools Database object.
        """
        dbc_db: Optional[cantools.database.Database] = kwargs.get("dbc_db")
        dbc_content: Optional[str] = kwargs.get("dbc_content")
        dbc_path: Optional[str] = kwargs.get("dbc_path")
        
        # Load DBC if text content or file path is provided instead of loaded DB
        if not dbc_db:
            try:
                if dbc_content:
                    dbc_db = cantools.database.load_string(dbc_content)
                elif dbc_path:
                    dbc_db = cantools.database.load_file(dbc_path)
            except Exception as e:
                raise ParserError(f"Failed to load DBC decoder for CAN log: {str(e)}") from e

        temp_file_path = None
        
        try:
            # 1. python-can log readers require file paths, so write binary stream to temp file if needed
            if isinstance(file_source, str):
                log_path = file_source
            else:
                # Deduce extension from filename in kwargs if available
                filename = kwargs.get("filename", "log.blf")
                suffix = "." + filename.split(".")[-1].lower() if "." in filename else ".blf"
                
                # Write stream to a temporary file
                with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as temp_file:
                    temp_file.write(file_source.read())
                    temp_file_path = temp_file.name
                # Reset stream pointer
                file_source.seek(0)
                log_path = temp_file_path

            # 2. Instantiate python-can log reader
            # python-can't LogReader automatically detects ASC vs BLF based on extension/header
            records: List[Dict[str, Any]] = []
            
            try:
                reader = can.LogReader(log_path)
            except Exception as e:
                raise ParserError(f"python-can failed to open log file: {str(e)}") from e

            # 3. Read and decode frames
            start_time_offset = None
            
            for msg in reader:
                # Capture log timestamps. Msg.timestamp is usually epoch or relative
                # Normalize relative timestamps to datetime offset or keep as float epoch
                # We will store raw float epoch or translate to datetime string
                records_at_timestamp = []

                if dbc_db:
                    try:
                        # Decode message signals using the DBC
                        decoded = dbc_db.decode_message(msg.arbitration_id, msg.data)
                        for sig_name, sig_value in decoded.items():
                            # We only store numerical telemetry signals in our DB Double column
                            if isinstance(sig_value, (int, float)):
                                records_at_timestamp.append({
                                    "timestamp": msg.timestamp,
                                    "name": sig_name,
                                    "value": float(sig_value)
                                })
                            elif isinstance(sig_value, bool):
                                records_at_timestamp.append({
                                    "timestamp": msg.timestamp,
                                    "name": sig_name,
                                    "value": 1.0 if sig_value else 0.0
                                })
                            # Strings/enums could be skipped or mapped if categorical choices exist
                    except KeyError:
                        # Arbitration ID not defined in DBC, skip decoding
                        pass
                    except Exception:
                        # Malformed frame payload data for the message, skip frame
                        pass
                
                # Fallback: if no DBC or if message was not decoded, log as raw hex identifier
                if not records_at_timestamp:
                    # Parse simple integer value from data bytes
                    val = float(int.from_bytes(msg.data, "big")) if msg.data else 0.0
                    records_at_timestamp.append({
                        "timestamp": msg.timestamp,
                        "name": f"CAN_Msg_0x{msg.arbitration_id:X}",
                        "value": val
                    })

                records.extend(records_at_timestamp)

            reader.stop()
            return records

        finally:
            # Clean up temporary file if created
            if temp_file_path and os.path.exists(temp_file_path):
                try:
                    os.remove(temp_file_path)
                except Exception:
                    pass
