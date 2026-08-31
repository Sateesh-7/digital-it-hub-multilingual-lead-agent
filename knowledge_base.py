"""
Knowledge Base Module for Digital IT Hub AI Agent.
Loads local markdown files from knowledge_base/ directory, parses source metadata,
and retrieves grounded facts for LLM context injection.
"""

import os
import glob
from typing import Dict, List

KNOWLEDGE_DIR = os.path.join(os.path.dirname(__file__), "knowledge_base")

def load_all_knowledge() -> Dict[str, str]:
    """
    Loads all markdown files from the knowledge_base/ directory.
    Returns:
        Dict mapping filename to file contents.
    """
    knowledge_docs = {}
    if not os.path.exists(KNOWLEDGE_DIR):
        return knowledge_docs

    md_files = glob.glob(os.path.join(KNOWLEDGE_DIR, "*.md"))
    for file_path in md_files:
        filename = os.path.basename(file_path)
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                knowledge_docs[filename] = f.read()
        except Exception as e:
            pass

    return knowledge_docs


def get_knowledge_context(query: str = "") -> str:
    """
    Retrieves knowledge context relevant to query, or aggregates all verified facts.
    Includes source_url citations.
    """
    docs = load_all_knowledge()
    if not docs:
        return "Digital IT Hub provides Web Development, Mobile App Development, SEO, Digital Marketing, and AI Solutions."

    combined_context = []
    query_terms = [t.lower() for t in query.split()] if query else []

    for filename, content in docs.items():
        # Simple keyword relevance matching or full load
        if not query or any(term in content.lower() for term in query_terms):
            combined_context.append(f"--- Document: {filename} ---\n{content}\n")

    if not combined_context:
        # Fallback to all docs
        combined_context = [f"--- Document: {filename} ---\n{content}\n" for filename, content in docs.items()]

    return "\n".join(combined_context)
