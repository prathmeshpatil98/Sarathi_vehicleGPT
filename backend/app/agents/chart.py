import os
import json
import logging
from typing import Dict, List, Any, Optional
import numpy as np
from pydantic import BaseModel, Field
from langchain_core.messages import SystemMessage, HumanMessage
from langchain_ollama import ChatOllama

from app.agents.contracts import AgentContract
from app.agents.state import AgentState

logger = logging.getLogger(__name__)

OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3:8b")
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")


class KPIItem(BaseModel):
    """
    Key performance indicator extracted from vehicle dataset.
    """
    metric: str = Field(description="Name of the metric (e.g. Max Engine Speed, Average Voltage).")
    value: str = Field(description="Calculated value as string.")
    unit: Optional[str] = Field(default=None, description="Measurement unit.")
    trend_direction: Optional[str] = Field(default=None, description="Trend direction: Upward, Downward, Stable.")
    change_percent: Optional[float] = Field(default=None, description="Percentage change from start to end.")


class AnomalyItem(BaseModel):
    """
    An individual telemetry reading flag representing a risk.
    """
    signal: str = Field(description="Signal name (e.g. coolant_temperature).")
    timestamp: str = Field(description="ISO-8601 timestamp.")
    value: float = Field(description="Numeric value recorded.")
    reason: str = Field(description="Validation warning reason.")
    severity: str = Field(description="Low, Medium, High, Critical.")


class ChartGenerationSchema(BaseModel):
    """
    Structured output defining the selected visualization layout and extracted KPI stats.
    """
    visualization_type: str = Field(description="Optimal Plotly chart: line_chart, bar_chart, scatter_plot, histogram, gauge_chart.")
    chart_configuration: Dict[str, Any] = Field(description="Plotly layout config, titles, trace configurations.")
    kpis: List[KPIItem] = Field(default_factory=list)
    insights: List[str] = Field(default_factory=list)
    anomalies: List[AnomalyItem] = Field(default_factory=list)
    recommendations: List[str] = Field(default_factory=list)


CHART_SYSTEM_PROMPT = """
You are an expert Automotive Data Visualization Architect.
Analyze the provided vehicle telemetry dataset statistics and metadata, select the best Plotly visualization style, and build the chart configuration.

**STRICT RULES**:
1. You MUST ONLY use the actual signals and statistics provided. Do NOT fabricate numbers, dates, or events.
2. Select one of the visualization types: line_chart, bar_chart, scatter_plot, histogram, gauge_chart.
3. Build a 'chart_configuration' dictionary representing mapping parameters. E.g.
   {
     "x_column": "timestamp",
     "y_columns": ["value"],
     "title": "Engine RPM Over Time",
     "labels": {"value": "RPM", "timestamp": "Time"},
     "template": "plotly_dark"
   }
4. Synthesize data-backed insights, anomalies, and recommendations.

You MUST return a structured JSON response matching ChartGenerationSchema.
"""

CHART_USER_PROMPT = """
Dataset Statistics Summary:
{stats_summary}

Sample Telemetry Records (first 10 rows):
{sample_rows}

Generate the visualization and insights JSON.
"""


