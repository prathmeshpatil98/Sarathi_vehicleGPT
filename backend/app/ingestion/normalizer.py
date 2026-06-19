from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
import pandas as pd

from app.ingestion.exceptions import NormalizationError


class NormalizerService:
    """
    Normalizes raw parsing outputs into standardized database-ready models.
    Converts timestamps to timezone-aware UTC datetimes and casts signals values to floats.
    """

    @staticmethod
    def normalize_signals(
        raw_records: List[Dict[str, Any]], 
        log_start_time: Optional[datetime] = None
    ) -> List[Dict[str, Any]]:
        """
        Normalizes a list of parsed signal dictionary readings.
        
        Args:
            raw_records: Raw dictionaries containing 'timestamp', 'name', and 'value'.
            log_start_time: An optional timezone-aware datetime baseline. If timestamps in the log
                            are relative offsets (like 12.345s since boot), they are added to this baseline.
        """
        normalized: List[Dict[str, Any]] = []
        
        # Ensure log start time is timezone-aware
        if log_start_time and log_start_time.tzinfo is None:
            log_start_time = log_start_time.replace(tzinfo=timezone.utc)
            
        for i, rec in enumerate(raw_records):
            try:
                raw_time = rec.get("timestamp")
                raw_name = rec.get("name")
                raw_val = rec.get("value")

                if raw_time is None or raw_name is None or raw_val is None:
                    continue  # skip records with missing fields

                # 1. Normalize name: trim whitespace, ensure string
                norm_name = str(raw_name).strip()
                if not norm_name:
                    continue

                # 2. Normalize value: cast to float
                try:
                    norm_val = float(raw_val)
                except (ValueError, TypeError) as e:
                    raise NormalizationError(
                        f"Failed to cast value '{raw_val}' of signal '{norm_name}' to float at record index {i}."
                    ) from e

                # 3. Normalize timestamp
                norm_time = None
                
                # Check if raw timestamp is already a datetime object
                if isinstance(raw_time, datetime):
                    norm_time = raw_time
                elif isinstance(raw_time, (int, float)):
                    # Float/int can be relative offset (e.g. 12.345) or Epoch (e.g. 1718715000)
                    # We treat values below 100,000,000 as relative offsets if start time is provided
                    if log_start_time and raw_time < 100_000_000:
                        norm_time = datetime.fromtimestamp(log_start_time.timestamp() + raw_time, tz=timezone.utc)
                    else:
                        # Otherwise, treat as Unix Epoch timestamp
                        norm_time = datetime.fromtimestamp(raw_time, tz=timezone.utc)
                else:
                    # String formats: parse using pandas or standard library
                    try:
                        parsed_dt = pd.to_datetime(raw_time)
                        # Convert to timezone aware datetime
                        if parsed_dt.tzinfo is None:
                            norm_time = parsed_dt.to_pydatetime().replace(tzinfo=timezone.utc)
                        else:
                            norm_time = parsed_dt.to_pydatetime().astimezone(timezone.utc)
                    except Exception as e:
                        raise NormalizationError(
                            f"Could not parse date string '{raw_time}' at record index {i}."
                        ) from e

                # Final guard: ensure timezone-aware UTC datetime
                if norm_time.tzinfo is None:
                    norm_time = norm_time.replace(tzinfo=timezone.utc)
                else:
                    norm_time = norm_time.astimezone(timezone.utc)

                normalized.append({
                    "timestamp": norm_time,
                    "name": norm_name,
                    "value": norm_val
                })

            except NormalizationError:
                raise
            except Exception as e:
                raise NormalizationError(f"Unexpected normalization error at record index {i}: {str(e)}") from e

        return normalized
