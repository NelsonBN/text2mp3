"""Blocks -> synthesis chunks with pause lengths."""
import re
from dataclasses import dataclass

from .clean_md import Block
from .config import Config

MAX_CHARS = 400
LIST_PAUSE = 0.35
RULE_PAUSE = 1.0


@dataclass
class Chunk:
    text: str
    before: float = 0.0  # minimum silence before this chunk
    after: float = 0.0  # minimum silence after this chunk (gap = max(prev.after, next.before))


def split_text(text: str, max_chars: int = MAX_CHARS) -> list[str]:
    """Split at sentence boundaries into pieces of at most `max_chars` (never mid-word)."""
    if len(text) <= max_chars:
        return [text]
    pieces: list[str] = []
    current = ""
    for sentence in re.split(r"(?<=[.!?…])\s+", text):
        for part in _shrink(sentence, max_chars):
            if current and len(current) + 1 + len(part) > max_chars:
                pieces.append(current)
                current = part
            else:
                current = f"{current} {part}".strip()
    if current:
        pieces.append(current)
    return pieces


def _shrink(sentence: str, max_chars: int) -> list[str]:
    """Break an over-long sentence at clause punctuation, then at spaces."""
    if len(sentence) <= max_chars:
        return [sentence]
    parts: list[str] = []
    current = ""
    for word in re.split(r"(?<=[,;:])\s+|\s+", sentence):
        if current and len(current) + 1 + len(word) > max_chars:
            parts.append(current)
            current = word
        else:
            current = f"{current} {word}".strip()
    if current:
        parts.append(current)
    return parts


def make_chunks(blocks: list[Block], cfg: Config) -> list[Chunk]:
    heading = cfg.silence_heading
    chunks: list[Chunk] = []
    for block in blocks:
        if block.kind == "rule":
            chunks.append(Chunk("", before=RULE_PAUSE))
            continue
        if block.kind == "h1":
            before, after = heading * 1.25, heading * 0.9
        elif block.kind == "heading":
            before, after = heading, heading * 0.75
        elif block.kind in ("list_item", "table_row"):
            before, after = 0.0, min(LIST_PAUSE, cfg.silence_paragraph)
        else:  # para, marker
            before, after = 0.0, cfg.silence_paragraph
        pieces = split_text(block.text)
        for n, piece in enumerate(pieces):
            last = n == len(pieces) - 1
            chunks.append(Chunk(piece, before if n == 0 else 0.0,
                                after if last else cfg.silence_sentence))
    return chunks
