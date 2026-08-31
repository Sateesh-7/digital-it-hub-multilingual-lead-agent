"""
Lead Manager Module for Digital IT Hub AI Agent.
Handles fast, deterministic local phone extraction, service classification, name extraction,
and non-destructive lead state updating.
"""

import re
from typing import Dict, Any, Optional

VALID_SERVICES = [
    "Web Development",
    "Mobile App Development",
    "SEO",
    "Digital Marketing",
    "AI Solutions",
    "Other"
]

INVALID_NAME_WORDS = {
    "looking", "need", "want", "interested",
    "searching", "planning", "developing",
    "building", "website", "app", "seo",
    "marketing", "mobile", "digital",
    "ai", "solutions", "for", "a", "an",
    "the", "hello", "hi", "and", "my", "number", "is", "phone",
    "i", "im", "me", "myself", "this", "we", "us", "our", "am", "are",
    "it", "in", "at", "on", "to", "from", "of", "with", "by"
}




def extract_phone(text: str) -> Optional[str]:
    """
    Extracts and normalizes a 10-digit Indian mobile number starting with 6, 7, 8, or 9.
    Handles +91, 91 prefix, spaces, hyphens, and embedded numbers.
    """
    if not text:
        return None

    # Remove non-digit characters except leading plus
    cleaned = re.sub(r"[^\d+]", "", text)

    # Strip +91 country code
    if cleaned.startswith("+91"):
        cleaned = cleaned[3:]
    # Strip 91 prefix only when remaining number is 12 digits
    elif cleaned.startswith("91") and len(cleaned) == 12:
        cleaned = cleaned[2:]

    # Validate exact 10-digit Indian mobile number starting with 6, 7, 8, 9
    if re.fullmatch(r"[6-9]\d{9}", cleaned):
        return cleaned

    # Search for embedded numbers in original text
    matches = re.findall(r"(?:\+91[\s-]?)?([6-9]\d{9})", text)
    if matches:
        return matches[0]

    return None


def validate_phone(phone_candidate: str) -> Optional[str]:
    """Validates an Indian mobile number candidate."""
    return extract_phone(phone_candidate)


def detect_service(text: str) -> Optional[str]:
    """
    Detects requested service from message using deterministic keyword matching in English and Telugu.
    Returns exact service string or None.
    """
    if not text:
        return None

    text_lower = text.lower()

    services = {
        "Web Development": [
            "website", "web development", "web design", "web application", "web app",
            "business website", "ecommerce", "e-commerce", "landing page", "portfolio website",
            "web dev", "వెబ్సైట్", "వెబ్ సైట్", "వెబ్", "వెబ్‌సైట్"
        ],
        "Mobile App Development": [
            "mobile app", "android app", "ios app", "application development", "app development",
            "build an app", "android", "iphone app", "మొబైల్ యాప్", "యాప్", "ఆండ్రాయిడ్ యాప్", "ఆప్"
        ],
        "SEO": [
            "seo", "search engine optimization", "google ranking", "website ranking",
            "rank higher", "rank on google", "ఎస్ఈఓ"
        ],
        "Digital Marketing": [
            "digital marketing", "marketing", "social media marketing", "google ads",
            "facebook ads", "instagram marketing", "advertising", "promotion",
            "డిజిటల్ మార్కెటింగ్", "మార్కెటింగ్", "ప్రచారం"
        ],
        "AI Solutions": [
            "ai solution", "artificial intelligence", "chatbot", "machine learning",
            "generative ai", "automation", "ai automation", "custom gpt", "ai",
            "ఏఐ", "చాట్బాట్", "చాట్ బాట్", "కృత్రిమ మేధస్సు"
        ]
    }

    for service, keywords in services.items():
        for keyword in keywords:
            if keyword in text_lower:
                return service

    return None


