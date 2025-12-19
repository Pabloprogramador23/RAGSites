
import streamlit as st

def load_css():
    st.markdown("""
        <style>
        /* Import Google Fonts: Inter */
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;600;800&display=swap');
        
        /* Global Settings */
        html, body, [class*="css"] {
            font-family: 'Inter', sans-serif;
            color: #E0E0E0;
        }
        
        /* Cosmic Background & Surface */
        .stApp {
            background-color: #0B0F19; /* Deep Space */
        }
        
        /* Headers */
        h1, h2, h3 {
            color: #FFFFFF !important;
            font-weight: 800;
            letter-spacing: -0.5px;
        }

        /* Glassmorphism Card Class */
        .glass-card {
            background: rgba(255, 255, 255, 0.03);
            backdrop-filter: blur(12px);
            -webkit-backdrop-filter: blur(12px);
            border: 1px solid rgba(255, 255, 255, 0.08);
            border-radius: 16px;
            padding: 24px;
            margin-bottom: 20px;
            box-shadow: 0 4px 20px rgba(0, 0, 0, 0.2);
            transition: transform 0.3s ease, box-shadow 0.3s ease;
        }
        
        .glass-card:hover {
            transform: translateY(-5px);
            box-shadow: 0 10px 30px rgba(76, 201, 240, 0.15); /* Light cyan glow */
            border-color: rgba(76, 201, 240, 0.3);
        }

        /* Gradient Text Class */
        .gradient-text {
            background: linear-gradient(90deg, #FF4B4B 0%, #F72585 50%, #7209B7 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            font-weight: 800;
        }

        /* Primary Button Override */
        .stButton button {
            background: linear-gradient(90deg, #FF4B4B 0%, #F72585 100%);
            border: none;
            color: white !important;
            font-weight: 600;
            border-radius: 10px;
            padding: 0.6rem 1.2rem;
            transition: all 0.3s cubic-bezier(0.175, 0.885, 0.32, 1.275);
            box-shadow: 0 4px 15px rgba(247, 37, 133, 0.3);
        }
        
        .stButton button:hover {
            transform: scale(1.03);
            box-shadow: 0 8px 25px rgba(247, 37, 133, 0.5);
        }
        
        .stButton button:active {
            transform: scale(0.98);
        }

        /* Sidebar Styling */
        section[data-testid="stSidebar"] {
            background-color: #0E1117;
            border-right: 1px solid rgba(255, 255, 255, 0.05);
        }
        
        /* Metric/Stat Cards Override */
        div[data-testid="stMetric"] {
            background: rgba(255, 255, 255, 0.05);
            padding: 15px;
            border-radius: 12px;
            border: 1px solid rgba(255, 255, 255, 0.05);
        }
        
        /* Custom Scrollbar */
        ::-webkit-scrollbar {
            width: 8px;
            height: 8px;
        }
        ::-webkit-scrollbar-track {
            background: #0B0F19; 
        }
        ::-webkit-scrollbar-thumb {
            background: #2D3748; 
            border-radius: 4px;
        }
        ::-webkit-scrollbar-thumb:hover {
            background: #4A5568; 
        }

        /* Chat Message Override */
        [data-testid="stChatMessage"] {
            background-color: transparent;
            border-radius: 10px;
            padding: 10px;
            margin-bottom: 5px;
        }
        [data-testid="stChatMessage"][data-testid="user"] {
            background: rgba(255, 75, 75, 0.1); /* Subtle reddish tint for user */
            border-left: 3px solid #FF4B4B;
        }
        [data-testid="stChatMessage"][data-testid="assistant"] {
            background: rgba(255, 255, 255, 0.05); /* Glass for AI */
            border-left: 3px solid #4CC9F0;
        }
        </style>
    """, unsafe_allow_html=True)

def card_component(title, content, source=None, date=None):
    """Refactored HTML Card Component for Python usage"""
    meta_html = ""
    if source or date:
        meta_html = f"""
        <div style="margin-top: 15px; font-size: 0.85rem; color: #888; display: flex; justify-content: space-between;">
            <span style="color: #4CC9F0;">{source if source else ''}</span>
            <span>{date if date else ''}</span>
        </div>
        """
        
    return f"""
    <div class="glass-card">
        <h4 style="margin: 0 0 10px 0; font-weight: 600; color: #FFF;">{title}</h4>
        <p style="font-size: 0.95rem; line-height: 1.5; color: #CCC; margin: 0;">{content}</p>
        {meta_html}
    </div>
    """
