import streamlit as st
from utils.styles import inject_premium_styles
from pages.login import show_login_page
from pages.dashboard import show_dashboard
from pages.upload_center import show_upload_center
from pages.signal_explorer import show_signal_explorer
from pages.ai_copilot import show_ai_copilot
from pages.rca import show_rca
from pages.reports import show_reports

# Initialize default Streamlit configuration first
st.set_page_title("Sarathi VehicleGPT - Enterprise Diagnostics Portal", layout="wide", page_icon="🏎️")

def main():
    # Inject global visual styling modifications
    inject_premium_styles()
    
    # 1. Authorization Router Guard
    if "token" not in st.session_state or not st.session_state.token:
        show_login_page()
        return

    # 2. Navigation Sidebar layout
    st.sidebar.markdown(
        """
        <div class="sidebar-logo">
            <h2 style="margin: 0; font-size: 1.8rem;"><span class="gradient-text">SARATHI</span></h2>
            <span style="font-size: 0.8rem; color: #64748b; tracking-wider: 0.1em;">VEHICLE GPT</span>
        </div>
        """,
        unsafe_allow_html=True
    )

    # Sidebar Navigation Selection Box
    page_options = {
        "🏠 Dashboard": "dashboard",
        "📤 Ingest Center": "upload",
        "🔍 Signal Explorer": "explorer",
        "💬 AI Copilot": "copilot",
        "⚙️ RCA Isolation": "rca",
        "📋 Reports & Insights": "reports"
    }
    
    selected_label = st.sidebar.radio(
        "Navigation",
        options=list(page_options.keys()),
        label_visibility="collapsed"
    )
    current_page = page_options[selected_label]

    # Sidebar Active Session Details metadata
    st.sidebar.markdown("---")
    st.sidebar.markdown("### 🏎️ Active Context")
    st.sidebar.write(f"**Operator**: `{st.session_state.get('username', 'technician')}`")
    
    active_veh = st.session_state.get("active_vehicle_id")
    if active_veh:
        st.sidebar.write(f"**Vehicle**: `{active_veh[:8]}...`")
        
    active_vin = st.session_state.get("active_vin")
    if active_vin:
        st.sidebar.write(f"**VIN**: `{active_vin}`")
        
    st.sidebar.markdown("---")
    if st.sidebar.button("Log Out", type="secondary", use_container_width=True):
        # Clear session credentials
        st.session_state.token = None
        st.session_state.username = None
        st.session_state.active_vehicle_id = None
        st.session_state.active_vin = None
        st.session_state.last_rca_result = None
        st.session_state.last_diagnostic_report = None
        st.rerun()

    # 3. View Routing Engine
    if current_page == "dashboard":
        show_dashboard()
    elif current_page == "upload":
        show_upload_center()
    elif current_page == "explorer":
        show_signal_explorer()
    elif current_page == "copilot":
        show_ai_copilot()
    elif current_page == "rca":
        show_rca()
    elif current_page == "reports":
        show_reports()

if __name__ == "__main__":
    main()
