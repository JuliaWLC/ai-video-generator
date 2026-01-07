"""Shared UI components and helpers."""

import streamlit as st


def get_status_color(status: str) -> str:
    """Get color for job status."""
    colors = {
        "pending": "#fbbf24",
        "processing": "#3b82f6",
        "completed": "#22c55e",
        "failed": "#ef4444",
        "cancelled": "#6b7280",
    }
    return colors.get(status, "#94a3b8")


def get_status_emoji(status: str) -> str:
    """Get emoji for job status."""
    emojis = {
        "pending": "⏳",
        "processing": "🔄",
        "completed": "✅",
        "failed": "❌",
        "cancelled": "🚫",
    }
    return emojis.get(status, "❓")


def format_duration(seconds: float) -> str:
    """Format duration in seconds to human-readable format."""
    if seconds < 60:
        return f"{seconds:.1f}s"
    minutes = int(seconds // 60)
    secs = seconds % 60
    return f"{minutes}m {secs:.0f}s"


def format_file_size(bytes_size: int) -> str:
    """Format file size in bytes to human-readable format."""
    if bytes_size < 1024:
        return f"{bytes_size} B"
    elif bytes_size < 1024 * 1024:
        return f"{bytes_size / 1024:.1f} KB"
    elif bytes_size < 1024 * 1024 * 1024:
        return f"{bytes_size / 1024 / 1024:.2f} MB"
    else:
        return f"{bytes_size / 1024 / 1024 / 1024:.2f} GB"


def show_error_message(message: str, details: str | None = None):
    """Display a styled error message."""
    st.markdown(
        f"""
        <div style="
            background: rgba(239, 68, 68, 0.1);
            border: 1px solid rgba(239, 68, 68, 0.3);
            border-radius: 12px;
            padding: 1rem;
        ">
            <div style="color: #ef4444; font-weight: 600;">❌ {message}</div>
            {f'<div style="color: #94a3b8; font-size: 0.85rem; margin-top: 0.5rem;">{details}</div>' if details else ''}
        </div>
        """,
        unsafe_allow_html=True,
    )


def show_success_message(message: str, details: str | None = None):
    """Display a styled success message."""
    st.markdown(
        f"""
        <div style="
            background: rgba(34, 197, 94, 0.1);
            border: 1px solid rgba(34, 197, 94, 0.3);
            border-radius: 12px;
            padding: 1rem;
        ">
            <div style="color: #22c55e; font-weight: 600;">✅ {message}</div>
            {f'<div style="color: #94a3b8; font-size: 0.85rem; margin-top: 0.5rem;">{details}</div>' if details else ''}
        </div>
        """,
        unsafe_allow_html=True,
    )


def show_info_card(title: str, value: str, icon: str = "📊"):
    """Display an info card."""
    st.markdown(
        f"""
        <div style="
            background: rgba(30, 30, 60, 0.6);
            border: 1px solid rgba(124, 58, 237, 0.3);
            border-radius: 12px;
            padding: 1rem;
            text-align: center;
        ">
            <div style="font-size: 1.5rem;">{icon}</div>
            <div style="
                font-family: 'JetBrains Mono', monospace;
                font-size: 1.5rem;
                font-weight: 600;
                color: #a855f7;
            ">{value}</div>
            <div style="color: #94a3b8; font-size: 0.85rem;">{title}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def inject_custom_css():
    """Inject base custom CSS for all pages."""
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

        [data-testid="stSidebar"] {
            background: rgba(15, 15, 35, 0.95);
            border-right: 1px solid var(--border-color);
        }

        .stButton>button {
            background: linear-gradient(135deg, var(--accent-primary) 0%, var(--accent-secondary) 100%);
            color: white;
            border: none;
            border-radius: 8px;
            font-weight: 600;
            transition: all 0.3s ease;
        }

        .stButton>button:hover {
            transform: translateY(-2px);
            box-shadow: 0 4px 20px rgba(124, 58, 237, 0.4);
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

