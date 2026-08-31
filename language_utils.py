"""
Language Utility Module for Digital IT Hub AI Agent.
Provides automatic language detection for English and Telugu (including Telugu script).
"""

def detect_language(text: str) -> str:
    """
    Detects the primary language of the given input text.
    
    Rules:
    - Counts characters within the Telugu Unicode block range (\u0C00 - \u0C7F).
    - If any Telugu Unicode characters are found, returns "Telugu".
    - Otherwise, returns "English".
    
    Args:
        text (str): The user's input message text.
        
    Returns:
        str: "Telugu" or "English"
    """
    if not text or not isinstance(text, str):
        return "English"

    # Count characters in Telugu Unicode range (\u0C00 - \u0C7F)
    telugu_chars = sum(
        1 for char in text
        if '\u0C00' <= char <= '\u0C7F'
    )

    if telugu_chars > 0:
        return "Telugu"

    return "English"
