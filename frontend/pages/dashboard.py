import streamlit as st
from uuid import uuid4
from utils.api import VehicleGPTAPI
from utils.styles import inject_premium_styles

def show_dashboard():
    """
    Renders the technician command center dashboard containing system status overview,
    active vehicle metrics, and the main LangGraph multi-agent diagnostic pipeline initiator.
    """
    inject_premium_styles()
    api = VehicleGPTAPI()

    # Page Header Banner
    st.markdown(
        """
        <div class="header-banner">
            <h1 style="margin:0;"><span class="pulsing-dot"></span>Technician Diagnostic Dashboard</h1>
            <p style="margin:5px 0 0 0; color:#94a3b8;">Multi-Agent diagnostic run center, fault logs evaluation, and active vehicle telemetry tracking.</p>
        </div>
        """,
        unsafe_allow_html=True
    )

    # Core Metric Overview Cards
    st.markdown(
        """
        <div class="metric-container" style="margin-bottom: 25px;">
            <div class="metric-item">
                <div class="metric-label">Diagnostics Hub Status</div>
                <div class="metric-value" style="color: #10b981;">ONLINE</div>
            </div>
            <div class="metric-item">
                <div class="metric-label">Agent Ingestion Engine</div>
                <div class="metric-value" style="color: #00f2fe;">READY</div>
            </div>
            <div class="metric-item">
                <div class="metric-label">Knowledge Base Status</div>
                <div class="metric-value" style="color: #00f2fe;">SYNCED</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    # Left & Right layout: triggers on the left, active run output on the right
    col1, col2 = st.columns([1, 2])

    with col1:
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.subheader("Run Multi-Agent Diagnostics")
        st.write("Trigger the LangGraph workflow to crawl telemetry, construct health reports, and execute Root Cause Analysis.")
        
        # Default or persistent state for vehicle_id
        if "active_vehicle_id" not in st.session_state:
            st.session_state.active_vehicle_id = str(uuid4())
            
        vehicle_id = st.text_input(
            "Vehicle ID (UUID)", 
            value=st.session_state.active_vehicle_id,
            help="Unique UUID associated with the target vehicle telemetry logs."
        )
        
        fault_codes_str = st.text_area(
            "Active DTC Fault Codes", 
            value="P0300, P0171",
            placeholder="e.g. P0300, P0115 (comma-separated)",
            help="List of active Diagnostic Trouble Codes detected on the vehicle OBD bus."
        )
        
        trigger_button = st.button("Initiate Diagnostic Workflow", type="primary", use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)
        
        # Quick Reference
        with st.expander("Reference: Standard Diagnostic Fault Codes"):
            st.markdown(
                """
                - **P0300**: Random/Multiple Cylinder Misfire Detected
                - **P0171**: System Too Lean (Bank 1)
                - **P0115**: Engine Coolant Temperature Sensor Circuit Malfunction
                - **P0500**: Vehicle Speed Sensor Malfunction
                - **P0562**: System Voltage Low
                """
            )

    with col2:
        if trigger_button:
            if not vehicle_id:
                st.error("Please enter a valid Vehicle ID.")
            else:
                # Save vehicle ID to session state for navigation synchronization
                st.session_state.active_vehicle_id = vehicle_id
                
                # Parse fault codes list
                codes = [c.strip().upper() for c in fault_codes_str.split(",") if c.strip()]
                st.session_state.active_fault_codes = codes

                st.markdown("### Workflow Execution Logs")
                progress_bar = st.progress(0)
                status_text = st.empty()

                # Simulated workflow progression visualizer
                import time
                status_text.info("Step 1/4: Initializing shared workflow state...")
                progress_bar.progress(15)
                time.sleep(0.3)
                
                status_text.info("Step 2/4: Crawling vehicle telemetry logs & DTC records...")
                progress_bar.progress(40)
                time.sleep(0.4)
                
                status_text.info("Step 3/4: Invoking Diagnostic Health Report Agent...")
                progress_bar.progress(70)
                time.sleep(0.5)
                
                status_text.info("Step 4/4: Executing LLM Root Cause Analysis and Confidence Scoring...")
                progress_bar.progress(90)

                # Make actual backend request
                result = api.run_diagnostics(vehicle_id, codes)
                progress_bar.progress(100)
                status_text.empty()

                if result["success"]:
                    st.success("Diagnostic workflow execution completed successfully!")
                    
                    data = result["data"]
                    vin = data.get("vin") or "UNKNOWN VIN"
                    report = data.get("diagnostic_report") or {}
                    rca = data.get("rca_result") or {}
                    health = data.get("vehicle_health") or {}
                    rag_ref = data.get("rag_manual_reference") or {}
                    errors = data.get("errors") or []
                    
                    # Store RCA and health results in session state
                    st.session_state.last_rca_result = rca
                    st.session_state.last_diagnostic_report = report
                    st.session_state.active_vin = vin
                    st.session_state.last_health = health

                    # Render premium report cards
                    severity = report.get("severity_level", "Low").upper()
                    
                    # Set color coding based on severity
                    badge_style = "badge-normal"
                    if severity in ["HIGH", "CRITICAL"]:
                        badge_style = "badge-critical"
                        st.markdown(
                            f'<div class="badge-critical" style="margin-bottom:15px; font-size:14px; padding:6px 16px;">CRITICAL HAZARD DETECTED ({severity})</div>', 
                            unsafe_allow_html=True
                        )
                    elif severity in ["MEDIUM", "WARNING"]:
                        badge_style = "badge-warning"
                        st.markdown(
                            f'<div class="badge-warning" style="margin-bottom:15px; font-size:14px; padding:6px 16px;">WARNING ENCOUNTERED ({severity})</div>', 
                            unsafe_allow_html=True
                        )
                    else:
                        st.markdown(
                            f'<div class="badge-normal" style="margin-bottom:15px; font-size:14px; padding:6px 16px;">VEHICLE STATUS: NORMAL ({severity})</div>', 
                            unsafe_allow_html=True
                        )

                    # Health score summary card
                    if health:
                        overall_score = health.get("overall_score", 100.0)
                        score_color = "#10b981"  # green
                        if overall_score < 50.0:
                            score_color = "#ef4444"  # red
                        elif overall_score < 75.0:
                            score_color = "#f59e0b"  # yellow
                            
                        st.markdown(
                            f"""
                            <div class="glass-card" style="margin-bottom: 15px; border-left: 5px solid {score_color};">
                                <div style="display:flex; justify-content:space-between; align-items:center;">
                                    <h3 style="margin:0; color:#f8fafc;">Vehicle Health Index</h3>
                                    <span style="font-size:24px; font-weight:bold; color:{score_color};">{overall_score:.1f} / 100</span>
                                </div>
                                <p style="margin:5px 0 0 0; font-size:14px; color:#94a3b8;">{health.get("summary", "")}</p>
                            </div>
                            """,
                            unsafe_allow_html=True
                        )

                    # Diagnostic Report Glass Container
                    st.markdown(
                        f"""
                        <div class="glass-card">
                            <div style="display:flex; justify-content:space-between; align-items:center; border-bottom:1px solid rgba(255,255,255,0.08); padding-bottom:10px; margin-bottom:15px;">
                                <h3 style="margin:0; color:#00f2fe;">{report.get("title", "VEHICLE DIAGNOSTIC HEALTH REPORT")}</h3>
                                <span style="font-family:monospace; color:#94a3b8; font-size:12px;">VIN: {vin}</span>
                            </div>
                            <h4 style="margin:10px 0 5px 0; color:#cbd5e1;">Executive Summary</h4>
                            <p style="color:#94a3b8; font-size:14px; line-height:1.5;">{report.get("summary", "No summary provided.")}</p>
                        </div>
                        """,
                        unsafe_allow_html=True
                    )

                    # Critical Issues & Systems status columns
                    col_left, col_right = st.columns(2)
                    
                    with col_left:
                        st.markdown('<div class="glass-card" style="height: 100%;">', unsafe_allow_html=True)
                        st.markdown("<h4 style='margin-top:0; color:#cbd5e1;'>Detected Critical Issues</h4>", unsafe_allow_html=True)
                        issues = report.get("critical_issues", [])
                        if issues:
                            for issue in issues:
                                st.markdown(f"- ⚠️ **{issue}**")
                        else:
                            st.markdown("✅ *No critical systems failure detected.*")
                        st.markdown('</div>', unsafe_allow_html=True)
                        
                    with col_right:
                        st.markdown('<div class="glass-card" style="height: 100%;">', unsafe_allow_html=True)
                        st.markdown("<h4 style='margin-top:0; color:#cbd5e1;'>Subsystem Health Checklist</h4>", unsafe_allow_html=True)
                        
                        if health and health.get("subsystems"):
                            subsystems = health.get("subsystems", {})
                            for system, details in subsystems.items():
                                status = details.get("status", "Good").upper()
                                score = details.get("score", 100.0)
                                anomalies = details.get("anomalies_count", 0)
                                
                                if status in ["FAULT", "ERROR", "CRITICAL"]:
                                    status_badge = f'<span class="badge-critical">{status} ({score:.0f}%)</span>'
                                elif status in ["WARNING", "DEGRADED"]:
                                    status_badge = f'<span class="badge-warning">{status} ({score:.0f}%)</span>'
                                else:
                                    status_badge = f'<span class="badge-normal">{status} ({score:.0f}%)</span>'
                                    
                                st.markdown(
                                    f"<div style='display:flex; justify-content:space-between; margin-bottom:8px; font-size:14px; color:#cbd5e1;'>"
                                    f"<span>{system.title()} (Anomalies: {anomalies})</span>"
                                    f"{status_badge}"
                                    f"</div>",
                                    unsafe_allow_html=True
                                )
                        else:
                            sys_status = report.get("system_status", {})
                            if sys_status:
                                for system, status in sys_status.items():
                                    clean_status = str(status).upper()
                                    if clean_status in ["FAULT", "ERROR", "CRITICAL"]:
                                        status_badge = f'<span class="badge-critical">{clean_status}</span>'
                                    elif clean_status in ["WARNING", "DEGRADED"]:
                                        status_badge = f'<span class="badge-warning">{clean_status}</span>'
                                    else:
                                        status_badge = f'<span class="badge-normal">{clean_status}</span>'
                                        
                                    st.markdown(
                                        f"<div style='display:flex; justify-content:space-between; margin-bottom:8px; font-size:14px; color:#cbd5e1;'>"
                                        f"<span>{system.replace('_', ' ').title()}</span>"
                                        f"{status_badge}"
                                        f"</div>",
                                        unsafe_allow_html=True
                                    )
                            else:
                                st.write("*No subsystem diagnostic states found.*")
                        st.markdown('</div>', unsafe_allow_html=True)

                    if rca:
                        st.markdown("### Root Cause Analysis Quick Summary")
                        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
                        rca_cols = st.columns([3, 1])
                        with rca_cols[0]:
                            st.markdown(f"**Primary Fault Code**: `{rca.get('primary_fault_code')}`")
                            st.markdown(f"**Isolated Failure Cause**: {rca.get('root_cause')}")
                        with rca_cols[1]:
                            conf = int(float(rca.get('confidence_score', 0)) * 100)
                            st.metric("Confidence Score", f"{conf}%")
                        st.markdown('</div>', unsafe_allow_html=True)

                    if rag_ref and rag_ref.get("answer"):
                        st.markdown("### 📚 Technical Troubleshooting Guidelines (RAG)")
                        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
                        st.markdown(f"**Lookup Query**: *{rag_ref.get('query')}*")
                        st.markdown(f"<p style='color:#cbd5e1; font-size:14px; line-height:1.5;'>{rag_ref.get('answer')}</p>", unsafe_allow_html=True)
                        
                        citations = rag_ref.get("citations", [])
                        if citations:
                            with st.expander("Reference Citations"):
                                for cit in citations:
                                    cit_id = cit.get("id", "?")
                                    st.markdown(f"**[{cit_id}] {cit.get('source_type', '').upper()}: `{cit.get('filename')}`**")
                                    st.caption(f'"{cit.get("snippet")}"')
                        st.markdown('</div>', unsafe_allow_html=True)

                    if errors:
                        st.warning("Workflow reported non-fatal anomalies: " + ", ".join(errors))

                else:
                    st.error(f"Diagnostics execution failed: {result['error']}")
        else:
            # Welcome page / prompt trigger instructions
            st.markdown(
                """
                <div class="glass-card" style="text-align: center; padding: 60px 20px; color:#64748b;">
                    <h3 style="margin-top:0; color:#cbd5e1;">Awaiting Workflow Initiation</h3>
                    <p style="max-width: 500px; margin: 10px auto; font-size:14px;">Select a vehicle ID and click "Initiate Diagnostic Workflow" on the left panel to execute multi-agent telemetry aggregation, health analysis, and RCA.</p>
                </div>
                """,
                unsafe_allow_html=True
            )
