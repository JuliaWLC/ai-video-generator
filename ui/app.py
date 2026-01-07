"""Main Streamlit application entry point."""

import streamlit as st

from utils.api_client import get_client

# Page configuration
st.set_page_config(
    page_title="AI Video Generator",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom CSS for styling
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');

    :root {
        --bg-gradient-start: #0f0f23;
        --bg-gradient-end: #1a1a3e;
        --accent-primary: #7c3aed;
        --accent-secondary: #a855f7;
        --accent-tertiary: #c084fc;
        --text-primary: #f8fafc;
        --text-secondary: #94a3b8;
        --card-bg: rgba(30, 30, 60, 0.6);
        --border-color: rgba(124, 58, 237, 0.3);
    }

    .stApp {
        background: linear-gradient(135deg, var(--bg-gradient-start) 0%, var(--bg-gradient-end) 100%);
    }

    .main-header {
        font-family: 'Space Grotesk', sans-serif;
        font-size: 3rem;
        font-weight: 700;
        background: linear-gradient(135deg, #7c3aed 0%, #a855f7 50%, #c084fc 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
        margin-bottom: 0.5rem;
        text-align: center;
    }

    .sub-header {
        font-family: 'Space Grotesk', sans-serif;
        color: var(--text-secondary);
        text-align: center;
        font-size: 1.1rem;
        margin-bottom: 2rem;
    }

    .feature-card {
        background: var(--card-bg);
        border: 1px solid var(--border-color);
        border-radius: 16px;
        padding: 1.5rem;
        margin: 0.75rem 0;
        backdrop-filter: blur(10px);
        transition: all 0.3s ease;
    }

    .feature-card:hover {
        border-color: var(--accent-primary);
        box-shadow: 0 0 30px rgba(124, 58, 237, 0.2);
        transform: translateY(-2px);
    }

    .feature-icon {
        font-size: 2.5rem;
        margin-bottom: 0.5rem;
    }

    .feature-title {
        font-family: 'Space Grotesk', sans-serif;
        font-size: 1.25rem;
        font-weight: 600;
        color: var(--text-primary);
        margin-bottom: 0.5rem;
    }

    .feature-desc {
        color: var(--text-secondary);
        font-size: 0.9rem;
        line-height: 1.5;
    }

    .status-badge {
        display: inline-block;
        padding: 0.25rem 0.75rem;
        border-radius: 9999px;
        font-size: 0.75rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }

    .status-connected {
        background: rgba(34, 197, 94, 0.2);
        color: #22c55e;
        border: 1px solid rgba(34, 197, 94, 0.3);
    }

    .status-disconnected {
        background: rgba(239, 68, 68, 0.2);
        color: #ef4444;
        border: 1px solid rgba(239, 68, 68, 0.3);
    }

    .metric-card {
        background: var(--card-bg);
        border: 1px solid var(--border-color);
        border-radius: 12px;
        padding: 1.25rem;
        text-align: center;
    }

    .metric-value {
        font-family: 'JetBrains Mono', monospace;
        font-size: 2rem;
        font-weight: 600;
        color: var(--accent-secondary);
    }

    .metric-label {
        color: var(--text-secondary);
        font-size: 0.85rem;
        margin-top: 0.25rem;
    }

    .stButton>button {
        background: linear-gradient(135deg, var(--accent-primary) 0%, var(--accent-secondary) 100%);
        color: white;
        border: none;
        border-radius: 8px;
        padding: 0.5rem 1.5rem;
        font-weight: 600;
        transition: all 0.3s ease;
    }

    .stButton>button:hover {
        transform: translateY(-2px);
        box-shadow: 0 4px 20px rgba(124, 58, 237, 0.4);
    }

    /* Sidebar styling */
    [data-testid="stSidebar"] {
        background: rgba(15, 15, 35, 0.95);
        border-right: 1px solid var(--border-color);
    }

    [data-testid="stSidebar"] .stMarkdown {
        color: var(--text-secondary);
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# Main content
st.markdown('<h1 class="main-header">🎬 AI Video Generator</h1>', unsafe_allow_html=True)
st.markdown(
    '<p class="sub-header">Transform your ideas into stunning videos with AI</p>',
    unsafe_allow_html=True,
)

# Check API status
try:
    client = get_client()
    health = client.health()
    api_status = "connected"
    config = client.config()
except Exception as e:
    api_status = "disconnected"
    health = None
    config = None

# Status indicator
col1, col2, col3 = st.columns([1, 2, 1])
with col2:
    if api_status == "connected":
        st.markdown(
            '<div style="text-align: center;"><span class="status-badge status-connected">● API Connected</span></div>',
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            '<div style="text-align: center;"><span class="status-badge status-disconnected">● API Disconnected</span></div>',
            unsafe_allow_html=True,
        )
        st.error("Cannot connect to API. Make sure the backend is running on port 8000.")

st.markdown("<br>", unsafe_allow_html=True)

# Feature cards
col1, col2 = st.columns(2)

with col1:
    st.markdown(
        """
        <div class="feature-card">
            <div class="feature-icon">📝</div>
            <div class="feature-title">Text to Video</div>
            <div class="feature-desc">
                Describe your scene in words and watch it come to life.
                Powered by Stable Video Diffusion and other state-of-the-art models.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(
        """
        <div class="feature-card">
            <div class="feature-icon">📋</div>
            <div class="feature-title">Job Queue</div>
            <div class="feature-desc">
                Track your generation jobs in real-time.
                Monitor progress, view results, and manage your queue.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

with col2:
    st.markdown(
        """
        <div class="feature-card">
            <div class="feature-icon">🖼️</div>
            <div class="feature-title">Image to Video</div>
            <div class="feature-desc">
                Animate any static image into a dynamic video.
                Control motion intensity and animation style.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(
        """
        <div class="feature-card">
            <div class="feature-icon">🎥</div>
            <div class="feature-title">Video Gallery</div>
            <div class="feature-desc">
                Browse all your generated videos.
                Preview, download, and organize your creations.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

st.markdown("<br>", unsafe_allow_html=True)

# Quick stats
if api_status == "connected":
    try:
        jobs = client.list_jobs(limit=100)
        videos = client.list_videos(limit=100)

        pending_count = len([j for j in jobs.get("jobs", []) if j["status"] == "pending"])
        processing_count = len([j for j in jobs.get("jobs", []) if j["status"] == "processing"])
        video_count = videos.get("total", 0)

        st.markdown("### 📊 Quick Stats")
        col1, col2, col3, col4 = st.columns(4)

        with col1:
            st.markdown(
                f"""
                <div class="metric-card">
                    <div class="metric-value">{pending_count}</div>
                    <div class="metric-label">Pending Jobs</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        with col2:
            st.markdown(
                f"""
                <div class="metric-card">
                    <div class="metric-value">{processing_count}</div>
                    <div class="metric-label">Processing</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        with col3:
            st.markdown(
                f"""
                <div class="metric-card">
                    <div class="metric-value">{video_count}</div>
                    <div class="metric-label">Videos Generated</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        with col4:
            providers = config.get("providers", []) if config else []
            cloud_available = any(p["id"] == "cloud" and p["available"] for p in providers)
            provider_text = "Cloud" if cloud_available else "Local Only"
            st.markdown(
                f"""
                <div class="metric-card">
                    <div class="metric-value" style="font-size: 1.25rem;">{provider_text}</div>
                    <div class="metric-label">Active Provider</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    except Exception as e:
        st.warning(f"Could not load stats: {e}")

st.markdown("<br>", unsafe_allow_html=True)

# Getting started section
st.markdown("### 🚀 Getting Started")
st.markdown(
    """
    1. **📝 Text to Video** - Go to the Text to Video page to generate from a prompt
    2. **🖼️ Image to Video** - Upload an image to animate it
    3. **📋 Job Queue** - Monitor your generation progress
    4. **🎥 Video Gallery** - Browse and download your videos

    *Select a page from the sidebar to begin!*
    """
)

# Sidebar info
with st.sidebar:
    st.markdown("### ⚙️ System Status")

    if api_status == "connected" and health:
        services = health.get("services", {})

        # Redis status
        redis = services.get("redis", {})
        redis_status = redis.get("status", "unknown")
        if redis_status == "connected":
            st.success("Redis: Connected")
        else:
            st.warning(f"Redis: {redis_status}")

        # Cloud provider
        cloud = services.get("cloud_provider", {})
        cloud_status = cloud.get("status", "unknown")
        if cloud_status == "configured":
            st.success("Cloud Provider: Ready")
        else:
            st.info("Cloud Provider: Not configured")

        # Local provider
        local = services.get("local_provider", {})
        st.info(f"Local Provider: {local.get('status', 'unknown')}")

    st.markdown("---")
    st.markdown("### 📖 About")
    st.markdown(
        """
        AI Video Generator uses state-of-the-art
        diffusion models to create videos from
        text prompts or animate images.

        **Models:**
        - Stable Video Diffusion
        - ModelScope Text2Video
        - AnimateDiff (local)
        """
    )

    st.markdown("---")
    st.markdown(
        """
        <div style="text-align: center; color: #64748b; font-size: 0.8rem;">
            v0.1.0 | Made with ❤️
        </div>
        """,
        unsafe_allow_html=True,
    )