def clean_name(name: Optional[str]) -> Optional[str]:
    """
    Cleans and validates a candidate name string.
    Removes digits, special symbols, normalizes whitespace, and truncates at invalid words/conjunctions.
    """
    if not name:
        return None

    name = name.strip()

    # Remove digits
    name = re.sub(r"\d+", "", name).strip()

    # Remove extra symbols
    name = re.sub(r"[^A-Za-z\u0C00-\u0C7F\s]", "", name).strip()

    # Normalize spaces
    name = " ".join(name.split())

    if not name:
        return None

    words = name.split()
    valid_words = []

    # Truncate at first invalid/stop word
    for word in words:
        if word.lower() in INVALID_NAME_WORDS:
            break
        valid_words.append(word)

    if not valid_words or len(valid_words) > 3:
        return None

    candidate_str = " ".join(valid_words)

    # Name should contain at least one letter
    if not any(char.isalpha() for char in candidate_str):
        return None

    return candidate_str.title()



def extract_name(text: str) -> Optional[str]:
    """
    Robust name extraction for:
    1. Explicit English introduction patterns
    2. Telugu explicit patterns
    3. NAME + PHONE NUMBER case (e.g., 'Sateesh 7490373290' or 'Ravi Kumar 9876543210')
    4. Standalone short name (1-3 words)
    """
    if not text:
        return None

    text = text.strip()

    # 1. Explicit English introduction patterns
    patterns = [
        r"my name is\s+([A-Za-z]+(?:\s+[A-Za-z]+){0,2})",
        r"my name's\s+([A-Za-z]+(?:\s+[A-Za-z]+){0,2})",
        r"i am\s+([A-Za-z]+(?:\s+[A-Za-z]+){0,2})",
        r"i'm\s+([A-Za-z]+(?:\s+[A-Za-z]+){0,2})",
        r"this is\s+([A-Za-z]+(?:\s+[A-Za-z]+){0,2})",
    ]

    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            name = clean_name(match.group(1))
            if name:
                return name

    # 2. Telugu explicit patterns
    telugu_patterns = [
        r"నా పేరు\s+([\u0C00-\u0C7F]+(?:\s+[\u0C00-\u0C7F]+){0,2})",
        r"నేను\s+([\u0C00-\u0C7F]+(?:\s+[\u0C00-\u0C7F]+){0,2})",
    ]

    for pattern in telugu_patterns:
        match = re.search(pattern, text)
        if match:
            name = clean_name(match.group(1))
            if name:
                return name

    # 3. NAME + PHONE NUMBER CASE (e.g. Sateesh 7490373290 or Ravi Kumar 9876543210)
    phone_pattern = r"(?:\+91[\s-]?)?[6-9]\d{9}"
    match = re.search(phone_pattern, text)

    if match:
        # Remove phone number from text
        remaining_text = text[:match.start()].strip()
        remaining_text = remaining_text.strip("-:, ")
        name = clean_name(remaining_text)
        if name:
            return name

    # 4. Standalone short name (Only allow 1-3 words)
    if re.fullmatch(r"[A-Za-z]+(?:\s+[A-Za-z]+){0,2}", text):
        name = clean_name(text)
        if name:
            return name

    return None


def process_message_fast(message: str, lead_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Fast local lead extraction function running strictly in Python.
    Extracts phone, name, and service deterministically BEFORE calling Gemini API.
    """
    updated = lead_data.copy()

    phone = extract_phone(message)
    name = extract_name(message)
    service = detect_service(message)

    if phone:
        updated["phone"] = phone

    if name and not updated.get("name"):
        updated["name"] = name

    if service and not updated.get("service_requested"):
        updated["service_requested"] = service

    return updated


def extract_lead_information(message: str, current_lead: Dict[str, Any]) -> Dict[str, Any]:
    """Alias for process_message_fast to maintain full backward compatibility."""
    return process_message_fast(message, current_lead)


def is_lead_complete(lead_data: Dict[str, Any]) -> bool:
    """Checks if all 3 required lead fields (name, phone, service_requested) are collected."""
    if not lead_data:
        return False

    name_ok = bool(lead_data.get("name") and str(lead_data["name"]).strip())
    phone_ok = bool(lead_data.get("phone") and extract_phone(str(lead_data["phone"])))
    service_ok = bool(lead_data.get("service_requested") and str(lead_data["service_requested"]).strip())

    return name_ok and phone_ok and service_ok
