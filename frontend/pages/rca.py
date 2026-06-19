import streamlit as st
from utils.styles import inject_premium_styles

def show_rca():
    """
    Renders the Root Cause Analysis (RCA) page, showcasing failure theories,
    confidence metrics, and step-by-step repair recommendations.
    """
    inject_premium_styles()

    # Header
    st.markdown(
        """
        <div class="header-banner" style="border-left-color: #f59e0b;">
            <h1 style="margin:0;"><span class="pulsing-dot" style="background-color:#f59e0b;"></span>Root Cause Isolation & Analysis</h1>
            <p style="margin:5px 0 0 0; color:#94a3b8;">Detailed fault diagnostic isolation, statistical telemetry evidence, and confidence score rankings.</p>
        </div>
        """,
        unsafe_allow_html=True
    )

    # Check if there is a cached RCA report from the dashboard execution
    rca = st.session_state.get("last_rca_result")
    report = st.session_state.get("last_diagnostic_report")
    vin = st.session_state.get("active_vin")
    vehicle_id = st.session_state.get("active_vehicle_id")

    if not rca:
        st.markdown(
            """
            <div class="glass-card" style="text-align: center; padding: 50px 20px; color:#64748b;">
                <h3 style="margin-top:0; color:#cbd5e1;">No Active RCA Results Found</h3>
                <p style="max-width: 500px; margin: 10px auto; font-size: 14px;">
                    Root Cause Analysis requires vehicle telemetry data. Please visit the 
                    <b>Dashboard</b> to select a vehicle ID and trigger a diagnostic workflow check.
                </p>
            </div>
            """,
            unsafe_allow_html=True
        )
    else:
        # RCA Report Header Detail
        st.markdown(
            f"""
            <div style="background: rgba(245, 158, 11, 0.08); border: 1px solid rgba(245, 158, 11, 0.2); border-radius: 12px; padding: 15px; margin-bottom: 20px; font-size:14px; color:#cbd5e1;">
                📋 <b>ACTIVE EVALUATION CONTEXT</b><br/>
                • <b>Vehicle ID:</b> <code>{vehicle_id}</code> &nbsp;&nbsp;|&nbsp;&nbsp; 
                • <b>VIN:</b> <code>{vin}</code> &nbsp;&nbsp;|&nbsp;&nbsp;
                • <b>Primary Codes:</b> <code>{", ".join(rca.get("underlying_fault_codes", ["N/A"]))}</code>
            </div>
            """,
            unsafe_allow_html=True
        )

        col1, col2 = st.columns([2, 1])

        with col1:
            st.markdown('<div class="glass-card">', unsafe_allow_html=True)
            st.markdown("<h3 style='margin-top:0; color:#f59e0b;'>Isolated Failure Cause</h3>", unsafe_allow_html=True)
            st.markdown(f'<p style="color:#cbd5e1; font-size:16px; line-height:1.6;">{rca.get("root_cause")}</p>', unsafe_allow_html=True)
            st.markdown('</div>', unsafe_allow_html=True)

            # Recommendations Checklist
            st.markdown('<div class="glass-card">', unsafe_allow_html=True)
            st.markdown("<h3 style='margin-top:0; color:#00f2fe;'>Actionable Repair & Remediation Plan</h3>", unsafe_allow_html=True)
            st.write("Technicians should execute the following recommendations sequentially:")
            
            recs = rca.get("recommendations", [])
            if recs:
                for idx, rec in enumerate(recs):
                    st.checkbox(f"**Step {idx+1}**: {rec}", key=f"rec_check_{idx}")
            else:
                st.write("*No repair steps generated for this fault category.*")
            st.markdown('</div>', unsafe_allow_html=True)

        with col2:
            st.markdown('<div class="glass-card" style="text-align: center;">', unsafe_allow_html=True)
            st.markdown("<h4 style='margin-top:0; color:#cbd5e1;'>Confidence Rating</h4>", unsafe_allow_html=True)
            
            conf_val = float(rca.get("confidence_score", 0.0))
            conf_pct = int(conf_val * 100)
            
            # Simple custom styled progress bar / percentage gauge display
            if conf_val > 0.8:
                conf_color = "#10b981" # Green
                rating = "HIGH CERTAINTY"
            elif conf_val > 0.5:
                conf_color = "#f59e0b" # Orange
                rating = "MODERATE CERTAINTY"
            else:
                conf_color = "#ef4444" # Red
                rating = "LOW CERTAINTY"
                
            st.markdown(
                f"""
                <div style="font-size: 54px; font-weight:800; font-family:'Outfit'; color:{conf_color}; line-height:1;">
                    {conf_pct}%
                </div>
                <div style="font-size: 12px; font-weight:600; text-transform:uppercase; letter-spacing:0.1em; color:#94a3b8; margin-top:5px; margin-bottom:15px;">
                    {rating}
                </div>
                """,
                unsafe_allow_html=True
            )
            
            st.progress(conf_val)
            st.caption("AI verification index mapping based on telemetry warning signs and historical misfires matches.")
            st.markdown('</div>', unsafe_allow_html=True)

            # Evidence Parameters list
            st.markdown('<div class="glass-card">', unsafe_allow_html=True)
            st.markdown("<h4 style='margin-top:0; color:#cbd5e1;'>Evaluated Signals</h4>", unsafe_allow_html=True)
            st.markdown(
                """
                - 🚀 **Engine speed (RPM)**
                - 🏎️ **Vehicle travel speed (km/h)**
                - 🔋 **Battery charge state (V)**
                - 🌡️ **Coolant temperature (°C)**
                - 🛑 **Brake pedal activation state**
                """
            )
            st.markdown('</div>', unsafe_allow_html=True)
