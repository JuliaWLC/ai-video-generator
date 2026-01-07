"""Text to Video generation page."""

import streamlit as st

import sys
sys.path.insert(0, "..")
from utils.api_client import get_client

st.set_page_config(
    page_title="Text to Video - AI Video Generator",
    page_icon="📝",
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
        margin-bottom: 0.5rem;
    }

    .section-header {
        font-family: 'Space Grotesk', sans-serif;
        font-size: 1.25rem;
        font-weight: 600;
        color: var(--text-primary);
        margin: 1.5rem 0 1rem 0;
        padding-bottom: 0.5rem;
        border-bottom: 1px solid var(--border-color);
    }

    .settings-card {
        background: var(--card-bg);
        border: 1px solid var(--border-color);
        border-radius: 12px;
        padding: 1.25rem;
        margin: 0.5rem 0;
    }

    .prompt-area textarea {
        background: var(--card-bg) !important;
        border: 1px solid var(--border-color) !important;
        border-radius: 12px !important;
        color: var(--text-primary) !important;
        font-size: 1rem !important;
    }

    .stButton>button[kind="primary"] {
        background: linear-gradient(135deg, var(--accent-primary) 0%, var(--accent-secondary) 100%);
        color: white;
        border: none;
        border-radius: 8px;
        padding: 0.75rem 2rem;
        font-weight: 600;
        font-size: 1.1rem;
        width: 100%;
    }

    .success-box {
        background: rgba(34, 197, 94, 0.1);
        border: 1px solid rgba(34, 197, 94, 0.3);
        border-radius: 12px;
        padding: 1rem;
        color: #22c55e;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown('<h1 class="page-header">📝 Text to Video</h1>', unsafe_allow_html=True)
st.markdown("Generate videos from text descriptions using AI models.")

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

# Get providers and models from config
providers = config.get("providers", [])
available_providers = [p for p in providers if p.get("available", False)]

if not available_providers:
    st.warning("⚠️ No AI providers are currently available. Please configure a provider.")
    st.stop()

# Main layout
col_main, col_settings = st.columns([2, 1])

with col_main:
    st.markdown('<div class="section-header">Prompt</div>', unsafe_allow_html=True)

    prompt = st.text_area(
        "Describe your video",
        placeholder="A serene sunset over the ocean, waves gently rolling onto a sandy beach. The sky is painted in shades of orange, pink, and purple...",
        height=150,
        label_visibility="collapsed",
        key="prompt_input",
    )

    negative_prompt = st.text_area(
        "Negative prompt (optional)",
        placeholder="What to avoid: blurry, low quality, distorted, ugly...",
        height=80,
        help="Describe what you don't want to see in the video",
    )

    # Generate button
    st.markdown("<br>", unsafe_allow_html=True)
    generate_clicked = st.button("🚀 Generate Video", type="primary", use_container_width=True)

with col_settings:
    st.markdown('<div class="section-header">Settings</div>', unsafe_allow_html=True)

    # Provider selection
    provider_options = {p["id"]: p["name"] for p in available_providers}
    selected_provider_id = st.selectbox(
        "Provider",
        options=list(provider_options.keys()),
        format_func=lambda x: provider_options[x],
    )

    # Get models for selected provider
    selected_provider = next(p for p in providers if p["id"] == selected_provider_id)
    models = selected_provider.get("models", [])
    text_to_video_models = [m for m in models if m.get("supports_text_to_video", False)]

    if text_to_video_models:
        model_options = {m["id"]: m["name"] for m in text_to_video_models}
        selected_model = st.selectbox(
            "Model",
            options=list(model_options.keys()),
            format_func=lambda x: model_options[x],
        )
    else:
        st.warning("No text-to-video models available for this provider")
        selected_model = None

    st.markdown("---")

    # Video settings
    st.markdown("**Video Settings**")

    defaults = config.get("defaults", {})

    duration = st.slider(
        "Duration (seconds)",
        min_value=2,
        max_value=10,
        value=defaults.get("duration", 4),
    )

    col_w, col_h = st.columns(2)
    with col_w:
        width = st.selectbox(
            "Width",
            options=[512, 768, 1024],
            index=2 if defaults.get("width", 1024) == 1024 else 0,
        )
    with col_h:
        height = st.selectbox(
            "Height",
            options=[320, 576, 768],
            index=1 if defaults.get("height", 576) == 576 else 0,
        )

    fps = st.slider(
        "FPS",
        min_value=4,
        max_value=24,
        value=defaults.get("fps", 8),
    )

    num_frames = st.slider(
        "Number of Frames",
        min_value=16,
        max_value=50,
        value=defaults.get("num_frames", 25),
    )

    st.markdown("---")

    # Advanced settings
    with st.expander("🔧 Advanced Settings"):
        num_inference_steps = st.slider(
            "Inference Steps",
            min_value=10,
            max_value=50,
            value=defaults.get("num_inference_steps", 25),
            help="More steps = higher quality but slower",
        )

        guidance_scale = st.slider(
            "Guidance Scale",
            min_value=1.0,
            max_value=20.0,
            value=float(defaults.get("guidance_scale", 7.5)),
            step=0.5,
            help="How closely to follow the prompt",
        )

        use_seed = st.checkbox("Use specific seed")
        if use_seed:
            seed = st.number_input("Seed", min_value=0, max_value=2147483647, value=42)
        else:
            seed = None

# Handle generation
if generate_clicked:
    if not prompt:
        st.error("Please enter a prompt!")
    elif not selected_model:
        st.error("Please select a model!")
    else:
        try:
            with st.spinner("Submitting generation job..."):
                result = client.generate_text_to_video(
                    prompt=prompt,
                    negative_prompt=negative_prompt if negative_prompt else None,
                    provider=selected_provider_id,
                    model=selected_model,
                    duration=duration,
                    width=width,
                    height=height,
                    fps=fps,
                    num_frames=num_frames,
                    num_inference_steps=num_inference_steps,
                    guidance_scale=guidance_scale,
                    seed=seed,
                )

            st.markdown(
                f"""
                <div class="success-box">
                    <h4>✅ Job Submitted Successfully!</h4>
                    <p><strong>Job ID:</strong> <code>{result.get('job_id', 'N/A')}</code></p>
                    <p><strong>Status:</strong> {result.get('status', 'pending')}</p>
                    <p>Check the Job Queue page to monitor progress.</p>
                </div>
                """,
                unsafe_allow_html=True,
            )

            # Store job ID in session state for quick access
            if "recent_jobs" not in st.session_state:
                st.session_state.recent_jobs = []
            st.session_state.recent_jobs.insert(0, result.get("job_id"))
            st.session_state.recent_jobs = st.session_state.recent_jobs[:10]  # Keep last 10

        except Exception as e:
            st.error(f"Failed to submit job: {str(e)}")

# Show recent jobs
if "recent_jobs" in st.session_state and st.session_state.recent_jobs:
    st.markdown('<div class="section-header">Recent Jobs</div>', unsafe_allow_html=True)

    for job_id in st.session_state.recent_jobs[:5]:
        try:
            job = client.get_job_status(job_id)
            status = job.get("status", "unknown")
            status_emoji = {
                "pending": "⏳",
                "processing": "🔄",
                "completed": "✅",
                "failed": "❌",
                "cancelled": "🚫",
            }.get(status, "❓")

            col1, col2, col3 = st.columns([3, 1, 1])
            with col1:
                st.code(job_id)
            with col2:
                st.write(f"{status_emoji} {status}")
            with col3:
                if status == "processing":
                    st.progress(job.get("progress", 0) / 100)

        except Exception:
            st.write(f"Job {job_id}: Unable to fetch status")

