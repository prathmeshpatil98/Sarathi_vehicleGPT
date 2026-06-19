import streamlit as st
from utils.api import VehicleGPTAPI
from utils.styles import inject_premium_styles

def show_login_page():
    """
    Renders a stunning glassmorphic login interface for technical user authorization.
    """
    inject_premium_styles()
    
    st.markdown(
        """
        <div style="text-align: center; margin-top: 50px; margin-bottom: 30px;">
            <h1 style="font-size: 3.2rem; margin-bottom: 0;"><span class="gradient-text">SARATHI</span> VehicleGPT</h1>
            <p style="color: #94a3b8; font-size: 1.1rem; margin-top: 5px;">Enterprise Multi-Agent Vehicle Diagnostics Portal</p>
        </div>
        """,
        unsafe_allow_html=True
    )

    # Centered container mockup using columns
    _, col, _ = st.columns([1, 2, 1])
    
    with col:
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.subheader("Technician Authentication")
        st.write("Please sign in to access diagnostic workflows, telemetry querying, and copilot capabilities.")
        
        with st.form("login_form"):
            username = st.text_input("Username", value="technician", placeholder="Enter username")
            password = st.text_input("Password", value="sarathi2026", type="password", placeholder="Enter password")
            
            submit_button = st.form_submit_button("Sign In", use_container_width=True)
            
            if submit_button:
                if not username or not password:
                    st.error("Please enter both username and password.")
                else:
                    api = VehicleGPTAPI()
                    with st.spinner("Authenticating technician..."):
                        result = api.login(username, password)
                        if result["success"]:
                            st.success("Successfully logged in!")
                            # Force rerun to load dashboard
                            st.rerun()
                        else:
                            st.error(f"Login failed: {result['error']}")
                            
        st.markdown('</div>', unsafe_allow_html=True)
        
        # Details about default credentials
        st.markdown(
            """
            <div style="text-align: center; margin-top: 20px; font-size: 0.85rem; color: #64748b;">
                System environment is locked in localized diagnostic mode.<br/>
                Default User: <code>technician</code> / Password: <code>sarathi2026</code>
            </div>
            """,
            unsafe_allow_html=True
        )
