import streamlit as st
from utils.api import VehicleGPTAPI
from utils.styles import inject_premium_styles

def show_upload_center():
    """
    Renders the DBC schema and telemetry log file ingestion panel, enabling technicians
    to upload raw logs and parse parameters into the active DB.
    """
    inject_premium_styles()
    api = VehicleGPTAPI()

    # Header
    st.markdown(
        """
        <div class="header-banner">
            <h1 style="margin:0;"><span class="pulsing-dot" style="background-color:#c084fc;"></span>Data Ingestion & Ingest Center</h1>
            <p style="margin:5px 0 0 0; color:#94a3b8;">Upload CAN DBC files for database indexing, and CAN telemetry logs for signal analysis.</p>
        </div>
        """,
        unsafe_allow_html=True
    )

    tab1, tab2 = st.tabs(["📤 Upload Telemetry Log", "⚙️ Upload DBC Schema"])

    with tab1:
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.subheader("Ingest Raw Vehicle Telemetry")
        st.write("Supported formats: **CSV, JSON, ASC (Vector Log), BLF (Binary Log), XLSX/XLS (Excel)**.")
        
        # Pull default vehicle ID from session state
        active_veh = st.session_state.get("active_vehicle_id", "")
        vehicle_id = st.text_input("Associated Vehicle ID (UUID)", value=active_veh, key="upload_vehicle_id")
        
        uploaded_log = st.file_uploader(
            "Select Telemetry Log File",
            type=["csv", "json", "asc", "blf", "xlsx", "xls"],
            key="telemetry_uploader"
        )
        
        log_submit = st.button("Process & Ingest Telemetry", type="primary", key="log_submit_btn")
        st.markdown('</div>', unsafe_allow_html=True)

        if log_submit:
            if not vehicle_id:
                st.error("A valid Vehicle ID is required to map telemetry records.")
            elif not uploaded_log:
                st.error("Please upload a telemetry file first.")
            else:
                # Save vehicle id
                st.session_state.active_vehicle_id = vehicle_id
                
                with st.spinner("Parsing and uploading telemetry logs to DB..."):
                    # Read file contents as bytes
                    file_bytes = uploaded_log.read()
                    filename = uploaded_log.name
                    
                    result = api.upload_telemetry(filename, file_bytes, vehicle_id)
                    
                    if result["success"]:
                        st.success("Telemetry logs processed and ingested successfully!")
                        st.json(result["data"])
                    else:
                        st.error(f"Failed to ingest telemetry logs: {result['error']}")

    with tab2:
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.subheader("Ingest DBC Database File")
        st.write("Upload a CAN Database File (`.dbc`) to configure frame parsing and vector store signal maps.")
        
        uploaded_dbc = st.file_uploader(
            "Select DBC File",
            type=["dbc"],
            key="dbc_uploader"
        )
        
        dbc_submit = st.button("Process & Ingest DBC Schema", type="primary", key="dbc_submit_btn")
        st.markdown('</div>', unsafe_allow_html=True)

        if dbc_submit:
            if not uploaded_dbc:
                st.error("Please upload a DBC file first.")
            else:
                with st.spinner("Parsing DBC headers and updating database schemas..."):
                    file_bytes = uploaded_dbc.read()
                    filename = uploaded_dbc.name
                    
                    result = api.upload_dbc(filename, file_bytes)
                    
                    if result["success"]:
                        st.success("DBC configuration file uploaded and registered successfully!")
                        st.json(result["data"])
                    else:
                        st.error(f"Failed to register DBC configuration: {result['error']}")
