"""Video Gallery page - browse, view, and manage generated videos."""

import streamlit as st
import sys
sys.path.insert(0, "..")
from utils.api_client import get_client

st.set_page_config(
    page_title="Video Gallery - AI Video Generator",
    page_icon="🎥",
    layout="wide",
)

# Custom CSS
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');

    :root {
        --bg-gradient-start: #0f0f23;
        --bg-gradient-end: #1a1a3e;
        --accent-primary: #7c3aed;
        --accent-secondary: #a855f7;
        --text-primary: #f8fafc;
        --text-secondary: #94a3b8;
        --card-bg: rgba(30, 30, 60, 0.6);
        --border-color: rgba(124, 58, 237, 0.3);
    }

    .stApp {
        background: linear-gradient(135deg, var(--bg-gradient-start) 0%, var(--bg-gradient-end) 100%);
    }

    .page-header {
        font-family: 'Space Grotesk', sans-serif;
        font-size: 2.5rem;
        font-weight: 700;
        background: linear-gradient(135deg, #7c3aed 0%, #a855f7 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }

    .video-card {
        background: var(--card-bg);
        border: 1px solid var(--border-color);
        border-radius: 16px;
        overflow: hidden;
        transition: all 0.3s ease;
        height: 100%;
    }

    .video-card:hover {
        border-color: var(--accent-primary);
        box-shadow: 0 0 30px rgba(124, 58, 237, 0.2);
        transform: translateY(-4px);
    }

    .video-thumbnail {
        width: 100%;
        aspect-ratio: 16/9;
        object-fit: cover;
        background: linear-gradient(135deg, #1a1a3e 0%, #0f0f23 100%);
        display: flex;
        align-items: center;
        justify-content: center;
    }

    .video-info {
        padding: 1rem;
    }

    .video-prompt {
        color: var(--text-primary);
        font-size: 0.9rem;
        margin-bottom: 0.5rem;
        display: -webkit-box;
        -webkit-line-clamp: 2;
        -webkit-box-orient: vertical;
        overflow: hidden;
    }

    .video-meta {
        color: var(--text-secondary);
        font-size: 0.8rem;
    }

    .filter-bar {
        background: var(--card-bg);
        border: 1px solid var(--border-color);
        border-radius: 12px;
        padding: 1rem;
        margin-bottom: 1.5rem;
    }

    .video-player-container {
        background: var(--card-bg);
        border: 1px solid var(--border-color);
        border-radius: 16px;
        padding: 1.5rem;
        margin: 1rem 0;
    }

    .empty-gallery {
        text-align: center;
        padding: 4rem 2rem;
        color: var(--text-secondary);
    }

    .empty-gallery-icon {
        font-size: 4rem;
        margin-bottom: 1rem;
        opacity: 0.5;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown('<h1 class="page-header">🎥 Video Gallery</h1>', unsafe_allow_html=True)
st.markdown("Browse and manage your generated videos.")

# Initialize client
try:
    client = get_client()
    config = client.config()
    api_connected = True
except Exception:
    api_connected = False
    config = None

if not api_connected:
    st.error("❌ Cannot connect to API. Please ensure the backend is running.")
    st.stop()

# Filter bar
with st.container():
    col1, col2, col3, col4 = st.columns([2, 2, 2, 2])

    with col1:
        provider_filter = st.selectbox(
            "Provider",
            options=["all", "cloud", "local"],
            format_func=lambda x: x.title() if x != "all" else "All Providers",
            key="gallery_provider",
        )

    with col2:
        # Get available models from config
        models = []
        if config:
            for provider in config.get("providers", []):
                for model in provider.get("models", []):
                    if model["id"] not in models:
                        models.append(model["id"])

        model_filter = st.selectbox(
            "Model",
            options=["all"] + models,
            format_func=lambda x: x.replace("-", " ").title() if x != "all" else "All Models",
            key="gallery_model",
        )

    with col3:
        sort_by = st.selectbox(
            "Sort By",
            options=["newest", "oldest"],
            format_func=lambda x: "Newest First" if x == "newest" else "Oldest First",
        )

    with col4:
        view_mode = st.radio(
            "View",
            options=["grid", "list"],
            format_func=lambda x: "🔲 Grid" if x == "grid" else "📋 List",
            horizontal=True,
        )

# Initialize pagination
if "video_page" not in st.session_state:
    st.session_state.video_page = 1

# Fetch videos
try:
    videos_response = client.list_videos(
        page=st.session_state.video_page,
        limit=12,
        provider=provider_filter if provider_filter != "all" else None,
        model=model_filter if model_filter != "all" else None,
    )

    videos = videos_response.get("videos", [])
    total = videos_response.get("total", 0)
    total_pages = videos_response.get("total_pages", 1)

except Exception as e:
    st.error(f"Failed to fetch videos: {e}")
    videos = []
    total = 0
    total_pages = 1

# Stats
st.markdown(f"**{total}** videos found")
st.markdown("---")

# Check if viewing specific video
if "view_video" in st.session_state:
    video_id = st.session_state.view_video

    try:
        video_info = client.get_video_info(video_id)

        st.markdown("### 🎬 Video Player")

        with st.container():
            st.markdown('<div class="video-player-container">', unsafe_allow_html=True)

            # Video player
            video_url = client.get_video_url(video_id, stream=True)
            st.video(video_url)

            # Video info
            col1, col2 = st.columns(2)

            with col1:
                st.markdown("**Prompt:**")
                st.write(video_info.get("prompt", "No prompt"))

                st.markdown("**Model:**")
                st.write(video_info.get("model", "N/A"))

            with col2:
                st.markdown("**Resolution:**")
                st.write(f"{video_info.get('width', 'N/A')}x{video_info.get('height', 'N/A')}")

                st.markdown("**Duration:**")
                duration = video_info.get("duration", 0)
                st.write(f"{duration:.1f} seconds")

                st.markdown("**File Size:**")
                file_size = video_info.get("file_size", 0)
                st.write(f"{file_size / 1024 / 1024:.2f} MB")

            st.markdown("</div>", unsafe_allow_html=True)

            # Actions
            col1, col2, col3 = st.columns([1, 1, 2])

            with col1:
                download_url = client.get_video_url(video_id)
                st.markdown(
                    f'<a href="{download_url}" download class="stButton"><button>⬇️ Download</button></a>',
                    unsafe_allow_html=True,
                )

            with col2:
                if st.button("🗑️ Delete Video"):
                    try:
                        client.delete_video(video_id)
                        del st.session_state.view_video
                        st.success("Video deleted!")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Failed to delete: {e}")

            with col3:
                if st.button("← Back to Gallery"):
                    del st.session_state.view_video
                    st.rerun()

    except Exception as e:
        st.error(f"Failed to load video: {e}")
        if st.button("← Back to Gallery"):
            del st.session_state.view_video
            st.rerun()

    st.stop()

# Video gallery
if not videos:
    st.markdown(
        """
        <div class="empty-gallery">
            <div class="empty-gallery-icon">🎬</div>
            <h3>No Videos Yet</h3>
            <p>Generate your first video using the Text to Video or Image to Video pages!</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
else:
    if view_mode == "grid":
        # Grid view - 3 columns
        cols = st.columns(3)

        for idx, video in enumerate(videos):
            col_idx = idx % 3
            video_id = video.get("id", "")
            prompt = video.get("prompt", "No prompt")[:80]
            model = video.get("model", "N/A")
            created = video.get("created_at", "")[:10]
            duration = video.get("duration", 0)

            with cols[col_idx]:
                st.markdown(
                    f"""
                    <div class="video-card">
                        <div class="video-thumbnail">🎬</div>
                        <div class="video-info">
                            <div class="video-prompt">{prompt}{'...' if len(video.get('prompt', '')) > 80 else ''}</div>
                            <div class="video-meta">
                                {model} • {duration:.1f}s • {created}
                            </div>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                col_a, col_b = st.columns(2)
                with col_a:
                    if st.button("▶️ Play", key=f"play_{video_id}"):
                        st.session_state.view_video = video_id
                        st.rerun()
                with col_b:
                    if st.button("🗑️", key=f"del_{video_id}"):
                        try:
                            client.delete_video(video_id)
                            st.success("Deleted!")
                            st.rerun()
                        except Exception as e:
                            st.error(f"Error: {e}")

                st.markdown("<br>", unsafe_allow_html=True)

    else:
        # List view
        for video in videos:
            video_id = video.get("id", "")
            prompt = video.get("prompt", "No prompt")
            model = video.get("model", "N/A")
            provider = video.get("provider", "N/A")
            created = video.get("created_at", "")
            duration = video.get("duration", 0)
            width = video.get("width", 0)
            height = video.get("height", 0)

            with st.container():
                col1, col2, col3 = st.columns([4, 2, 1])

                with col1:
                    st.markdown(f"**{prompt[:100]}{'...' if len(prompt) > 100 else ''}**")
                    st.caption(f"🎯 {model} • {provider.title()} • {width}x{height} • {duration:.1f}s")

                with col2:
                    st.caption(f"📅 {created[:10] if created else 'N/A'}")

                with col3:
                    if st.button("▶️", key=f"list_play_{video_id}"):
                        st.session_state.view_video = video_id
                        st.rerun()

            st.markdown("---")

# Pagination
if total_pages > 1:
    st.markdown("---")
    col1, col2, col3 = st.columns([1, 2, 1])

    with col1:
        if st.button("← Previous", disabled=st.session_state.video_page <= 1, key="prev_video"):
            st.session_state.video_page -= 1
            st.rerun()

    with col2:
        st.markdown(
            f"<div style='text-align: center;'>Page {st.session_state.video_page} of {total_pages}</div>",
            unsafe_allow_html=True,
        )

    with col3:
        if st.button("Next →", disabled=st.session_state.video_page >= total_pages, key="next_video"):
            st.session_state.video_page += 1
            st.rerun()

