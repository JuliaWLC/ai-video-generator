"""Image to Video generation page."""

import streamlit as st
import sys
sys.path.insert(0, "..")
from utils.api_client import get_client

st.set_page_config(
    page_title="Image to Video - AI Video Generator",
    page_icon="🖼️",
    layout="wide",
)

# Custom CSS
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@400;500;600;700&display=swap');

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

    .section-header {
        font-family: 'Space Grotesk', sans-serif;
        font-size: 1.25rem;
        font-weight: 600;
        color: var(--text-primary);
        margin: 1.5rem 0 1rem 0;
        padding-bottom: 0.5rem;
        border-bottom: 1px solid var(--border-color);
    }

    .upload-area {
        background: var(--card-bg);
        border: 2px dashed var(--border-color);
        border-radius: 16px;
        padding: 2rem;
        text-align: center;
        transition: all 0.3s ease;
    }

    .upload-area:hover {
        border-color: var(--accent-primary);
    }

    .preview-container {
        background: var(--card-bg);
        border: 1px solid var(--border-color);
        border-radius: 12px;
        padding: 1rem;
        display: flex;
        justify-content: center;
        align-items: center;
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

st.markdown('<h1 class="page-header">🖼️ Image to Video</h1>', unsafe_allow_html=True)
st.markdown("Animate your images into dynamic videos using AI.")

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
    st.warning("⚠️ No AI providers are currently available.")
    st.stop()

# Main layout
col_main, col_settings = st.columns([2, 1])

with col_main:
    st.markdown('<div class="section-header">Upload Image</div>', unsafe_allow_html=True)

    uploaded_file = st.file_uploader(
        "Choose an image to animate",
        type=["png", "jpg", "jpeg", "webp"],
        help="Supported formats: PNG, JPG, JPEG, WebP. Max size: 10MB",
    )

    if uploaded_file:
        # Show preview
        st.markdown("**Preview:**")
        st.image(uploaded_file, caption="Uploaded image", use_container_width=True)

        # File info
        file_size = len(uploaded_file.getvalue()) / 1024
        st.caption(f"📁 {uploaded_file.name} ({file_size:.1f} KB)")

    st.markdown('<div class="section-header">Optional Prompt</div>', unsafe_allow_html=True)

    prompt = st.text_area(
        "Motion description (optional)",
        placeholder="Describe the motion you want: flowing water, swaying trees, walking person...",
        height=100,
        help="Optional: Describe how you want the image to animate",
    )

    negative_prompt = st.text_area(
        "Negative prompt (optional)",
        placeholder="What to avoid in the animation...",
        height=60,
    )

    st.markdown("<br>", unsafe_allow_html=True)
    generate_clicked = st.button("🚀 Animate Image", type="primary", use_container_width=True)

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
    image_to_video_models = [m for m in models if m.get("supports_image_to_video", False)]

    if image_to_video_models:
        model_options = {m["id"]: m["name"] for m in image_to_video_models}
        selected_model = st.selectbox(
            "Model",
            options=list(model_options.keys()),
            format_func=lambda x: model_options[x],
        )
    else:
        st.warning("No image-to-video models available for this provider")
        selected_model = None

    st.markdown("---")

    # Animation settings
    st.markdown("**Animation Settings**")

    defaults = config.get("defaults", {})

    fps = st.slider(
        "FPS (frames per second)",
        min_value=4,
        max_value=24,
        value=defaults.get("fps", 8),
    )

    num_frames = st.slider(
        "Number of Frames",
        min_value=16,
        max_value=50,
        value=defaults.get("num_frames", 25),
        help=f"~{defaults.get('num_frames', 25) / defaults.get('fps', 8):.1f}s video at current FPS",
    )

    motion_bucket_id = st.slider(
        "Motion Intensity",
        min_value=1,
        max_value=255,
        value=127,
        help="Higher = more motion (1-255)",
    )

    noise_aug_strength = st.slider(
        "Noise Augmentation",
        min_value=0.0,
        max_value=0.5,
        value=0.02,
        step=0.01,
        help="Amount of noise to add to the image",
    )

    st.markdown("---")

    # Advanced settings
    with st.expander("🔧 Advanced Settings"):
        num_inference_steps = st.slider(
            "Inference Steps",
            min_value=10,
            max_value=50,
            value=defaults.get("num_inference_steps", 25),
        )

        use_seed = st.checkbox("Use specific seed")
        if use_seed:
            seed = st.number_input("Seed", min_value=0, max_value=2147483647, value=42)
        else:
            seed = None

# Handle generation
if generate_clicked:
    if not uploaded_file:
        st.error("Please upload an image!")
    elif not selected_model:
        st.error("Please select a model!")
    else:
        try:
            with st.spinner("Submitting animation job..."):
                # Reset file position
                uploaded_file.seek(0)

                result = client.generate_image_to_video(
                    image=uploaded_file,
                    filename=uploaded_file.name,
                    prompt=prompt if prompt else None,
                    negative_prompt=negative_prompt if negative_prompt else None,
                    provider=selected_provider_id,
                    model=selected_model,
                    fps=fps,
                    num_frames=num_frames,
                    motion_bucket_id=motion_bucket_id,
                    noise_aug_strength=noise_aug_strength,
                    num_inference_steps=num_inference_steps,
                    seed=seed,
                )

            st.markdown(
                f"""
                <div class="success-box">
                    <h4>✅ Animation Job Submitted!</h4>
                    <p><strong>Job ID:</strong> <code>{result.get('job_id', 'N/A')}</code></p>
                    <p><strong>Status:</strong> {result.get('status', 'pending')}</p>
                    <p>Check the Job Queue page to monitor progress.</p>
                </div>
                """,
                unsafe_allow_html=True,
            )

            # Store job ID in session state
            if "recent_jobs" not in st.session_state:
                st.session_state.recent_jobs = []
            st.session_state.recent_jobs.insert(0, result.get("job_id"))
            st.session_state.recent_jobs = st.session_state.recent_jobs[:10]

        except Exception as e:
            st.error(f"Failed to submit job: {str(e)}")

# Tips section
st.markdown("---")
st.markdown("### 💡 Tips for Best Results")

col1, col2 = st.columns(2)
with col1:
    st.markdown(
        """
        **Image Quality:**
        - Use high-resolution images (1024x576 or similar)
        - Avoid heavily compressed JPEGs
        - Choose images with clear subjects
        """
    )

with col2:
    st.markdown(
        """
        **Animation Settings:**
        - Lower motion for subtle animations
        - Higher motion for dramatic effects
        - More frames = longer, smoother video
        """
    )

