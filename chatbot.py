"""
Chatbot Engine Module for Digital IT Hub AI Agent.
Hybrid architecture: Fast Python local processing for lead collection,
and lightweight Gemini API calls for complex grounded queries.
Supports both local .env loading and Streamlit Community Cloud st.secrets.
"""

import os
import sys
import json
import re
import traceback
from pathlib import Path
from typing import List, Dict, Any, Tuple, Optional
import streamlit as st
from dotenv import load_dotenv

from google import genai
from google.genai import types
import google.genai

# Import knowledge base retriever and lead extractions
from knowledge_base import get_knowledge_context
from lead_manager import extract_phone, extract_name, detect_service

# Resolve base directory and .env path accurately
BASE_DIR = Path(__file__).resolve().parent
ENV_PATH = BASE_DIR / ".env"

# Target fast Gemini model
MODEL_NAME = "gemini-3.6-flash"
FALLBACK_MODELS = ["gemini-3.5-flash", "gemini-flash-latest"]

CONCISE_SYSTEM_PROMPT = """You are the Digital IT Hub AI Assistant.
Answer professionally, accurately, and briefly.

LANGUAGE RULES:
- If the user writes in Telugu, respond in Telugu (proper Telugu script).
- If the user writes in English, respond in English.
- If the user switches languages, immediately match the user's latest language.

GROUNDING:
- Use ONLY the provided Digital IT Hub knowledge context below to answer company questions. Do not invent company details.
- Keep responses under 120 words unless a detailed technical explanation is requested.

CURRENT LEAD STATUS:
- Name: {name}
- Phone: {phone}
- Service: {service}

RELEVANT DIGITAL IT HUB KNOWLEDGE:
{knowledge_context}
"""


def get_api_key() -> Optional[str]:
    """
    Dual API Key loader supporting:
    1. Local .env file (GEMINI_API_KEY)
    2. Streamlit Community Cloud st.secrets (st.secrets["GEMINI_API_KEY"])
    """
    # 1. Local .env
    load_dotenv(dotenv_path=ENV_PATH, override=True)
    key = os.getenv("GEMINI_API_KEY", "").strip()
    if key and key != "your_gemini_api_key_here":
        return key

    # 2. Streamlit Cloud Secrets
    try:
        if hasattr(st, "secrets") and st.secrets:
            if "GEMINI_API_KEY" in st.secrets:
                sec_key = str(st.secrets["GEMINI_API_KEY"]).strip()
                if sec_key and sec_key != "your_gemini_api_key_here":
                    return sec_key
            if "gemini" in st.secrets and "api_key" in st.secrets["gemini"]:
                sec_key = str(st.secrets["gemini"]["api_key"]).strip()
                if sec_key and sec_key != "your_gemini_api_key_here":
                    return sec_key
    except Exception as e:
        print(f"[DEBUG] Exception reading st.secrets: {e}", flush=True)

    return None


@st.cache_resource
def get_gemini_client() -> Tuple[Optional[genai.Client], str, str]:
    """Cached initialization of the official Google GenAI client."""
    api_key = get_api_key()

    if not api_key:
        return (None, "KEY_MISSING", "🔴 Gemini API Key Missing")

    try:
        client = genai.Client(api_key=api_key)
        return (client, "CONNECTED", "🟢 Gemini AI Connected")
    except Exception as e:
        print(f"[DEBUG] GenAI client initialization error: {e}", flush=True)
        return (None, "API_ERROR", "🔴 Gemini API Error")


def test_gemini_connection() -> Tuple[bool, Optional[str]]:
    """Lightweight connection test for sidebar indicator."""
    client, status_code, status_msg = get_gemini_client()
    if not client:
        return False, status_msg
    return True, None


def needs_gemini(message: str, lead_data: Dict[str, Any]) -> bool:
    """
    Determines whether a message requires a Gemini API call.
    Simple greetings, lead field inputs (phone, name, service keyword) return False.
    Complex questions about services, pricing, process, or details return True.
    """
    if not message:
        return False

    msg_clean = message.lower().strip()

    # If message is an explicit phone number, name, or simple service keyword, skip Gemini
    if extract_phone(message):
        return False

    if extract_name(message):
        return False

    if detect_service(message) and len(msg_clean.split()) <= 4:
        return False

    # Simple greetings do NOT use Gemini
    greetings = ["hi", "hello", "hey", "హాయ్", "హలో", "namaste", "నమస్తే", "good morning", "good evening"]
    if msg_clean in greetings:
        return False

    # Complex indicators that warrant a Gemini API call
    complex_indicators = [
        "how", "what", "why", "explain", "tell me about",
        "pricing", "cost", "features", "process", "portfolio", "services",
        "details", "quote", "tech stack", "technologies", "address", "location",
        "contact", "team", "experience", "guarantee", "time", "duration"
    ]

    return any(word in msg_clean for word in complex_indicators)


