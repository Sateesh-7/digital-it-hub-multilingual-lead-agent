# 🚀 Multilingual Lead-Generation AI Agent — Digital IT Hub

An AI-powered, multilingual conversational assistant built for **Digital IT Hub**. The application automatically communicates in **English** and **Telugu**, maintains conversation context, performs fast deterministic lead detail extraction (Name, Phone, Service), grounds queries against an authoritative Knowledge Base, and integrates voice controls via browser Web Speech APIs.

---

## 🌟 Key Features

* **⚡ Sub-Second Hybrid Architecture**: Deterministic Python lead extraction pipeline combined with Google Gemini 2.0/3.6 Flash for complex technical queries.
* **🌐 Automatic Multilingual Detection**: Seamless script detection and automatic switching between English and Telugu without requiring manual user selection.
* **📋 Deterministic Lead Generation**:
  * **Service Detection**: Web Development, Mobile App Development, SEO, Digital Marketing, AI Solutions.
  * **Indian Phone Extraction**: Normalizes numbers (+91, 91 prefix, spaces, hyphens) and validates 10-digit mobile numbers starting with 6, 7, 8, or 9.
  * **Name Extraction**: Supports explicit English and Telugu introduction patterns as well as combined `Name + Phone` inputs.
* **🔊 Voice Assistant (STT & TTS)**:
  * Microphone input with language selection (`English` / `Telugu`).
  * Text-to-Speech playback for assistant responses.
* **📚 Grounded Knowledge Base**: Local vectorless retrieval system over company facts (`knowledge_base/*.md`) preventing AI hallucinations.
* **🔄 Multi-User Conversation Lifecycle**: Automatic intent detection to start a fresh lead journey when a new user arrives after a lead is completed.

---

## 🛠️ Technology Stack

* **Language**: Python 3.10+
* **Frontend**: Streamlit
* **Primary LLM SDK**: Official Google GenAI SDK (`google-genai`)
* **Voice**: `streamlit-mic-recorder` & Web Speech API
* **Environment Management**: `python-dotenv`

---

## 🚀 Local Installation & Setup

### 1. Clone Repository & Navigate to Directory
```bash
cd Chatbot_Digital_IT_hub
```

### 2. Create and Activate Virtual Environment
```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS / Linux
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Environment Variables Configuration
Create a `.env` file in the root directory:
```env
GEMINI_API_KEY=your_google_gemini_api_key_here
```

### 5. Run Application Locally
```bash
streamlit run app.py
```

---

## ☁️ Streamlit Community Cloud Deployment

1. Push this repository to GitHub.
2. Go to [Streamlit Community Cloud](https://share.streamlit.io/) and create a **New App**.
3. Select your repository, set main file path to `app.py`.
4. Under **Advanced Settings ➔ Secrets**, add your API key:
```toml
GEMINI_API_KEY = "your_actual_google_gemini_api_key"
```
5. Click **Deploy!**

---

## 📁 Project Structure

```text
Chatbot_Digital_IT_hub/
├── app.py                   # Main Streamlit Application Entry Point
├── chatbot.py               # Gemini GenAI LLM Interface & Dual Secrets Loader
├── lead_manager.py          # Deterministic Lead Extraction Engine (Phone, Name, Service)
├── language_utils.py        # Automatic English/Telugu Language Script Detection
├── knowledge_base.py        # Knowledge Base Retriever
├── voice_utils.py           # Web Speech API & STT/TTS Utilities
├── knowledge_base/          # Verified Company Facts (Markdown)
│   ├── company_overview.md
│   ├── services_and_tech_stack.md
│   └── process_and_pricing.md
├── requirements.txt         # Project Dependencies
├── .env                     # Local Environment Variables (Git Ignored)
├── .gitignore               # Git Ignore Rules
└── README.md                # Project Documentation
```
