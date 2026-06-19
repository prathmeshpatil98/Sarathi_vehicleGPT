import json
import streamlit as st
from utils.api import VehicleGPTAPI
from utils.styles import inject_premium_styles

def show_reports():
    """
    Renders the Vehicle Reports and Insights dashboard, allowing technicians to query 
    saved reports and generate structured summaries from custom diagnostic datasets.
    """
    inject_premium_styles()
    api = VehicleGPTAPI()

    # Header
    st.markdown(
        """
        <div class="header-banner" style="border-left-color: #ec4899;">
            <h1 style="margin:0;"><span class="pulsing-dot" style="background-color:#ec4899;"></span>Diagnostic Reports & Insights</h1>
            <p style="margin:5px 0 0 0; color:#94a3b8;">Review historical vehicle logs, search database reports, and compile telemetry datasets into executive insights.</p>
        </div>
        """,
        unsafe_allow_html=True
    )

    tab1, tab2 = st.tabs(["📋 Retrieve Historical Reports", "💡 Telemetry Insights Generator"])

    with tab1:
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.subheader("Query Saved Reports")
        st.write("Enter a Vehicle ID below to fetch and render historical diagnostics reports stored in the database.")
        
        # Pull default vehicle ID from session state
        active_veh = st.session_state.get("active_vehicle_id", "")
        vehicle_id = st.text_input("Target Vehicle ID (UUID)", value=active_veh, key="reports_vehicle_id")
        
        fetch_btn = st.button("Fetch Historical Records", type="primary")
        st.markdown('</div>', unsafe_allow_html=True)

        if fetch_btn:
            if not vehicle_id:
                st.error("Please specify a target Vehicle ID.")
            else:
                st.session_state.active_vehicle_id = vehicle_id
                
                with st.spinner("Fetching report logs from database..."):
                    result = api.get_reports(vehicle_id)
                    
                    if result["success"]:
                        reports = result["data"]
                        if not reports:
                            st.info(f"No diagnostic reports found for Vehicle: `{vehicle_id}`")
                        else:
                            st.success(f"Retrieved {len(reports)} diagnostic records.")
                            
                            for idx, rep in enumerate(reports):
                                title = rep.get("title", "DIAGNOSTIC REPORT")
                                created = rep.get("created_at", "Unknown Date")
                                summary = rep.get("summary", "No summary.")
                                content = rep.get("content") or {}
                                rep_id = rep.get("id")

                                with st.expander(f"📄 {title} — {created}", expanded=(idx==0)):
                                    st.markdown(f"**Report ID**: `{rep_id}`")
                                    st.markdown(f"**Executive Summary**:\n{summary}")
                                    
                                    # Show contents structured or JSON
                                    st.markdown("**Structured Content Output**:")
                                    st.json(content)
                    else:
                        st.error(f"Failed to fetch reports: {result['error']}")

    with tab2:
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.subheader("Run Raw Dataset Insights Analysis")
        st.write("Submit a structured telemetry summary and fault codes dataset to run direct insights generation using the Vehicle Insights Agent.")
        
        # Prefilled sample dataset to give the technician a working example
        sample_dataset = {
            "vin": st.session_state.get("active_vin") or "VIN_MOCK_12345",
            "fault_codes": st.session_state.get("active_fault_codes") or ["P0300", "P0171"],
            "telemetry_summary": {
                "engine_speed": {"min": 780, "max": 4200, "avg": 2450, "unit": "RPM"},
                "coolant_temp": {"min": 82, "max": 104, "avg": 92, "unit": "°C"},
                "battery_voltage": {"min": 11.1, "max": 14.2, "avg": 12.7, "unit": "V"}
            }
        }
        
        dataset_json_str = st.text_area(
            "Telemetry Dataset (JSON format)",
            value=json.dumps(sample_dataset, indent=2),
            height=250,
            help="JSON object mapping vin, fault_codes, and telemetry summaries parameters."
        )
        
        insights_btn = st.button("Generate Executive Insights", type="primary")
        st.markdown('</div>', unsafe_allow_html=True)

        if insights_btn:
            try:
                parsed_dataset = json.loads(dataset_json_str)
                
                with st.spinner("Analyzing dataset with Vehicle Insights Agent..."):
                    result = api.generate_insights(parsed_dataset)
                    
                    if result["success"]:
                        st.success("Executive insights compiled successfully!")
                        insights = result["data"]
                        
                        # Executive Summary Card
                        st.markdown(
                            f"""
                            <div class="glass-card">
                                <h3 style="margin-top:0; color:#ec4899;">Executive Summary</h3>
                                <p style="color:#cbd5e1; font-size:15px; line-height:1.6;">{insights.get("executive_summary")}</p>
                            </div>
                            """,
                            unsafe_allow_html=True
                        )
                        
                        col_findings, col_risks = st.columns(2)
                        
                        with col_findings:
                            st.markdown('<div class="glass-card" style="height: 100%;">', unsafe_allow_html=True)
                            st.markdown("<h3 style='margin-top:0; color:#00f2fe;'>Key Diagnostic Findings</h3>", unsafe_allow_html=True)
                            
                            findings = insights.get("key_findings", [])
                            if findings:
                                for f in findings:
                                    st.markdown(
                                        f"• **{f.get('parameter')}**: {f.get('observation')} "
                                        f"*(Evidence: `{f.get('evidence')}`)*"
                                    )
                            else:
                                st.write("*No findings isolated.*")
                            st.markdown('</div>', unsafe_allow_html=True)
                            
                        with col_risks:
                            st.markdown('<div class="glass-card" style="height: 100%;">', unsafe_allow_html=True)
                            st.markdown("<h3 style='margin-top:0; color:#ef4444;'>Flagged Risk Indicators</h3>", unsafe_allow_html=True)
                            
                            risks = insights.get("risk_indicators", [])
                            if risks:
                                for r in risks:
                                    sev = r.get("severity", "Low").upper()
                                    if sev in ["HIGH", "CRITICAL"]:
                                        badge = f'<span class="badge-critical">{sev}</span>'
                                    elif sev in ["MEDIUM", "WARNING"]:
                                        badge = f'<span class="badge-warning">{sev}</span>'
                                    else:
                                        badge = f'<span class="badge-normal">{sev}</span>'
                                        
                                    st.markdown(
                                        f"<div style='margin-bottom:10px; font-size:14px; color:#cbd5e1;'>"
                                        f"{badge} <b>{r.get('description')}</b> "
                                        f"<br/><span style='font-size:12px; color:#64748b;'>Trigger: {r.get('trigger_data')}</span>"
                                        f"</div>",
                                        unsafe_allow_html=True
                                    )
                            else:
                                st.write("✅ *No risk flags raised.*")
                            st.markdown('</div>', unsafe_allow_html=True)
                            
                        # Recommendations card
                        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
                        st.markdown("<h3 style='margin-top:0; color:#10b981;'>Insight Recommendations</h3>", unsafe_allow_html=True)
                        
                        recs = insights.get("recommendations", [])
                        if recs:
                            for idx, rec in enumerate(recs):
                                st.markdown(f"**{idx+1}**. {rec}")
                        else:
                            st.write("*No recommendations generated.*")
                        st.markdown('</div>', unsafe_allow_html=True)

                    else:
                        st.error(f"Failed to compile executive insights: {result['error']}")
            except json.JSONDecodeError as json_err:
                st.error(f"Invalid JSON payload: {str(json_err)}")
            except Exception as e:
                st.error(f"Failed to process insights: {str(e)}")
