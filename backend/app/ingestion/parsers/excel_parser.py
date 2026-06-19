from typing import Any, List, Dict, Union, BinaryIO
import pandas as pd

from app.ingestion.parsers.base import BaseParser
from app.ingestion.exceptions import ParserError


class ExcelParser(BaseParser):
    """
    Parses Excel (.xlsx, .xls) files containing telemetry logs.
    Supports tall format (timestamp, name, value) and wide format (timestamp, speed, etc.).
    """

    def parse(self, file_source: Union[str, BinaryIO], **kwargs: Any) -> List[Dict[str, Any]]:
        try:
            # Read first Excel sheet into DataFrame
            df = pd.read_excel(file_source, engine="openpyxl")
            
            if df.empty:
                return []

            # Normalize column names
            cols_lower = [str(c).lower() for c in df.columns]

            # 1. Identify Timestamp Column
            time_candidates = ["timestamp", "time", "t", "datetime", "date", "epoch"]
            time_col = None
            for cand in time_candidates:
                if cand in cols_lower:
                    time_col = df.columns[cols_lower.index(cand)]
                    break
            
            if not time_col:
                time_col = df.columns[0]

            # 2. Detect Format: Tall vs Wide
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

            # 3. Transform Data to Standard Format
            records: List[Dict[str, Any]] = []
            
            if is_tall:
                tall_df = df[[time_col, name_col, val_col]].copy()
                tall_df.columns = ["timestamp", "name", "value"]
                tall_df = tall_df.dropna(subset=["timestamp", "name"])
                records = tall_df.to_dict(orient="records")
            else:
                value_vars = [col for col in df.columns if col != time_col]
                
                if not value_vars:
                    raise ParserError("Excel file only contains a timestamp column with no signals.")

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
            raise ParserError(f"Failed to parse Excel file: {str(e)}") from e
