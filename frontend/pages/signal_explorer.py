import streamlit as st
import pandas as pd
import plotly.express as px
from utils.api import VehicleGPTAPI
from utils.styles import inject_premium_styles

def show_signal_explorer():
    """
    Renders the Signal Explorer interface. Allows technicians to query the vehicle database
    using natural language and visualize telemetry metrics using interactive Plotly charts.
    """
    inject_premium_styles()
    api = VehicleGPTAPI()

    # Header
    st.markdown(
        """
        <div class="header-banner">
            <h1 style="margin:0;"><span class="pulsing-dot" style="background-color:#38bdf8;"></span>Signal Explorer & Telemetry Analytics</h1>
            <p style="margin:5px 0 0 0; color:#94a3b8;">Query and explore numerical telemetry streams using natural language instructions. No SQL required.</p>
        </div>
        """,
        unsafe_allow_html=True
    )

    st.markdown('<div class="glass-card">', unsafe_allow_html=True)
    st.subheader("Query Telemetry Database")
    st.write("Enter your query below. The Query Planner Agent will formulate logical retrieval plans to fetch the relevant vehicle records.")
    
    question = st.text_input(
        "Natural Language Telemetry Query",
        placeholder="e.g. Show me signals for vehicle id X, or List average speed across all signals.",
        help="Type a questions about signals, fault codes, uploads, or reports in the database."
    )
    
    query_btn = st.button("Analyze & Run Query", type="primary", use_container_width=True)
    st.markdown('</div>', unsafe_allow_html=True)

    if query_btn:
        if not question:
            st.error("Please enter a query question.")
        else:
            with st.spinner("Compiling query plan and executing database operations..."):
                result = api.query_signals(question)
                
                if result["success"]:
                    data = result["data"]
                    success = data.get("success", False)
                    explanation = data.get("plan_explanation") or data.get("execution_explanation", "")
                    
                    if success:
                        st.success(f"Query executed successfully: {explanation}")
                        
                        # --- Automated Multi-Agent Visualization rendering ---
                        vis = data.get("visualization")
                        if vis:
                            st.markdown("### 📊 Automated Visual Intelligence")
                            
                            # 1. Render KPIs
                            kpis = vis.get("kpis", [])
                            if kpis:
                                st.markdown("#### Key Performance Indicators")
                                cols = st.columns(min(len(kpis), 3))
                                for idx, kpi in enumerate(kpis):
                                    col_idx = idx % len(cols)
                                    val_str = f"{kpi.get('value')} {kpi.get('unit') or ''}".strip()
                                    trend = kpi.get("trend_direction")
                                    trend_arrow = ""
                                    if trend == "Upward":
                                        trend_arrow = " ↗️"
                                    elif trend == "Downward":
                                        trend_arrow = " ↘️"
                                    elif trend == "Stable":
                                        trend_arrow = " ➡️"
                                    
                                    cols[col_idx].metric(
                                        label=kpi.get("metric"),
                                        value=val_str + trend_arrow,
                                        delta=f"{kpi.get('change_percent')}%" if kpi.get("change_percent") else None
                                    )
                            
                            # 2. Render Plotly Chart
                            chart_config = vis.get("chart_configuration", {})
                            vis_type = vis.get("visualization_type", "line_chart")
                            
                            # Get raw rows from the execution results to plot
                            exec_res = data.get("query_result", {})
                            step_results = exec_res.get("step_results", [])
                            
                            target_rows = []
                            for step in reversed(step_results):
                                if isinstance(step.get("results"), list) and len(step.get("results")) > 0:
                                    target_rows = step.get("results")
                                    break
                                    
                            if target_rows and chart_config:
                                df = pd.DataFrame(target_rows)
                                x_col = chart_config.get("x_column")
                                y_cols = chart_config.get("y_columns", [])
                                title = chart_config.get("title", "Automated Chart")
                                labels = chart_config.get("labels", {})
                                
                                if x_col in df.columns and any(y in df.columns for y in y_cols):
                                    # Ensure sorted by X if it's timestamp
                                    if x_col.lower() in ["timestamp", "time", "created_at"]:
                                        df[x_col] = pd.to_datetime(df[x_col], errors="ignore")
                                        df = df.sort_values(by=x_col)
                                        
                                    st.markdown(f'<div class="glass-card">', unsafe_allow_html=True)
                                    try:
                                        fig = None
                                        y_target = y_cols[0] if y_cols else None
                                        
                                        if vis_type == "line_chart":
                                            fig = px.line(df, x=x_col, y=y_target, title=title, labels=labels, template="plotly_dark")
                                        elif vis_type == "scatter_plot":
                                            fig = px.scatter(df, x=x_col, y=y_target, title=title, labels=labels, template="plotly_dark")
                                        elif vis_type == "bar_chart":
                                            fig = px.bar(df, x=x_col, y=y_target, title=title, labels=labels, template="plotly_dark")
                                        elif vis_type == "histogram":
                                            fig = px.histogram(df, x=y_target, title=title, labels=labels, template="plotly_dark")
                                            
                                        if fig:
                                            fig.update_layout(
                                                paper_bgcolor="rgba(0,0,0,0)",
                                                plot_bgcolor="rgba(0,0,0,0)",
                                                font_family="Inter",
                                                title_font_family="Outfit"
                                            )
                                            st.plotly_chart(fig, use_container_width=True)
                                    except Exception as plot_err:
                                        st.warning(f"Could not render automated chart: {str(plot_err)}")
                                    st.markdown('</div>', unsafe_allow_html=True)
                            
                            # 3. Render Anomalies
                            anomalies = vis.get("anomalies", [])
                            if anomalies:
                                st.markdown("#### ⚠️ Flagged Telemetry Anomalies")
                                for anom in anomalies:
                                    severity = anom.get("severity", "Medium").upper()
                                    alert_style = "badge-critical" if severity in ("HIGH", "CRITICAL") else "badge-warning"
                                    st.markdown(
                                        f"""
                                        <div class="glass-card" style="border-left: 4px solid {'#ef4444' if severity in ('HIGH', 'CRITICAL') else '#f59e0b'}; margin-bottom: 10px;">
                                            <div style="display:flex; justify-content:space-between; align-items:center;">
                                                <strong style="color:#f8fafc;">Signal: `{anom.get('signal')}`</strong>
                                                <span class="{alert_style}">{severity}</span>
                                            </div>
                                            <div style="font-size:14px; color:#cbd5e1; margin-top:5px;">{anom.get('reason')}</div>
                                            <div style="font-size:12px; color:#64748b; margin-top:5px;">Recorded Value: {anom.get('value')} at {anom.get('timestamp')}</div>
                                        </div>
                                        """,
                                        unsafe_allow_html=True
                                    )
                                    
                            # 4. Render Insights & Recommendations
                            col_ins, col_rec = st.columns(2)
                            with col_ins:
                                st.markdown('<div class="glass-card" style="height: 100%;">', unsafe_allow_html=True)
                                st.markdown("<h4 style='margin-top:0; color:#00f2fe;'>AI Synthesis Insights</h4>", unsafe_allow_html=True)
                                insights = vis.get("insights", [])
                                if insights:
                                    for ins in insights:
                                        st.markdown(f"- 💡 {ins}")
                                else:
                                    st.write("*No insights synthesized.*")
                                st.markdown('</div>', unsafe_allow_html=True)
                                
                            with col_rec:
                                st.markdown('<div class="glass-card" style="height: 100%;">', unsafe_allow_html=True)
                                st.markdown("<h4 style='margin-top:0; color:#00f2fe;'>Remediation Guidelines</h4>", unsafe_allow_html=True)
                                recs = vis.get("recommendations", [])
                                if recs:
                                    for rec in recs:
                                        st.markdown(f"- 🔧 **{rec}**")
                                else:
                                    st.write("*No action recommendations available.*")
                                st.markdown('</div>', unsafe_allow_html=True)
                            
                            st.markdown("---")
                        
                        # --- Display Raw step results expander ---
                        st.markdown("### 📋 Database Execution Logs")
                        query_result = data.get("query_result", {})
                        step_results = query_result.get("step_results", [])
                        
                        for i, step in enumerate(step_results):
                            step_index = step.get("step_index", i)
                            entity = step.get("entity", "").upper()
                            op = step.get("operation", "").upper()
                            count = step.get("count", 0)
                            res = step.get("results")

                            with st.expander(f"📋 Step {step_index}: {op} on {entity} (Returned {count} records)", expanded=(vis is None and i==len(step_results)-1)):
                                if res is None:
                                    st.write("No data returned.")
                                elif isinstance(res, list):
                                    if not res:
                                        st.write("Returned empty list.")
                                    else:
                                        df = pd.DataFrame(res)
                                        st.dataframe(df, use_container_width=True)
                                else:
                                    st.markdown(f"**Value**: `{res}`")
                                    
                    else:
                        st.error("Query Planner compilation error:")
                        for err in data.get("errors", []):
                            st.write(f"- {err}")
                else:
                    st.error(f"Query Pipeline execution failed: {result['error']}")
