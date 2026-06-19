import streamlit as st
from utils.api import VehicleGPTAPI
from utils.styles import inject_premium_styles

def show_ai_copilot():
    """
    Renders the AI Copilot conversational assistant page. Interacts with the RAG vector store
    to serve cited answers from DBC manuals, repair guides, and OBD documentation.
    """
    inject_premium_styles()
    api = VehicleGPTAPI()

    # Header
    st.markdown(
        """
        <div class="header-banner">
            <h1 style="margin:0;"><span class="pulsing-dot" style="background-color:#10b981;"></span>AI Copilot Technical Q&A</h1>
            <p style="margin:5px 0 0 0; color:#94a3b8;">Chat with Sarathi Agent for detailed engineering insights, OBD codes, Tesla specs, and service manual guidelines.</p>
        </div>
        """,
        unsafe_allow_html=True
    )

    # Initialize chat history in session state
    if "copilot_messages" not in st.session_state:
        st.session_state.copilot_messages = []

    # Display clear sidebar action to flush chat context
    if st.sidebar.button("Clear Chat History", key="clear_chat_history_btn"):
        st.session_state.copilot_messages = []
        st.rerun()

    # Render previous messages
    for msg in st.session_state.copilot_messages:
        role = msg["role"]
        content = msg["content"]
        citations = msg.get("citations", [])
        
        with st.chat_message(role):
            st.write(content)
            
            # Show citations if present
            if role == "assistant" and citations:
                with st.expander("📚 Source Material Citations"):
                    for citation in citations:
                        cit_id = citation.get("id", "?")
                        source_type = citation.get("source_type", "document").replace("_", " ").title()
                        filename = citation.get("filename", "unknown file")
                        page = citation.get("page_number")
                        snippet = citation.get("snippet", "")
                        
                        page_str = f", Page {page}" if page else ""
                        st.markdown(f"**[{cit_id}] {source_type}: `{filename}`{page_str}**")
                        st.caption(f'"{snippet}"')

    # Chat Input
    prompt = st.chat_input("Ask a technical diagnostic question...")

    if prompt:
        # Render and append user query
        with st.chat_message("user"):
            st.write(prompt)
        st.session_state.copilot_messages.append({"role": "user", "content": prompt})

        # Generate agent reply
        with st.chat_message("assistant"):
            answer_placeholder = st.empty()
            citations_placeholder = st.empty()
            
            with st.spinner("Searching knowledge base..."):
                result = api.rag_chat(prompt)
                
                if result["success"]:
                    data = result["data"]
                    answer = data.get("answer", "No answer compiled.")
                    citations = data.get("citations", [])
                    
                    # Update message UI
                    answer_placeholder.write(answer)
                    
                    if citations:
                        with citations_placeholder.expander("📚 Source Material Citations", expanded=False):
                            for citation in citations:
                                cit_id = citation.get("id", "?")
                                source_type = citation.get("source_type", "document").replace("_", " ").title()
                                filename = citation.get("filename", "unknown file")
                                page = citation.get("page_number")
                                snippet = citation.get("snippet", "")
                                
                                page_str = f", Page {page}" if page else ""
                                st.markdown(f"**[{cit_id}] {source_type}: `{filename}`{page_str}**")
                                st.caption(f'"{snippet}"')

                    # Save to history
                    st.session_state.copilot_messages.append({
                        "role": "assistant",
                        "content": answer,
                        "citations": citations
                    })
                else:
                    err_msg = f"RAG Copilot failed to compile answer: {result['error']}"
                    answer_placeholder.error(err_msg)
                    st.session_state.copilot_messages.append({
                        "role": "assistant",
                        "content": err_msg,
                        "citations": []
                    })