def get_next_question(lead_data: Dict[str, Any], language: str) -> str:
    """
    Generates fast Python template responses during lead collection phase (< 0.05s response time).
    No Gemini API call required.
    """
    service_val = lead_data.get("service_requested")
    name_val = lead_data.get("name")
    phone_val = lead_data.get("phone")

    is_telugu = (language in ["Telugu", "te"])

    if is_telugu:
        if not service_val:
            return "తప్పకుండా! మీకు ఏ సేవ కావాలో చెప్పండి. ఉదాహరణకు Web Development, Mobile Apps, SEO, Digital Marketing లేదా AI Solutions."
        if not name_val:
            return "ధన్యవాదాలు! మీ పేరు చెప్పగలరా?"
        if not phone_val:
            return "ధన్యవాదాలు! మిమ్మల్ని సంప్రదించడానికి మీ 10 అంకెల మొబైల్ నంబర్ ఇవ్వగలరా?"
        return f"ధన్యవాదాలు {name_val}! మీ వివరాలు విజయవంతంగా నమోదు అయ్యాయి. మా డిజిటల్ IT హబ్ బృందం మిమ్మల్ని త్వరలో సంప్రదిస్తుంది."
    else:
        if not service_val:
            return "Sure! Which service are you interested in? Web Development, Mobile App Development, SEO, Digital Marketing, or AI Solutions?"
        if not name_val:
            return "Great! May I know your name?"
        if not phone_val:
            return f"Thanks{(' ' + name_val) if name_val else ''}! Please share your 10-digit phone number so our team can contact you."
        return f"Thank you {name_val if name_val else ''}! Your lead details have been successfully collected. Our team will reach out to you shortly."


def get_ai_response(
    messages: List[Dict[str, str]],
    lead_data: Dict[str, Any],
    language: str
) -> str:
    """
    Calls Gemini API with lightweight retrieval (top 3 chunks), last 6 messages,
    and fast token output limits.
    """
    client, status_code, status_msg = get_gemini_client()

    latest_user_message = messages[-1]["content"] if messages else ""

    # 1. Retrieve top 3 relevant knowledge base chunks locally
    knowledge_context = get_knowledge_context(latest_user_message)

    # 2. Build concise prompt
    name_val = lead_data.get("name") or "Not provided"
    phone_val = lead_data.get("phone") or "Not provided"
    service_val = lead_data.get("service_requested") or "Not provided"

    system_prompt = CONCISE_SYSTEM_PROMPT.format(
        name=name_val,
        phone=phone_val,
        service=service_val,
        knowledge_context=knowledge_context
    )

    if not client:
        return get_next_question(lead_data, language)

    # 3. Limit conversation history to last 6 messages
    recent_history = messages[-6:]
    full_prompt = f"{system_prompt}\n\nRECENT CONVERSATION HISTORY:\n"
    for msg in recent_history:
        role_label = "Assistant" if msg["role"] == "assistant" else "User"
        full_prompt += f"{role_label}: {msg['content']}\n"
    full_prompt += "\nAssistant:"

    # 4. Generate response with fast token limits
    for model_candidate in [MODEL_NAME] + FALLBACK_MODELS:
        try:
            print(f"[DEBUG] Calling Gemini API with model '{model_candidate}'...", flush=True)
            response = client.models.generate_content(
                model=model_candidate,
                contents=full_prompt,
                config=types.GenerateContentConfig(
                    temperature=0.4,
                    max_output_tokens=250
                )
            )
            if response and response.text and response.text.strip():
                reply = response.text.strip()
                print(f"[DEBUG] Gemini API SUCCESS ({len(reply)} chars).", flush=True)
                return reply
        except Exception as e:
            print(f"[DEBUG] Gemini model '{model_candidate}' call failed: {e}", flush=True)
            continue

    return get_next_question(lead_data, language)
