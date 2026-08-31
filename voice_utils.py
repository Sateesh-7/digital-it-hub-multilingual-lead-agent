"""
Voice Utilities Module for Digital IT Hub AI Agent.
Provides browser-based Speech-to-Text (STT) via streamlit-mic-recorder
and Text-to-Speech (TTS) audio playback controls via Web Speech API.
"""

import streamlit as st
import streamlit.components.v1 as components
from typing import Optional
from streamlit_mic_recorder import speech_to_text


def render_tts_player(text: str, language: str = "English", auto_play: bool = False):
    """
    Renders a browser-based Text-to-Speech (TTS) audio playback player using Web Speech API.
    
    Args:
        text (str): Text message to be spoken.
        language (str): "Telugu" or "English"
        auto_play (bool): Whether to auto-play upon render
    """
    if not text:
        return

    # Escape quotes and newlines for JS string literal
    safe_text = text.replace('\\', '\\\\').replace("'", "\\'").replace('"', '\\"').replace('\n', ' ')
    lang_code = "te-IN" if language in ["Telugu", "te"] else "en-US"

    tts_html = f"""
    <div style="font-family: sans-serif; display: flex; align-items: center; gap: 8px; margin-top: 6px;">
        <button id="speakBtn" onclick="speakText()" style="
            background: linear-gradient(135deg, #0EA5E9 0%, #0284C7 100%);
            color: white;
            border: none;
            padding: 6px 14px;
            border-radius: 20px;
            cursor: pointer;
            font-size: 0.82rem;
            font-weight: 600;
            display: inline-flex;
            align-items: center;
            gap: 6px;
            box-shadow: 0 2px 5px rgba(0,0,0,0.15);
            transition: all 0.2s ease;
        ">
            🔊 Listen ({language})
        </button>
        <span id="speechStatus" style="font-size: 0.75rem; color: #64748B;"></span>
    </div>

    <script>
        function speakText() {{
            if (!('speechSynthesis' in window)) {{
                document.getElementById('speechStatus').innerText = "TTS not supported in this browser.";
                return;
            }}

            window.speechSynthesis.cancel(); // Stop any current speech

            const utterance = new SpeechSynthesisUtterance("{safe_text}");
            utterance.lang = "{lang_code}";
            utterance.rate = 0.95;

            utterance.onstart = function() {{
                document.getElementById('speechStatus').innerText = "Speaking...";
                document.getElementById('speakBtn').style.opacity = "0.7";
            }};

            utterance.onend = function() {{
                document.getElementById('speechStatus').innerText = "";
                document.getElementById('speakBtn').style.opacity = "1.0";
            }};

            utterance.onerror = function() {{
                document.getElementById('speechStatus').innerText = "Error playing audio.";
                document.getElementById('speakBtn').style.opacity = "1.0";
            }};

            window.speechSynthesis.speak(utterance);
        }}

        {"speakText();" if auto_play else ""}
    </script>
    """
    components.html(tts_html, height=45)


def render_voice_input_button() -> Optional[str]:
    """
    Renders Speech-to-Text (STT) microphone component.
    Captures spoken audio in English or Telugu and returns the recognized text string to Python.
    """
    st.markdown("#### 🎙️ Voice Input Agent")
    
    col_mic, col_lang = st.columns([3, 2])
    with col_lang:
        speech_lang = st.selectbox(
            "Microphone Language",
            options=["en", "te"],
            format_func=lambda x: "English (US)" if x == "en" else "Telugu (తెలుగు)",
            key="mic_lang_select"
        )
    
    with col_mic:
        text = speech_to_text(
            language=speech_lang,
            start_prompt="🎙️ Click to Speak (English / Telugu)",
            stop_prompt="⏹️ Listening... Click to Finish",
            just_once=True,
            use_container_width=True,
            key='stt_mic_recorder'
        )
        
    if text and text.strip():
        print(f"[DEBUG] Voice Transcript Recognized: '{text.strip()}'", flush=True)
        return text.strip()
        
    return None
