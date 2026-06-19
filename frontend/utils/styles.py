import streamlit as st

def inject_premium_styles():
    """
    Injects custom CSS and Google Fonts to deliver a high-end, premium dark-theme 
    glassmorphism user experience aligned with enterprise design guidelines.
    """
    css = """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=Outfit:wght@400;500;600;700;800&display=swap');

    /* Global Typography Override */
    html, body, [class*="css"], .stMarkdown, p, span, li, button, input {
        font-family: 'Inter', sans-serif;
    }
    
    h1, h2, h3, h4, h5, h6 {
        font-family: 'Outfit', sans-serif !important;
        font-weight: 700 !important;
        letter-spacing: -0.02em;
    }

    /* Gradient Titles */
    .gradient-text {
        background: linear-gradient(135deg, #00f2fe 0%, #4facfe 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-weight: 800;
    }
    
    .gradient-text-purple {
        background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-weight: 800;
    }

    /* Glassmorphic Container Cards */
    .glass-card {
        background: rgba(22, 28, 45, 0.5);
        backdrop-filter: blur(12px);
        -webkit-backdrop-filter: blur(12px);
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 16px;
        padding: 24px;
        margin-bottom: 20px;
        box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.37);
        transition: transform 0.2s ease, border-color 0.2s ease;
    }
    
    .glass-card:hover {
        border-color: rgba(0, 242, 254, 0.3);
        transform: translateY(-2px);
    }
    
    /* Metrics Layout Grid */
    .metric-container {
        display: flex;
        justify-content: space-between;
        gap: 15px;
    }
    
    .metric-item {
        flex: 1;
        background: rgba(30, 41, 59, 0.45);
        border: 1px solid rgba(255, 255, 255, 0.06);
        border-radius: 12px;
        padding: 16px;
        text-align: center;
    }
    
    .metric-value {
        font-family: 'Outfit', sans-serif;
        font-size: 28px;
        font-weight: 700;
        margin-top: 5px;
        color: #00f2fe;
    }
    
    .metric-label {
        font-size: 12px;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        color: #94a3b8;
    }

    /* Status Indicator Badges */
    .badge-critical {
        background-color: rgba(239, 68, 68, 0.15);
        color: #ef4444;
        border: 1px solid rgba(239, 68, 68, 0.3);
        padding: 4px 10px;
        border-radius: 50px;
        font-size: 12px;
        font-weight: 600;
        display: inline-block;
    }
    
    .badge-warning {
        background-color: rgba(245, 158, 11, 0.15);
        color: #f59e0b;
        border: 1px solid rgba(245, 158, 11, 0.3);
        padding: 4px 10px;
        border-radius: 50px;
        font-size: 12px;
        font-weight: 600;
        display: inline-block;
    }
    
    .badge-normal {
        background-color: rgba(16, 185, 129, 0.15);
        color: #10b981;
        border: 1px solid rgba(16, 185, 129, 0.3);
        padding: 4px 10px;
        border-radius: 50px;
        font-size: 12px;
        font-weight: 600;
        display: inline-block;
    }

    /* Custom Banner headers */
    .header-banner {
        background: linear-gradient(90deg, rgba(7, 10, 22, 0.8) 0%, rgba(30, 41, 59, 0.5) 100%);
        border-left: 5px solid #00f2fe;
        border-radius: 4px 16px 16px 4px;
        padding: 20px;
        margin-bottom: 25px;
    }

    /* Sidebar Logo container */
    .sidebar-logo {
        padding: 10px 0px;
        text-align: center;
        border-bottom: 1px solid rgba(255, 255, 255, 0.08);
        margin-bottom: 20px;
    }

    /* Smooth Micro-animations */
    @keyframes pulse {
        0% { box-shadow: 0 0 0 0 rgba(0, 242, 254, 0.4); }
        70% { box-shadow: 0 0 0 10px rgba(0, 242, 254, 0); }
        100% { box-shadow: 0 0 0 0 rgba(0, 242, 254, 0); }
    }
    
    .pulsing-dot {
        width: 10px;
        height: 10px;
        background-color: #00f2fe;
        border-radius: 50%;
        display: inline-block;
        margin-right: 8px;
        animation: pulse 2s infinite;
    }
    </style>
    """
    st.markdown(css, unsafe_allow_html=True)