class ChartGenerationAgent(AgentContract):
    """
    Chart Generation Agent that analyzes database query outputs,
    extracts statistics/anomalies in Python, and calls Ollama to select
    visualizations and layout properties.
    """

    @property
    def name(self) -> str:
        return "chart_generation_agent"

    def _calculate_python_stats(self, rows: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Extract statistical summaries and anomalies from the dataset rows programmatically.
        Guarantees accuracy and avoids LLM hallucinating averages/max/min.
        """
        if not rows:
            return {"kpis": [], "anomalies": []}

        # Try to identify numeric columns
        sample = rows[0]
        numeric_keys = []
        for k, v in sample.items():
            if isinstance(v, (int, float)) and not isinstance(v, bool) and k not in ("id", "vehicle_id", "upload_id"):
                numeric_keys.append(k)

        # Fallback to 'value' if present
        if "value" in sample and "value" not in numeric_keys:
            try:
                float(sample["value"])
                numeric_keys.append("value")
            except (ValueError, TypeError):
                pass

        kpis = []
        anomalies = []

        # Find timestamps
        time_key = None
        for k in ("timestamp", "created_at", "time"):
            if k in sample:
                time_key = k
                break

        for key in numeric_keys:
            try:
                values = [float(r[key]) for r in rows if r.get(key) is not None]
                if not values:
                    continue

                val_min = min(values)
                val_max = max(values)
                val_avg = sum(values) / len(values)
                val_std = float(np.std(values)) if len(values) > 1 else 0.0

                # Determine trend
                trend = "Stable"
                pct_change = 0.0
                if len(values) > 1:
                    first = values[-1]  # oldest if sorted newest-first
                    last = values[0]    # newest
                    if first != 0:
                        pct_change = ((last - first) / abs(first)) * 100
                        if pct_change > 5.0:
                            trend = "Upward"
                        elif pct_change < -5.0:
                            trend = "Downward"

                # Standard automotive thresholds for warnings
                unit = ""
                # Try to guess unit/metadata
                signal_name = rows[0].get("name", key) if "name" in rows[0] else key
                signal_name_lower = str(signal_name).lower()
                
                if "rpm" in signal_name_lower:
                    unit = "RPM"
                    if val_max > 4500.0:
                        anomalies.append(AnomalyItem(
                            signal=str(signal_name),
                            timestamp=str(rows[values.index(val_max)].get(time_key or "timestamp", "unknown")),
                            value=val_max,
                            reason="Engine RPM exceeded normal cruising limit (4500 RPM)",
                            severity="High"
                        ))
                elif "temp" in signal_name_lower or "coolant" in signal_name_lower:
                    unit = "°C"
                    if val_max > 105.0:
                        anomalies.append(AnomalyItem(
                            signal=str(signal_name),
                            timestamp=str(rows[values.index(val_max)].get(time_key or "timestamp", "unknown")),
                            value=val_max,
                            reason="Coolant temperature indicates engine overheating (>105°C)",
                            severity="Critical"
                        ))
                elif "volt" in signal_name_lower or "batt" in signal_name_lower:
                    unit = "V"
                    if val_min < 11.5:
                        anomalies.append(AnomalyItem(
                            signal=str(signal_name),
                            timestamp=str(rows[values.index(val_min)].get(time_key or "timestamp", "unknown")),
                            value=val_min,
                            reason="Low system battery voltage level (<11.5V)",
                            severity="High"
                        ))
                elif "speed" in signal_name_lower:
                    unit = "km/h"
                    if val_max > 130.0:
                        anomalies.append(AnomalyItem(
                            signal=str(signal_name),
                            timestamp=str(rows[values.index(val_max)].get(time_key or "timestamp", "unknown")),
                            value=val_max,
                            reason="Vehicle speed warning - exceeded speed limit (130 km/h)",
                            severity="Medium"
                        ))

                # Add KPIs
                kpis.append(KPIItem(
                    metric=f"Average {signal_name.replace('_', ' ').title()}",
                    value=f"{val_avg:.2f}",
                    unit=unit,
                    trend_direction=trend,
                    change_percent=round(pct_change, 2)
                ))
                kpis.append(KPIItem(
                    metric=f"Maximum {signal_name.replace('_', ' ').title()}",
                    value=f"{val_max:.2f}",
                    unit=unit
                ))
                kpis.append(KPIItem(
                    metric=f"Minimum {signal_name.replace('_', ' ').title()}",
                    value=f"{val_min:.2f}",
                    unit=unit
                ))

            except Exception as e:
                logger.warning("Could not calculate stats for key %s: %s", key, str(e))

        return {"kpis": kpis, "anomalies": anomalies}

    async def generate_spec(self, query_data: List[Dict[str, Any]], intent: Optional[str] = None) -> ChartGenerationSchema:
        """
        Takes rows from a query result, extracts KPIs/anomalies in python,
        calls ChatOllama to determine visualization and returns structured configuration.
        """
        if not query_data:
            return ChartGenerationSchema(
                visualization_type="bar_chart",
                chart_configuration={"title": "No Data Available"},
                kpis=[],
                insights=["No records found in database query."],
                anomalies=[],
                recommendations=[]
            )

        # 1. Compute python stats directly to ensure math correctness
        calc_results = self._calculate_python_stats(query_data)
        kpis = calc_results["kpis"]
        anomalies = calc_results["anomalies"]

        # Formulate statistics representation
        stats_summary = {
            "total_records": len(query_data),
            "kpis": [k.model_dump() for k in kpis],
            "anomalies": [a.model_dump() for a in anomalies],
            "inferred_intent": intent or "telemetry_exploration"
        }

        sample_rows = query_data[:10]

        try:
            llm = ChatOllama(
                model=OLLAMA_MODEL,
                base_url=OLLAMA_BASE_URL,
                temperature=0.0
            )
            structured_llm = llm.with_structured_output(ChartGenerationSchema)

            logger.info("Calling ChartGenerationAgent LLM for visualization decisions")
            output = await structured_llm.ainvoke([
                SystemMessage(content=CHART_SYSTEM_PROMPT),
                HumanMessage(content=CHART_USER_PROMPT.format(
                    stats_summary=json.dumps(stats_summary, indent=2),
                    sample_rows=json.dumps(sample_rows, indent=2)
                ))
            ])

            # Merge programmatic KPIs and anomalies to make sure LLM hasn't stripped or hallucinated
            output_schema = ChartGenerationSchema(**output) if isinstance(output, dict) else output
            
            # Use programmatic statistics as source of truth for numerical KPIs
            if kpis:
                output_schema.kpis = kpis
            if anomalies:
                output_schema.anomalies = anomalies

            return output_schema

        except Exception as e:
            logger.error("Failed to generate chart specification using LLM: %s. Using Python Fallback.", str(e))
            # Programmatic Fallback: ensure UI never crashes and remains high-quality
            sample = query_data[0]
            x_col = "timestamp" if "timestamp" in sample else ("created_at" if "created_at" in sample else list(sample.keys())[0])
            y_col = "value" if "value" in sample else ("val" if "val" in sample else [k for k in sample.keys() if k != x_col][0])
            
            title = f"{str(y_col).title()} vs {str(x_col).title()}"
            
            return ChartGenerationSchema(
                visualization_type="line_chart" if "timestamp" in x_col or "time" in x_col else "bar_chart",
                chart_configuration={
                    "x_column": x_col,
                    "y_columns": [y_col],
                    "title": title,
                    "labels": {y_col: str(y_col).title(), x_col: str(x_col).title()},
                    "template": "plotly_dark"
                },
                kpis=kpis,
                insights=[f"Signal {y_col} telemetry dataset loaded with {len(query_data)} data rows."],
                anomalies=anomalies,
                recommendations=["Perform periodic standard maintenance checks on critical components."]
            )

    async def call(self, state: AgentState) -> Dict[str, Any]:
        """
        LangGraph diagnostic graph integration node.
        """
        logger.info("LangGraph Node: chart_generation")
        telemetry = state.get("telemetry_summary", {}).get("signals", [])
        
        try:
            chart_spec = await self.generate_spec(telemetry, intent="diagnostic_diagnose")
            return {
                "chart_spec": chart_spec.model_dump() if hasattr(chart_spec, "model_dump") else chart_spec,
                "current_step": "chart_generation"
            }
        except Exception as e:
            logger.error("Error in chart generation node: %s", str(e))
            return {
                "errors": [f"Chart specs generation failure: {str(e)}"],
                "current_step": "chart_generation"
            }
