"""
Streamlit Web Application for Digital IT Hub AI Agent.
Multilingual Department Lead Agent & Voice Assistant with automatic English/Telugu switching,
grounded Knowledge Base, Web Speech API voice controls, visual lead progress tracking,
and robust lead conversation lifecycle state management.
"""

import streamlit as st
import os
from pathlib import Path
from dotenv import load_dotenv
from typing import Tuple, Dict, Any, Optional

# Ensure environment is loaded from project root reliably
BASE_DIR = Path(__file__).resolve().parent
ENV_PATH = BASE_DIR / ".env"
load_dotenv(dotenv_path=ENV_PATH, override=True)

# Import custom modules
from language_utils import detect_language
from lead_manager import process_message_fast, is_lead_complete, extract_phone
from chatbot import get_ai_response, get_gemini_client, test_gemini_connection, get_next_question, needs_gemini
from voice_utils import render_tts_player, render_voice_input_button

# Page Configuration
st.set_page_config(
    page_title="Digital IT Hub - AI Multilingual Voice Agent",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom Styling for Department Chatbot & Voice Agent Aesthetics
st.markdown("""
<style>
    /* Container layout */
    .main .block-container {
        padding-top: 1.2rem;
        padding-bottom: 2rem;
        max-width: 1150px;
    }
    
    /* Branded Gradient Header */
    .header-card {
        background: linear-gradient(135deg, #0F172A 0%, #1E293B 50%, #0369A1 100%);
        border-radius: 16px;
        padding: 24px 28px;
        color: #F8FAFC;
        margin-bottom: 20px;
        box-shadow: 0 10px 25px -5px rgba(0, 0, 0, 0.3);
        border: 1px solid #334155;
    }
    .header-title {
        font-size: 1.75rem;
        font-weight: 800;
        margin: 0;
        display: flex;
        align-items: center;
        gap: 12px;
        color: #38BDF8;
        letter-spacing: -0.5px;
    }
    .header-subtitle {
        font-size: 0.95rem;
        color: #CBD5E1;
        margin-top: 6px;
        margin-bottom: 0;
    }

    /* Sidebar styling */
    .badge-collected {
        background-color: #DEF7EC;
        color: #03543F;
        font-weight: 700;
        font-size: 0.78rem;
        padding: 3px 8px;
        border-radius: 12px;
    }
    .badge-missing {
        background-color: #FDF6B2;
        color: #723B10;
        font-weight: 700;
        font-size: 0.78rem;
        padding: 3px 8px;
        border-radius: 12px;
    }
    .lang-pill {
        display: inline-block;
        background: #0284C7;
        color: white;
        padding: 3px 12px;
        border-radius: 14px;
        font-weight: 700;
        font-size: 0.85rem;
    }
</style>
""", unsafe_allow_html=True)


def init_session_state():
    """Initializes Streamlit session state variables ONCE."""
    if "messages" not in st.session_state:
        st.session_state.messages = [
            {
                "role": "assistant",
                "content": "Hello! 👋 I'm the Digital IT Hub AI Assistant. I can help you with Web Development, Mobile Apps, SEO, Digital Marketing, and AI Solutions. What are you looking for today?"
            }
        ]

    # Persistent lead dictionary initialization
    if "lead_data" not in st.session_state:
        st.session_state.lead_data = {
            "name": None,
            "phone": None,
            "service_requested": None
        }

    if "lead_completed" not in st.session_state:
        st.session_state.lead_completed = False

    if "conversation_id" not in st.session_state:
        st.session_state.conversation_id = 1

    if "current_language" not in st.session_state:
        st.session_state.current_language = "English"

    if "enable_tts" not in st.session_state:
        st.session_state.enable_tts = False

    # Voice input duplicate protection state
    if "last_voice_transcript" not in st.session_state:
        st.session_state.last_voice_transcript = ""

    if "voice_processing" not in st.session_state:
        st.session_state.voice_processing = False

    if "last_assistant_response" not in st.session_state:
        st.session_state.last_assistant_response = ""


def start_new_lead_conversation():
    """Resets the lead state for a new user/conversation journey."""
    st.session_state.lead_data = {
        "name": None,
        "phone": None,
        "service_requested": None
    }
    st.session_state.lead_completed = False
    st.session_state.conversation_id += 1
    st.session_state.messages = [
        {
            "role": "assistant",
            "content": "Hello! 👋 I'm the Digital IT Hub AI Assistant. I can help you with Web Development, Mobile Apps, SEO, Digital Marketing, and AI Solutions. What are you looking for today?"
        }
    ]
    st.session_state.last_voice_transcript = ""
    st.session_state.voice_processing = False
    print(f"[CONVERSATION LIFECYCLE] Started new lead conversation ID: {st.session_state.conversation_id}", flush=True)


def looks_like_new_lead(message: str) -> bool:
    """
    Detects if a user message represents the start of a NEW user lead journey
    after a previous lead has been completed.
    """
    if not message:
        return False

    text = message.lower().strip()

    new_conversation_patterns = [
        "hi", "hello", "hey", "i need", "i want", "i am looking for",
        "need a website", "need seo", "need an app", "website development",
        "digital marketing", "ai solution", "నాకు", "హలో", "హాయ్",
        "వెబ్సైట్ కావాలి", "సేవ కావాలి", "కావాలి"
    ]

    follow_up_patterns = [
        "what next", "what happens next", "how much", "price", "cost",
        "tell me more", "thank you", "thanks", "then what", "when will", "contact"
    ]

    # Follow-up questions from completed user should NOT reset conversation
    if any(pattern in text for pattern in follow_up_patterns):
        return False

    # Detect a clear new lead intent
    if any(pattern in text for pattern in new_conversation_patterns):
        return True

    return False


def calculate_lead_progress(lead_data: dict) -> tuple[int, int]:
    """Calculates lead collection count (0/3 to 3/3) and percentage."""
    count = 0
    if lead_data.get("service_requested"):
        count += 1
    if lead_data.get("name"):
        count += 1
    if lead_data.get("phone") and extract_phone(str(lead_data["phone"])):
        count += 1
    return count, int((count / 3.0) * 100)


def process_user_message(user_message: str):
    """
    Single central pipeline for BOTH typed and voice messages.
    Handles automatic new-lead conversation reset when a completed lead is followed by a new user intent.
    """
    if not user_message or not user_message.strip():
        return

    user_message = user_message.strip()

    # STEP 1: CHECK FOR NEW USER / NEW LEAD AFTER COMPLETION
    if st.session_state.lead_completed and looks_like_new_lead(user_message):
        print(f"[NEW USER DETECTED] Resetting completed lead (Conv #{st.session_state.conversation_id}) for new message: '{user_message}'", flush=True)
        start_new_lead_conversation()

    # STEP 2: Detect language from current message
    language = detect_language(user_message)
    st.session_state.current_language = language

    # STEP 3: Add user message to conversation history
    st.session_state.messages.append({
        "role": "user",
        "content": user_message
    })

    # STEP 4: Extract lead information for current conversation
    updated_lead = process_message_fast(
        user_message,
        st.session_state.lead_data
    )
    st.session_state.lead_data = updated_lead

    # Check if lead is complete
    if is_lead_complete(updated_lead):
        st.session_state.lead_completed = True

    missing = [k for k in ["service_requested", "name", "phone"] if not updated_lead.get(k)]

    print("=" * 50, flush=True)
    print("CONVERSATION ID:", st.session_state.conversation_id, flush=True)
    print("PROCESSING MESSAGE:", repr(user_message), flush=True)
    print("LANGUAGE:", language, flush=True)
    print("UPDATED LEAD:", updated_lead, flush=True)
    print("MISSING FIELDS:", missing, flush=True)
    print("LEAD COMPLETE:", st.session_state.lead_completed, flush=True)
    print("=" * 50, flush=True)

    # STEP 5: Generate response
    try:
        if missing:
            response = get_next_question(updated_lead, language)
        else:
            if needs_gemini(user_message, updated_lead):
                response = get_ai_response(
                    st.session_state.messages,
                    updated_lead,
                    language
                )
            else:
                response = get_next_question(updated_lead, language)
    except Exception as e:
        print(f"[DEBUG] Error generating response: {type(e).__name__}: {e}", flush=True)
        response = "Voice message received, but I couldn't generate a response. Please try again."

    # STEP 6: Save response to conversation history
    if response:
        st.session_state.messages.append({
            "role": "assistant",
            "content": response
        })
        st.session_state.last_assistant_response = response

    print("AI RESPONSE:", repr(response), flush=True)

    # STEP 7: Trigger rerun so UI re-renders with fresh message & lead data
    st.rerun()


def main():
    init_session_state()

    # Sidebar configuration
    with st.sidebar:
        st.markdown("### 🤖 Digital IT Hub")
        st.caption(f"AI Department Lead Agent • Conv #{st.session_state.conversation_id}")
        st.divider()

        # AI Configuration Status Section
        st.markdown("#### 🔑 AI Configuration")
        gemini_client, status_code, status_msg = get_gemini_client()

        if status_code == "CONNECTED":
            st.success(f"{status_msg}", icon="✅")
        elif status_code == "KEY_LOADED":
            st.warning("🟡 API Key Loaded", icon="🔑")
        elif status_code == "API_ERROR":
            st.error("🔴 Gemini API Error", icon="❌")
        else: # KEY_MISSING
            st.error("🔴 Gemini API Key Missing", icon="🔴")
            st.info("💡 **How to activate:**\nCreate a `.env` file in project root with:\n`GEMINI_API_KEY=your_actual_key`")

        st.divider()

        # Voice Controls
        st.markdown("#### 🔊 Voice Controls")
        st.session_state.enable_tts = st.toggle("Enable Voice Response Playback", value=st.session_state.enable_tts)

        st.divider()

        # Live Lead Information Metrics
        st.markdown("#### 📋 Lead Progress Metrics")
        lead = st.session_state.lead_data
        collected_count, progress_pct = calculate_lead_progress(lead)

        st.progress(progress_pct / 100.0, text=f"Progress: {collected_count}/3 Collected ({progress_pct}%)")

        # Name metric
        name_val = lead.get("name")
        if name_val:
            st.markdown(f"**👤 Name:** {name_val} &nbsp; <span class='badge-collected'>✓ Collected</span>", unsafe_allow_html=True)
        else:
            st.markdown(f"**👤 Name:** *Not collected* &nbsp; <span class='badge-missing'>Missing</span>", unsafe_allow_html=True)

        # Phone metric
        phone_val = lead.get("phone")
        if phone_val:
            st.markdown(f"**📞 Phone:** {phone_val} &nbsp; <span class='badge-collected'>✓ Collected</span>", unsafe_allow_html=True)
        else:
            st.markdown(f"**📞 Phone:** *Not collected* &nbsp; <span class='badge-missing'>Missing</span>", unsafe_allow_html=True)

        # Service metric
        service_val = lead.get("service_requested")
        if service_val:
            st.markdown(f"**💼 Service:** {service_val} &nbsp; <span class='badge-collected'>✓ Collected</span>", unsafe_allow_html=True)
        else:
            st.markdown(f"**💼 Service:** *Not identified* &nbsp; <span class='badge-missing'>Missing</span>", unsafe_allow_html=True)

        # Detected Language
        st.markdown(f"<p style='margin-top:14px;'><strong>🌐 Active Script:</strong> <span class='lang-pill'>{st.session_state.current_language}</span></p>", unsafe_allow_html=True)

        st.divider()

        # Completion Status
        lead_complete = is_lead_complete(lead)
        if lead_complete:
            st.success("🎉 Lead Successfully Collected!")
            with st.expander("Structured Lead JSON Summary", expanded=True):
                st.json(lead)

        # New Conversation & Reset Buttons
        col_btn1, col_btn2 = st.columns(2)
        with col_btn1:
            if st.button("➕ New Conv", use_container_width=True, type="primary"):
                start_new_lead_conversation()
                st.rerun()
        with col_btn2:
            if st.button("🔄 Reset", use_container_width=True, type="secondary"):
                start_new_lead_conversation()
                st.rerun()

    # Main Chat Interface Header
    st.markdown("""
    <div class="header-card">
        <div class="header-title">
            🚀 Digital IT Hub — AI Department Lead Agent
        </div>
        <p class="header-subtitle">
            Multilingual Voice & Text AI Assistant • Knowledge Base Grounded • Automatic English & Telugu Detection
        </p>
    </div>
    """, unsafe_allow_html=True)

    # Render Browser Speech-to-Text Microphone Component
    transcript = render_voice_input_button()

    # Process voice input with duplicate protection
    if transcript:
        transcript_clean = transcript.strip()
        if (
            transcript_clean
            and transcript_clean != st.session_state.last_voice_transcript
            and not st.session_state.voice_processing
        ):
            st.session_state.voice_processing = True
            st.session_state.last_voice_transcript = transcript_clean
            
            print(f"[VOICE INPUT PIPELINE] Received transcript: '{transcript_clean}'", flush=True)
            process_user_message(transcript_clean)
            st.session_state.voice_processing = False

    # Service Quick Action Suggestion Buttons
    st.caption("⚡ Quick Actions / Common Services:")
    col1, col2, col3, col4, col5 = st.columns(5)
    selected_quick_action = None
    if col1.button("🌐 Web Dev", use_container_width=True):
        selected_quick_action = "I need Web Development for my business."
    if col2.button("📱 Mobile App", use_container_width=True):
        selected_quick_action = "I need Mobile App Development."
    if col3.button("📈 SEO Rank", use_container_width=True):
        selected_quick_action = "I want to improve my website SEO ranking."
    if col4.button("🎯 Marketing", use_container_width=True):
        selected_quick_action = "I need Digital Marketing & Lead Generation."
    if col5.button("🤖 AI Solutions", use_container_width=True):
        selected_quick_action = "I want to build an AI chatbot solution."

    if selected_quick_action:
        process_user_message(selected_quick_action)

    # Lead Completion Banner on top if complete
    if lead_complete:
        st.success("🎉 **Lead Information Collected Successfully!** All required fields (Name, Phone, Service) have been verified.")

    # Render Chat History
    for idx, message in enumerate(st.session_state.messages):
        avatar = "🤖" if message["role"] == "assistant" else "👤"
        with st.chat_message(message["role"], avatar=avatar):
            st.markdown(message["content"])

            # TTS Playback button for assistant messages if enabled
            if message["role"] == "assistant" and st.session_state.enable_tts:
                render_tts_player(message["content"], st.session_state.current_language, auto_play=(idx == len(st.session_state.messages)-1))

    # User Typed Input Field
    user_input = st.chat_input("Type or speak your message in English or Telugu (e.g. 'I need a website' or 'నాకు ఒక వెబ్సైట్ కావాలి')...")
    if user_input:
        process_user_message(user_input)


if __name__ == "__main__":
    main()
