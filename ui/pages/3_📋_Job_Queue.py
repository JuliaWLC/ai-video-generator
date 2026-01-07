"""Job Queue page - monitor and manage generation jobs."""

import time
import streamlit as st
import sys
sys.path.insert(0, "..")
from utils.api_client import get_client

st.set_page_config(
    page_title="Job Queue - AI Video Generator",
    page_icon="📋",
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

    .job-card {
        background: var(--card-bg);
        border: 1px solid var(--border-color);
        border-radius: 12px;
        padding: 1.25rem;
        margin: 0.75rem 0;
        transition: all 0.3s ease;
    }

    .job-card:hover {
        border-color: var(--accent-primary);
    }

    .job-id {
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.85rem;
        color: var(--accent-secondary);
    }

    .job-prompt {
        color: var(--text-primary);
        font-size: 1rem;
        margin: 0.5rem 0;
    }

    .job-meta {
        color: var(--text-secondary);
        font-size: 0.85rem;
    }

    .status-pending {
        background: rgba(251, 191, 36, 0.2);
        color: #fbbf24;
        padding: 0.25rem 0.75rem;
        border-radius: 9999px;
        font-size: 0.75rem;
        font-weight: 600;
    }

    .status-processing {
        background: rgba(59, 130, 246, 0.2);
        color: #3b82f6;
        padding: 0.25rem 0.75rem;
        border-radius: 9999px;
        font-size: 0.75rem;
        font-weight: 600;
    }

    .status-completed {
        background: rgba(34, 197, 94, 0.2);
        color: #22c55e;
        padding: 0.25rem 0.75rem;
        border-radius: 9999px;
        font-size: 0.75rem;
        font-weight: 600;
    }

    .status-failed {
        background: rgba(239, 68, 68, 0.2);
        color: #ef4444;
        padding: 0.25rem 0.75rem;
        border-radius: 9999px;
        font-size: 0.75rem;
        font-weight: 600;
    }

    .status-cancelled {
        background: rgba(107, 114, 128, 0.2);
        color: #6b7280;
        padding: 0.25rem 0.75rem;
        border-radius: 9999px;
        font-size: 0.75rem;
        font-weight: 600;
    }

    .filter-section {
        background: var(--card-bg);
        border: 1px solid var(--border-color);
        border-radius: 12px;
        padding: 1rem;
        margin-bottom: 1.5rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown('<h1 class="page-header">📋 Job Queue</h1>', unsafe_allow_html=True)
st.markdown("Monitor and manage your video generation jobs.")

# Initialize client
try:
    client = get_client()
    api_connected = True
except Exception:
    api_connected = False

if not api_connected:
    st.error("❌ Cannot connect to API. Please ensure the backend is running.")
    st.stop()

# Filters and controls
with st.container():
    st.markdown('<div class="filter-section">', unsafe_allow_html=True)

    col1, col2, col3, col4, col5 = st.columns([2, 2, 2, 2, 2])

    with col1:
        status_filter = st.selectbox(
            "Status",
            options=["all", "pending", "processing", "completed", "failed", "cancelled"],
            format_func=lambda x: x.title() if x != "all" else "All Statuses",
        )

    with col2:
        provider_filter = st.selectbox(
            "Provider",
            options=["all", "cloud", "local"],
            format_func=lambda x: x.title() if x != "all" else "All Providers",
        )

    with col3:
        type_filter = st.selectbox(
            "Type",
            options=["all", "text-to-video", "image-to-video"],
            format_func=lambda x: x.replace("-", " ").title() if x != "all" else "All Types",
        )

    with col4:
        page_size = st.selectbox(
            "Per Page",
            options=[10, 20, 50],
            index=1,
        )

    with col5:
        auto_refresh = st.checkbox("Auto-refresh (5s)", value=False)

    st.markdown("</div>", unsafe_allow_html=True)

# Auto refresh logic
if auto_refresh:
    time.sleep(5)
    st.rerun()

# Manual refresh button
col_refresh, col_spacer = st.columns([1, 4])
with col_refresh:
    if st.button("🔄 Refresh"):
        st.rerun()

# Initialize pagination
if "job_page" not in st.session_state:
    st.session_state.job_page = 1

# Fetch jobs
try:
    jobs_response = client.list_jobs(
        page=st.session_state.job_page,
        limit=page_size,
        status=status_filter if status_filter != "all" else None,
        provider=provider_filter if provider_filter != "all" else None,
        generation_type=type_filter if type_filter != "all" else None,
    )

    jobs = jobs_response.get("jobs", [])
    total = jobs_response.get("total", 0)
    total_pages = jobs_response.get("total_pages", 1)

except Exception as e:
    st.error(f"Failed to fetch jobs: {e}")
    jobs = []
    total = 0
    total_pages = 1

# Stats bar
st.markdown("---")
col1, col2, col3, col4 = st.columns(4)
with col1:
    st.metric("Total Jobs", total)
with col2:
    pending = len([j for j in jobs if j.get("status") == "pending"])
    st.metric("Pending", pending)
with col3:
    processing = len([j for j in jobs if j.get("status") == "processing"])
    st.metric("Processing", processing)
with col4:
    completed = len([j for j in jobs if j.get("status") == "completed"])
    st.metric("Completed", completed)

st.markdown("---")

# Job list
if not jobs:
    st.info("No jobs found matching your filters.")
else:
    for job in jobs:
        job_id = job.get("id", "N/A")
        status = job.get("status", "unknown")
        prompt = job.get("prompt", "No prompt")[:100]
        gen_type = job.get("generation_type", "text-to-video")
        provider = job.get("provider", "unknown")
        model = job.get("model", "unknown")
        created_at = job.get("created_at", "")
        progress = job.get("progress", 0)

        # Status styling
        status_class = f"status-{status}"
        status_emoji = {
            "pending": "⏳",
            "processing": "🔄",
            "completed": "✅",
            "failed": "❌",
            "cancelled": "🚫",
        }.get(status, "❓")

        with st.container():
            st.markdown(
                f"""
                <div class="job-card">
                    <div style="display: flex; justify-content: space-between; align-items: center;">
                        <span class="job-id">{job_id}</span>
                        <span class="{status_class}">{status_emoji} {status.upper()}</span>
                    </div>
                    <div class="job-prompt">{prompt}{'...' if len(job.get('prompt', '')) > 100 else ''}</div>
                    <div class="job-meta">
                        {gen_type.replace('-', ' ').title()} • {provider.title()} • {model}
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            # Progress bar for processing jobs
            if status == "processing":
                st.progress(progress / 100, text=f"Progress: {progress}%")

            # Actions
            col_view, col_delete, col_spacer = st.columns([1, 1, 4])

            with col_view:
                if st.button("👁️ View Details", key=f"view_{job_id}"):
                    st.session_state.selected_job = job_id

            with col_delete:
                if status in ["pending", "processing"]:
                    if st.button("🚫 Cancel", key=f"cancel_{job_id}"):
                        try:
                            client.delete_job(job_id)
                            st.success("Job cancelled")
                            st.rerun()
                        except Exception as e:
                            st.error(f"Failed to cancel: {e}")
                elif status in ["completed", "failed", "cancelled"]:
                    if st.button("🗑️ Delete", key=f"delete_{job_id}"):
                        try:
                            client.delete_job(job_id)
                            st.success("Job deleted")
                            st.rerun()
                        except Exception as e:
                            st.error(f"Failed to delete: {e}")

# Job detail modal
if "selected_job" in st.session_state:
    job_id = st.session_state.selected_job

    st.markdown("---")
    st.markdown("### 📄 Job Details")

    try:
        job_detail = client.get_job(job_id)

        col1, col2 = st.columns(2)

        with col1:
            st.markdown("**Job ID:**")
            st.code(job_detail.get("id", "N/A"))

            st.markdown("**Status:**")
            st.write(job_detail.get("status", "unknown"))

            st.markdown("**Generation Type:**")
            st.write(job_detail.get("generation_type", "N/A"))

            st.markdown("**Provider:**")
            st.write(job_detail.get("provider", "N/A"))

            st.markdown("**Model:**")
            st.write(job_detail.get("model", "N/A"))

        with col2:
            st.markdown("**Created At:**")
            st.write(job_detail.get("created_at", "N/A"))

            st.markdown("**Started At:**")
            st.write(job_detail.get("started_at", "N/A") or "Not started")

            st.markdown("**Completed At:**")
            st.write(job_detail.get("completed_at", "N/A") or "Not completed")

            if job_detail.get("error_message"):
                st.markdown("**Error:**")
                st.error(job_detail.get("error_message"))

        st.markdown("**Prompt:**")
        st.text_area("", value=job_detail.get("prompt", ""), disabled=True, height=100)

        if job_detail.get("negative_prompt"):
            st.markdown("**Negative Prompt:**")
            st.text_area("", value=job_detail.get("negative_prompt", ""), disabled=True, height=60)

        # Settings
        settings = job_detail.get("settings", {})
        if settings:
            st.markdown("**Settings:**")
            st.json(settings)

        # Video link
        if job_detail.get("video_id") and job_detail.get("status") == "completed":
            st.success(f"✅ Video generated! Video ID: {job_detail.get('video_id')}")
            if st.button("🎥 View Video"):
                st.session_state.view_video = job_detail.get("video_id")

        if st.button("Close Details"):
            del st.session_state.selected_job
            st.rerun()

    except Exception as e:
        st.error(f"Failed to load job details: {e}")

# Pagination
if total_pages > 1:
    st.markdown("---")
    col1, col2, col3 = st.columns([1, 2, 1])

    with col1:
        if st.button("← Previous", disabled=st.session_state.job_page <= 1):
            st.session_state.job_page -= 1
            st.rerun()

    with col2:
        st.write(f"Page {st.session_state.job_page} of {total_pages}")

    with col3:
        if st.button("Next →", disabled=st.session_state.job_page >= total_pages):
            st.session_state.job_page += 1
            st.rerun()

