import json
from typing import Any, List, Dict, Union, BinaryIO
import pandas as pd

from app.ingestion.parsers.base import BaseParser
from app.ingestion.exceptions import ParserError


class JSONParser(BaseParser):
    """
    Parses JSON files containing telemetry logs.
    Supports list of logs, or dict wrapper with 'records', 'data', or 'signals' key.
    Supports tall format (timestamp, name, value) and wide format (timestamp, speed, etc.).
    """

    def parse(self, file_source: Union[str, BinaryIO], **kwargs: Any) -> List[Dict[str, Any]]:
        try:
            # 1. Read JSON content
            if hasattr(file_source, "read"):
                data = json.load(file_source)
            else:
                with open(file_source, "r", encoding="utf-8") as f:
                    data = json.load(f)

            # 2. Extract telemetry array if wrapped in a dict
            if isinstance(data, dict):
                for key in ["records", "data", "signals", "telemetry", "readings"]:
                    if key in data and isinstance(data[key], list):
                        data = data[key]
                        break

            if not isinstance(data, list):
                raise ParserError("JSON data must represent a list of objects or a dictionary containing a list of objects.")

            if not data:
                return []

            # 3. Load into Pandas DataFrame to process formats
            df = pd.DataFrame(data)

            # Normalize column names to lowercase for checking
            cols_lower = [str(c).lower() for c in df.columns]

            # Identify Timestamp Column
            time_candidates = ["timestamp", "time", "t", "datetime", "date", "epoch"]
            time_col = None
            for cand in time_candidates:
                if cand in cols_lower:
                    time_col = df.columns[cols_lower.index(cand)]
                    break
            
            if not time_col:
                time_col = df.columns[0]

            # Detect format: Tall vs Wide
            is_tall = False
            name_col = None
            val_col = None

            name_candidates = ["name", "signal", "signal_name", "key"]
            value_candidates = ["value", "val", "reading"]

            for cand in name_candidates:
                if cand in cols_lower:
                    name_col = df.columns[cols_lower.index(cand)]
                    break
            
            for cand in value_candidates:
                if cand in cols_lower:
                    val_col = df.columns[cols_lower.index(cand)]
                    break

            if name_col and val_col and name_col != time_col and val_col != time_col:
                is_tall = True

            records: List[Dict[str, Any]] = []
            
            if is_tall:
                tall_df = df[[time_col, name_col, val_col]].copy()
                tall_df.columns = ["timestamp", "name", "value"]
                tall_df = tall_df.dropna(subset=["timestamp", "name"])
                records = tall_df.to_dict(orient="records")
            else:
                value_vars = [col for col in df.columns if col != time_col]
                if not value_vars:
                    raise ParserError("JSON objects only contain a timestamp with no signals.")

                melted_df = pd.melt(
                    df,
                    id_vars=[time_col],
                    value_vars=value_vars,
                    var_name="name",
                    value_name="value"
                )
                melted_df = melted_df.dropna(subset=[time_col, "name", "value"])
                melted_df = melted_df.rename(columns={time_col: "timestamp"})
                records = melted_df.to_dict(orient="records")

            return records

        except Exception as e:
            raise ParserError(f"Failed to parse JSON file: {str(e)}") from e
