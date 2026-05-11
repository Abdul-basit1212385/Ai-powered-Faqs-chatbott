import re
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS


def preprocess_text(text: str) -> str:
    """Normalize text for FAQ similarity matching."""
    if not text:
        return ""

    lowered = text.lower().strip()
    cleaned = re.sub(r"[^a-z0-9\s]", " ", lowered)
    tokens = [token for token in cleaned.split() if token not in ENGLISH_STOP_WORDS]
    return " ".join(tokens)
