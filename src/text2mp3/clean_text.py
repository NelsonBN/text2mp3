"""Plain-text cleaning and the normalisation shared with the Markdown path."""
import re
import unicodedata

from .i18n import ABBREVIATIONS, family, phrase

KNOWN_EXTENSIONS = (
    "md|py|js|ts|tsx|jsx|json|yml|yaml|toml|ini|cfg|txt|csv|html|css|sh|ps1|env|"
    "sql|xml|java|cs|go|rs|rb|php|c|h|cpp|log|lock|mp3|wav|pdf|png|jpg|jpeg|svg|zip"
)

URL_RE = re.compile(r"(?:https?://|ftp://|www\.)[^\s<>()\[\]\"']+", re.IGNORECASE)
EMAIL_RE = re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b")
VERSION_RE = re.compile(r"(?<![\w.])([vV]?)(\d{1,3}(?:\.\d{1,3})+)(?![\w]|\.\d)")
PATH_RE = re.compile(r"(?<![\w/\\])[~\w.\-]*(?:[/\\][\w.\-]+)+[/\\]?")
FILE_EXT_RE = re.compile(rf"(?<![\w])([\w\-]*)\.({KNOWN_EXTENSIONS})(?![\w])", re.IGNORECASE)
EMOJI_RE = re.compile(
    "[\U0001F000-\U0001FAFF☀-➿⬀-⯿️‍⃣←-⇿⌀-⏿]"
)
CONTROL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f​﻿]")


def _symbols(lang: str) -> dict[str, str]:
    to, done = phrase(lang, "to"), phrase(lang, "done")
    return {
        "->": to, "=>": to, "→": to, "⇒": to, "➜": to, "➡": to,
        "✓": done, "✔": done, "✅": done,
        "—": ", ", "–": ", ", "…": "...",
    }


def _speak_path(match: re.Match, lang: str) -> str:
    raw = match.group(0)
    separators = len(re.findall(r"[/\\]", raw))
    last = re.split(r"[/\\]", raw.rstrip("/\\"))[-1]
    has_ext = bool(re.search(rf"\.({KNOWN_EXTENSIONS})$", last, re.IGNORECASE))
    anchored = raw[0] in "/\\~." or re.match(r"^[A-Za-z]:", raw)
    # "and/or", "TCP/IP" stay untouched: a path needs an anchor, 2+ separators or a file extension
    if not (anchored or separators >= 2 or has_ext):
        return raw
    return " ".join(part for part in re.split(r"[/\\]", raw) if part)


def normalize_paths(text: str, lang: str) -> str:
    text = PATH_RE.sub(lambda m: _speak_path(m, lang), text)
    dot = phrase(lang, "dot")
    return FILE_EXT_RE.sub(lambda m: f"{m.group(1)} {dot} {m.group(2)}".strip(), text)


def _speak_version(match: re.Match, lang: str) -> str:
    prefix, number = match.group(1), match.group(2)
    parts = number.split(".")
    if not prefix and len(parts) < 3:
        return match.group(0)  # plain decimals such as 3.14 are left to espeak-ng
    dot = phrase(lang, "dot")
    spoken = f" {dot} ".join(parts)
    return f"{phrase(lang, 'version')} {spoken}" if prefix else spoken


def normalize_text(text: str, lang: str, pronunciations: dict | None = None) -> str:
    """Make a cleaned text fragment easier for the TTS engine to read."""
    text = unicodedata.normalize("NFC", text)
    text = CONTROL_RE.sub("", text)
    text = URL_RE.sub(phrase(lang, "link"), text)
    text = EMAIL_RE.sub(lambda m: m.group(0).replace("@", " at ").replace(".", f" {phrase(lang, 'dot')} "), text)
    text = VERSION_RE.sub(lambda m: _speak_version(m, lang), text)
    text = normalize_paths(text, lang)
    for abbr, spoken in ABBREVIATIONS[family(lang)].items():
        text = re.sub(rf"(?<![\w.]){re.escape(abbr)}(?=\s|$)", spoken, text, flags=re.IGNORECASE)
    for symbol, spoken in _symbols(lang).items():
        text = text.replace(symbol, f" {spoken} " if spoken.isalpha() else spoken)
    text = EMOJI_RE.sub(" ", text)
    text = re.sub(r"(?<=\w)_(?=\w)", " ", text)
    text = re.sub(r"[`*~|]", " ", text)
    for word, spoken in (pronunciations or {}).items():
        text = re.sub(rf"(?<!\w){re.escape(word)}(?!\w)", spoken, text)
    text = re.sub(r"\s+([,.;:!?])", r"\1", text)
    return re.sub(r"\s+", " ", text).strip()


def clean_plain(text: str) -> list[str]:
    """Plain text: paragraphs are separated by blank lines, hard-wrapped lines are joined."""
    text = unicodedata.normalize("NFC", text.replace("\r\n", "\n").replace("\r", "\n"))
    paragraphs = re.split(r"\n\s*\n", text)
    return [re.sub(r"\s+", " ", p).strip() for p in paragraphs if p.strip()]
