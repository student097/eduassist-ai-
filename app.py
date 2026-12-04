"""EduAssist AI — Smart University Student Support System.

A Streamlit web application that connects university students to an n8n Cloud
automation workflow backed by Google Gemini via a secure HTTP POST webhook.
"""

from __future__ import annotations

from datetime import datetime
import html
from typing import Dict, List, Optional, Tuple
from urllib.parse import urlparse

import requests
import streamlit as st

# ---------------------------------------------------------------------------
# Application Configuration & Constants
# ---------------------------------------------------------------------------

APP_TITLE = "EduAssist AI"
APP_SUBTITLE = "Your Intelligent University Learning Companion"
REQUEST_TIMEOUT_SECONDS = 45

SUBJECTS: List[str] = [
    "Mathematics",
    "Computer Science",
    "Statistics",
    "Physics",
    "General Studies",
]

SUBJECT_DETAILS: Dict[str, Dict[str, str]] = {
    "Mathematics": {
        "icon": "📐",
        "focus": "Calculus, Linear Algebra, Differential Equations & Proofs",
        "sample": "Explain the intuition behind eigenvalues and eigenvectors with a simple 2x2 matrix example.",
    },
    "Computer Science": {
        "icon": "💻",
        "focus": "Algorithms, Data Structures, Systems, Databases & Software Design",
        "sample": "Compare Dijkstra's algorithm and Bellman-Ford for shortest paths, including time complexity.",
    },
    "Statistics": {
        "icon": "📊",
        "focus": "Probability, Hypothesis Testing, Regression & Bayesian Inference",
        "sample": "What is the difference between a p-value and a confidence interval in hypothesis testing?",
    },
    "Physics": {
        "icon": "⚛️",
        "focus": "Classical Mechanics, Electromagnetism, Thermodynamics & Quantum",
        "sample": "Derive the relationship between electric potential and electric field for a point charge.",
    },
    "General Studies": {
        "icon": "📚",
        "focus": "Academic Writing, Research Methods, Critical Thinking & Humanities",
        "sample": "How do I structure a strong literature review for an undergraduate research paper?",
    },
}


# ---------------------------------------------------------------------------
# Styling
# ---------------------------------------------------------------------------

