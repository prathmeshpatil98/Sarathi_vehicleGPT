from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Set


class MetadataExtractor:
    """
    Service responsible for extracting metadata summaries and statistics
    from parsed telemetry logs and network configurations.
    """

    @staticmethod
    def extract_log_summary(normalized_signals: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Aggregates summary statistics from normalized signal readings.
        Computes start time, end time, duration, record count, and unique signals.
        """
        if not normalized_signals:
            return {
                "start_time": None,
                "end_time": None,
                "duration_seconds": 0.0,
                "total_records": 0,
                "unique_signal_count": 0,
                "signal_names": []
            }

        # 1. Find timestamps min/max
        timestamps = [r["timestamp"] for r in normalized_signals]
        start_time = min(timestamps)
        end_time = max(timestamps)
        duration = (end_time - start_time).total_seconds()

        # 2. Gather unique signals
        signal_names: Set[str] = {r["name"] for r in normalized_signals}

        return {
            "start_time": start_time,
            "end_time": end_time,
            "duration_seconds": duration,
            "total_records": len(normalized_signals),
            "unique_signal_count": len(signal_names),
            "signal_names": sorted(list(signal_names))
        }

    @staticmethod
    def extract_dbc_summary(signal_definitions: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Summarizes parsed DBC definitions: total message count, signal count, units.
        """
        if not signal_definitions:
            return {
                "total_signals": 0,
                "unique_units": []
            }

        units: Set[str] = {s["unit"] for s in signal_definitions if s.get("unit")}

        return {
            "total_signals": len(signal_definitions),
            "unique_units": sorted(list(units))
        }
