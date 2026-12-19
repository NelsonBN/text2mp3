"""Tiny deterministic pt-vs-en detector based on stop words (no dependencies)."""
import re

PT = {"de", "que", "e", "o", "a", "os", "as", "do", "da", "dos", "das", "em", "um", "uma",
      "para", "com", "não", "por", "se", "na", "no", "são", "como", "mais", "mas", "foi",
      "ao", "ele", "ela", "também", "isso", "pelo", "pela", "ser", "está", "tem"}
EN = {"the", "of", "and", "to", "in", "is", "that", "it", "for", "as", "with", "was", "on",
      "are", "this", "be", "by", "at", "or", "from", "an", "not", "have", "has", "you",
      "your", "which", "but", "can", "will"}


def detect(text: str, default: str = "pt-PT") -> str:
    """Return "en" or "pt-PT" (pt variants cannot be told apart reliably)."""
    words = re.findall(r"[^\W\d_]+", text.lower())
    pt = sum(1 for w in words if w in PT)
    en = sum(1 for w in words if w in EN)
    if pt == en:
        return default
    return "en" if en > pt else "pt-PT"