def inject_custom_css() -> None:
    """Inject responsive academic styling for desktop and mobile viewports."""
    st.markdown(
        """
        <style>
        /* Layout spacing */
        .block-container {
            max-width: 1040px;
            padding-top: 1.75rem;
            padding-bottom: 3rem;
        }

        /* Hero Header */
        .edu-hero {
            background: linear-gradient(135deg, #0f172a 0%, #1e3a8a 60%, #1d4ed8 100%);
            color: #ffffff;
            border-radius: 16px;
            padding: 1.75rem 2rem;
            margin-bottom: 1.5rem;
            box-shadow: 0 10px 28px rgba(15, 23, 42, 0.14);
            border: 1px solid rgba(255, 255, 255, 0.12);
        }

        .edu-hero-badge {
            display: inline-block;
            background: rgba(255, 255, 255, 0.14);
            color: #e0f2fe;
            font-size: 0.78rem;
            font-weight: 600;
            letter-spacing: 0.06em;
            text-transform: uppercase;
            padding: 0.28rem 0.7rem;
            border-radius: 6px;
            margin-bottom: 0.7rem;
        }

        .edu-hero-title {
            font-size: 2.15rem;
            font-weight: 800;
            letter-spacing: -0.02em;
            line-height: 1.15;
            margin: 0 0 0.35rem 0;
            color: #ffffff;
        }

        .edu-hero-subtitle {
            font-size: 1.08rem;
            font-weight: 500;
            color: #dbeafe;
            margin: 0 0 0.65rem 0;
        }

        .edu-hero-desc {
            font-size: 0.94rem;
            line-height: 1.55;
            color: #cbd5e1;
            margin: 0;
            max-width: 720px;
        }

        /* Welcome subject cards */
        .edu-card {
            background: #f8fafc;
            border: 1px solid #e2e8f0;
            border-radius: 12px;
            padding: 1rem 1.1rem;
            height: 100%;
            margin-bottom: 0.65rem;
        }

        .edu-card-title {
            font-size: 0.98rem;
            font-weight: 700;
            color: #0f172a;
            margin-bottom: 0.25rem;
        }

        .edu-card-focus {
            font-size: 0.84rem;
            line-height: 1.45;
            color: #475569;
            margin: 0;
        }

        /* Conversation metadata pill */
        .edu-meta-row {
            display: flex;
            align-items: center;
            gap: 0.5rem;
            margin-bottom: 0.35rem;
            flex-wrap: wrap;
        }

        .edu-subject-tag {
            display: inline-block;
            background: #eff6ff;
            color: #1d4ed8;
            border: 1px solid #bfdbfe;
            font-size: 0.76rem;
            font-weight: 600;
            padding: 0.14rem 0.55rem;
            border-radius: 6px;
        }

        .edu-timestamp {
            font-size: 0.76rem;
            color: #64748b;
        }

        /* Question composer container */
        .edu-section-label {
            font-size: 0.85rem;
            font-weight: 700;
            letter-spacing: 0.04em;
            text-transform: uppercase;
            color: #475569;
            margin-bottom: 0.45rem;
        }

        /* Responsive adjustments for mobile screens */
        @media (max-width: 768px) {
            .block-container {
                padding-top: 1rem;
                padding-left: 0.9rem;
                padding-right: 0.9rem;
            }

            .edu-hero {
                padding: 1.25rem 1.2rem;
                border-radius: 12px;
            }

            .edu-hero-title {
                font-size: 1.6rem;
            }

            .edu-hero-subtitle {
                font-size: 0.96rem;
            }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------------------
# Secrets & n8n Webhook Integration
# ---------------------------------------------------------------------------

def get_webhook_config() -> Tuple[Optional[str], Dict[str, str], Optional[str]]:
    """Load and validate the n8n production webhook URL from Streamlit secrets.

    Returns:
        Tuple of (webhook_url, optional_headers, error_message).
    """
    try:
        raw_url = st.secrets["N8N_WEBHOOK_URL"]
    except KeyError:
        return (
            None,
            {},
            (
                "Missing `N8N_WEBHOOK_URL` in Streamlit secrets. "
                "Add `N8N_WEBHOOK_URL = \"https://your-instance.app.n8n.cloud/webhook/...\"` "
                "to `.streamlit/secrets.toml` (or App Secrets in Streamlit Cloud)."
            ),
        )
    except Exception:
        return (
            None,
            {},
            (
                "Streamlit secrets file not found. Copy `.streamlit/secrets.toml.example` "
                "to `.streamlit/secrets.toml` and set your n8n production `N8N_WEBHOOK_URL`."
            ),
        )

    if not isinstance(raw_url, str) or not raw_url.strip():
        return (
            None,
            {},
            "`N8N_WEBHOOK_URL` in `.streamlit/secrets.toml` is empty. Please provide your n8n production webhook URL.",
        )

    webhook_url = raw_url.strip()
    parsed = urlparse(webhook_url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        return (
            None,
            {},
            "`N8N_WEBHOOK_URL` must be a valid `http://` or `https://` URL.",
        )

    if "your-n8n-instance" in webhook_url:
        return (
            None,
            {},
            (
                "`N8N_WEBHOOK_URL` is still set to the example placeholder. "
                "Replace it in `.streamlit/secrets.toml` with your active n8n Cloud production webhook URL."
            ),
        )

    headers: Dict[str, str] = {
        "Content-Type": "application/json",
        "Accept": "application/json",
    }

    # Support optional header authentication if configured in secrets.
    try:
        auth_header_name = st.secrets.get("N8N_AUTH_HEADER_NAME", "")
        auth_header_value = st.secrets.get("N8N_AUTH_HEADER_VALUE", "")
        if isinstance(auth_header_name, str) and isinstance(auth_header_value, str):
            if auth_header_name.strip() and auth_header_value.strip():
                headers[auth_header_name.strip()] = auth_header_value.strip()
    except Exception:
        pass

    return webhook_url, headers, None


def extract_answer_from_response(data: object) -> Optional[str]:
    """Extract the 'answer' text from the n8n JSON response payload."""
    if isinstance(data, dict):
        answer = data.get("answer")
        if answer is not None and str(answer).strip():
            return str(answer).strip()
        return None

    # Handle n8n 'Respond with All Incoming Items' returning a single-element list.
    if isinstance(data, list) and len(data) > 0 and isinstance(data[0], dict):
        answer = data[0].get("answer")
        if answer is not None and str(answer).strip():
            return str(answer).strip()

    return None


def ask_n8n_assistant(question: str, subject: str) -> Tuple[Optional[str], Optional[str]]:
    """Send a student question and subject to the n8n webhook and return the AI answer.

    Args:
        question: The student's question text.
        subject: Selected academic subject.

    Returns:
        Tuple of (answer_text, error_message).
    """
    webhook_url, headers, config_error = get_webhook_config()
    if config_error or not webhook_url:
        return None, config_error or "Webhook configuration error."

    payload = {
        "question": question,
        "subject": subject,
    }

    try:
        response = requests.post(
            webhook_url,
            json=payload,
            headers=headers,
            timeout=REQUEST_TIMEOUT_SECONDS,
        )
        response.raise_for_status()
    except requests.exceptions.Timeout:
        return (
            None,
            (
                f"The request timed out after {REQUEST_TIMEOUT_SECONDS} seconds. "
                "Your n8n workflow or Gemini model may be taking longer than usual—please try again."
            ),
        )
    except requests.exceptions.ConnectionError:
        return (
            None,
            (
                "Could not connect to the n8n webhook URL. "
                "Check your internet connection and verify `N8N_WEBHOOK_URL` in `.streamlit/secrets.toml`."
            ),
        )
    except requests.exceptions.HTTPError as exc:
        status_code = exc.response.status_code if exc.response is not None else "Unknown"
        if status_code == 404:
            hint = (
                "Ensure your n8n workflow is **Active** (toggle switched ON) and that you are using "
                "the **Production URL** rather than a temporary Test URL."
            )
        elif status_code in (401, 403):
            hint = "The n8n webhook rejected authentication credentials. Check your webhook auth settings."
        elif status_code == 429:
            hint = "Rate limit reached on n8n or Gemini. Wait a moment and try again."
        elif isinstance(status_code, int) and status_code >= 500:
            hint = "An internal error occurred inside the n8n workflow. Check the Executions tab in n8n Cloud."
        else:
            hint = "Verify the n8n Webhook trigger accepts POST requests with JSON bodies."
        return None, f"Webhook returned HTTP {status_code}. {hint}"
    except requests.exceptions.RequestException as exc:
        return None, f"Unexpected network error while contacting n8n: {exc}"

    try:
        response_json = response.json()
    except ValueError:
        return (
            None,
            (
                "Received a non-JSON response from n8n. Configure your n8n **Respond to Webhook** node "
                'to return JSON in the format `{"answer": "..."}`.'
            ),
        )

    answer = extract_answer_from_response(response_json)
    if not answer:
        received_keys = (
            ", ".join(response_json.keys())
            if isinstance(response_json, dict) and response_json
            else type(response_json).__name__
        )
        return (
            None,
            (
                'The webhook response did not contain a valid `"answer"` field '
                f"(received: `{received_keys}`). Update your n8n **Respond to Webhook** node "
                'to return `{"answer": "..."}`.'
            ),
        )

    return answer, None


# ---------------------------------------------------------------------------
# Session State Helpers
# ---------------------------------------------------------------------------

def init_session_state() -> None:
    """Initialize Streamlit session state keys safely."""
    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "question_input" not in st.session_state:
        st.session_state.question_input = ""
    if "subject_select" not in st.session_state:
        st.session_state.subject_select = SUBJECTS[0]
    if "pending_clear_input" not in st.session_state:
        st.session_state.pending_clear_input = False
    if "pending_sample" not in st.session_state:
        st.session_state.pending_sample = None
    if "last_error" not in st.session_state:
        st.session_state.last_error = None


def apply_pending_widget_updates() -> None:
    """Apply deferred state updates before widgets are instantiated."""
    if st.session_state.pending_clear_input:
        st.session_state.question_input = ""
        st.session_state.pending_clear_input = False

    if st.session_state.pending_sample is not None:
        sample_subject, sample_question = st.session_state.pending_sample
        st.session_state.subject_select = sample_subject
        st.session_state.question_input = sample_question
        st.session_state.pending_sample = None


def clear_conversation() -> None:
    """Clear conversation history and any transient error banner."""
    st.session_state.messages = []
    st.session_state.last_error = None


def load_sample_prompt(subject: str, question: str) -> None:
    """Queue a sample subject and question to populate the input controls."""
    st.session_state.pending_sample = (subject, question)
    st.session_state.last_error = None


# ---------------------------------------------------------------------------
# UI Rendering Components
# ---------------------------------------------------------------------------

def render_hero() -> None:
    """Render the academic homepage hero banner."""
    st.markdown(
        f"""
        <div class="edu-hero">
            <div class="edu-hero-badge">University Academic Assistant</div>
            <h1 class="edu-hero-title">🎓 {html.escape(APP_TITLE)}</h1>
            <p class="edu-hero-subtitle">{html.escape(APP_SUBTITLE)}</p>
            <p class="edu-hero-desc">
                Select your course subject and ask complex conceptual, mathematical, programming,
                or research questions. Receive structured explanations tailored for university-level study.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_sidebar() -> None:
    """Render the academic guide and session controls in the sidebar."""
    with st.sidebar:
        st.markdown(f"### 🎓 {APP_TITLE}")
        st.caption(APP_SUBTITLE)
        st.divider()

        st.markdown("#### How to Use")
        st.markdown(
            "1. **Choose a subject** matching your course.\n"
            "2. **Type your question** clearly, including context or formulas.\n"
            "3. Click **Ask AI** to receive a tailored explanation."
        )

        st.divider()
        st.markdown("#### Supported Subjects")
        for subject in SUBJECTS:
            info = SUBJECT_DETAILS[subject]
            st.markdown(f"**{info['icon']} {subject}**  \n{info['focus']}")

        st.divider()
        question_count = sum(1 for msg in st.session_state.messages if msg["role"] == "user")
        st.metric(label="Questions This Session", value=question_count)

        if st.button(
            "🗑️ Clear Chat",
            key="sidebar_clear_chat",
            use_container_width=True,
            disabled=len(st.session_state.messages) == 0,
        ):
            clear_conversation()
            st.rerun()


def render_welcome_cards() -> None:
    """Render subject overview and clickable sample questions when chat is empty."""
    st.markdown('<div class="edu-section-label">Explore Subjects & Sample Prompts</div>', unsafe_allow_html=True)

    for row_start in range(0, len(SUBJECTS), 2):
        cols = st.columns(2)
        for offset in range(2):
            idx = row_start + offset
            if idx >= len(SUBJECTS):
                break
            subject = SUBJECTS[idx]
            info = SUBJECT_DETAILS[subject]
            with cols[offset]:
                st.markdown(
                    f"""
                    <div class="edu-card">
                        <div class="edu-card-title">{html.escape(info['icon'])} {html.escape(subject)}</div>
                        <p class="edu-card-focus">{html.escape(info['focus'])}</p>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                st.button(
                    f"Try {subject} prompt",
                    key=f"sample_btn_{idx}",
                    on_click=load_sample_prompt,
                    args=(subject, info["sample"]),
                    use_container_width=True,
                )


def render_conversation_history() -> None:
    """Render all messages stored in the current session."""
    header_col, action_col = st.columns([4, 1])
    with header_col:
        st.markdown("### Study Conversation")
    with action_col:
        if st.button("🗑️ Clear Chat", key="main_clear_chat", use_container_width=True):
            clear_conversation()
            st.rerun()

    for message in st.session_state.messages:
        role = message["role"]
        subject = message.get("subject", "General Studies")
        timestamp = message.get("timestamp", "")
        icon = SUBJECT_DETAILS.get(subject, {}).get("icon", "📘")

        if role == "user":
            with st.chat_message("user", avatar="🧑‍🎓"):
                st.markdown(
                    f"""
                    <div class="edu-meta-row">
                        <span class="edu-subject-tag">{html.escape(icon)} {html.escape(subject)}</span>
                        <span class="edu-timestamp">{html.escape(timestamp)}</span>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                st.markdown(message["content"])
        else:
            with st.chat_message("assistant", avatar="🎓"):
                st.markdown(
                    f"""
                    <div class="edu-meta-row">
                        <span class="edu-subject-tag">{html.escape(APP_TITLE)} • {html.escape(subject)}</span>
                        <span class="edu-timestamp">{html.escape(timestamp)}</span>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                st.markdown(message["content"])


def render_question_composer() -> None:
    """Render subject selector, question input area, and Ask AI / Clear Chat controls."""
    st.divider()
    st.markdown('<div class="edu-section-label">Ask a Question</div>', unsafe_allow_html=True)

    selected_subject = st.selectbox(
        "Subject",
        options=SUBJECTS,
        key="subject_select",
        help="Select the academic subject so the AI frames its explanation appropriately.",
    )

    subject_focus = SUBJECT_DETAILS[selected_subject]["focus"]
    question_text = st.text_area(
        "Your Question",
        key="question_input",
        height=130,
        placeholder=f"Ask a {selected_subject} question (e.g., {SUBJECT_DETAILS[selected_subject]['sample']})",
        help=f"Topics: {subject_focus}",
    )

    ask_col, clear_col = st.columns([3, 1])
    with ask_col:
        ask_clicked = st.button("✨ Ask AI", type="primary", use_container_width=True)
    with clear_col:
        clear_clicked = st.button(
            "🗑️ Clear Chat",
            key="composer_clear_chat",
            use_container_width=True,
            disabled=len(st.session_state.messages) == 0,
        )

    if clear_clicked:
        clear_conversation()
        st.rerun()

    if ask_clicked:
        cleaned_question = question_text.strip()
        if not cleaned_question:
            st.warning("Please enter a question before clicking **Ask AI**.")
            return

        st.session_state.last_error = None
        with st.spinner(f"EduAssist AI is preparing your {selected_subject} answer..."):
            answer, error_message = ask_n8n_assistant(cleaned_question, selected_subject)

        if error_message:
            st.session_state.last_error = error_message
            st.error(error_message)
            return

        now_str = datetime.now().strftime("%I:%M %p").lstrip("0")
        st.session_state.messages.append(
            {
                "role": "user",
                "content": cleaned_question,
                "subject": selected_subject,
                "timestamp": now_str,
            }
        )
        st.session_state.messages.append(
            {
                "role": "assistant",
                "content": answer,
                "subject": selected_subject,
                "timestamp": now_str,
            }
        )
        st.session_state.pending_clear_input = True
        st.rerun()
    elif st.session_state.last_error:
        st.error(st.session_state.last_error)


# ---------------------------------------------------------------------------
# Entry Point
# ---------------------------------------------------------------------------

def main() -> None:
    """Configure page layout and run the EduAssist AI Streamlit application."""
    st.set_page_config(
        page_title=APP_TITLE,
        page_icon="🎓",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    init_session_state()
    apply_pending_widget_updates()
    inject_custom_css()
    render_sidebar()
    render_hero()

    if st.session_state.messages:
        render_conversation_history()
    else:
        render_welcome_cards()

    render_question_composer()


if __name__ == "__main__":
    main()
