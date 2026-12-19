"""Markdown -> speech-oriented blocks, using the markdown-it token stream."""
import re
import unicodedata
from dataclasses import dataclass, field

from markdown_it import MarkdownIt
from mdit_py_plugins.footnote import footnote_plugin
from mdit_py_plugins.front_matter import front_matter_plugin

from .clean_text import normalize_paths, normalize_text
from .i18n import phrase

MAX_TABLE_ROWS = 30
FRONT_MATTER_RE = re.compile(r"\A﻿?---[ \t]*\n(.*?)\n(?:---|\.\.\.)[ \t]*(?:\n|\Z)", re.DOTALL)
HTML_DROP_RE = re.compile(r"<!--.*?-->|<(script|style)\b.*?</\1\s*>", re.DOTALL | re.IGNORECASE)
HTML_TAG_RE = re.compile(r"<[^>]+>")
TASK_RE = re.compile(r"^\[[ xX]\]\s+")

# kinds: h1, heading, para, list_item, table_row, marker, rule


@dataclass
class Block:
    kind: str
    text: str = ""


@dataclass
class Document:
    blocks: list[Block] = field(default_factory=list)
    title: str = ""


def read_front_matter(source: str) -> dict[str, str]:
    """Flat `key: value` pairs from a leading YAML block (enough for title/lang)."""
    match = FRONT_MATTER_RE.match(source)
    meta: dict[str, str] = {}
    if match:
        for line in match.group(1).splitlines():
            key, sep, value = line.partition(":")
            if sep and key.strip() and not key.startswith((" ", "\t", "#")):
                meta[key.strip().lower()] = value.strip().strip("'\"")
    return meta


def _parser() -> MarkdownIt:
    md = MarkdownIt("commonmark", {"html": True}).enable(["table", "strikethrough"])
    return md.use(front_matter_plugin).use(footnote_plugin)


def _speak_code(code: str, lang: str) -> str:
    code = code.strip()
    if len(code) > 40:
        return phrase(lang, "code")
    code = normalize_paths(code, lang)
    code = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", code)
    return re.sub(r"[^\w\s]|_", " ", code)


def _strip_html(html: str) -> str:
    return HTML_TAG_RE.sub(" ", HTML_DROP_RE.sub(" ", html))


def _inline(token, lang: str) -> str:
    out: list[str] = []
    link_depth = 0
    for child in token.children or []:
        kind = child.type
        if kind in ("text", "text_special"):
            out.append(child.content)
        elif kind == "code_inline":
            out.append(_speak_code(child.content, lang))
        elif kind in ("softbreak", "hardbreak"):
            out.append(" ")
        elif kind == "link_open":
            link_depth += 1
        elif kind == "link_close":
            link_depth -= 1
        elif kind == "image":
            if child.content and not link_depth:  # images inside links are badges
                out.append(phrase(lang, "image", alt=child.content))
        elif kind == "html_inline":
            out.append(" ")
        # emphasis/strong/strikethrough markers and footnote refs are simply dropped
    return "".join(out)


def parse(source: str, lang: str, code_block_mode: str = "marker", table_mode: str = "rows",
          pronunciations: dict | None = None) -> Document:
    tokens = _parser().parse(unicodedata.normalize("NFC", source.replace("\r\n", "\n")))
    doc = Document()
    meta = read_front_matter(source)
    lists: list[dict] = []
    pending_prefix = ""
    in_item = False
    i = 0

    def add(kind: str, text: str) -> None:
        text = normalize_text(text, lang, pronunciations)
        if text or kind == "rule":
            doc.blocks.append(Block(kind, text))

    while i < len(tokens):
        tok = tokens[i]
        t = tok.type
        if t == "footnote_block_open":
            while tokens[i].type != "footnote_block_close":
                i += 1
        elif t == "heading_open":
            text = normalize_text(_inline(tokens[i + 1], lang), lang, pronunciations)
            if text:
                level = int(tok.tag[1])
                if level == 1 and not doc.title:
                    doc.title = text
                doc.blocks.append(Block("h1" if level == 1 else "heading",
                                        text if text[-1] in ".!?:;…" else text + "."))
            i += 2
        elif t in ("bullet_list_open", "ordered_list_open"):
            start = int(tok.attrGet("start") or 1) if t == "ordered_list_open" else 0
            lists.append({"ordered": t == "ordered_list_open", "n": start})
        elif t in ("bullet_list_close", "ordered_list_close"):
            lists.pop()
        elif t == "list_item_open":
            in_item = True
            info = lists[-1]
            pending_prefix = f"{info['n']}: " if info["ordered"] else ""
            info["n"] += 1
        elif t == "list_item_close":
            in_item = False
            pending_prefix = ""
        elif t == "paragraph_open":
            text = _inline(tokens[i + 1], lang)
            if in_item:
                text = TASK_RE.sub("", text.strip())
                add("list_item", pending_prefix + text if text.strip() else "")
                pending_prefix = ""
            else:
                add("para", text)
            i += 2
        elif t in ("fence", "code_block"):
            if code_block_mode == "marker":
                add("marker", phrase(lang, "code_block"))
        elif t == "hr":
            doc.blocks.append(Block("rule"))
        elif t == "html_block":
            add("para", _strip_html(tok.content))
        elif t == "table_open":
            i = _table(tokens, i, lang, table_mode, add)
        i += 1

    if not doc.title:
        doc.title = meta.get("title", "")
    return doc


def _table(tokens, i: int, lang: str, table_mode: str, add) -> int:
    headers: list[str] = []
    rows: list[list[str]] = []
    row: list[str] = []
    in_head = False
    while tokens[i].type != "table_close":
        tok = tokens[i]
        if tok.type == "thead_open":
            in_head = True
        elif tok.type == "thead_close":
            in_head = False
        elif tok.type == "tr_open":
            row = []
        elif tok.type == "inline":
            row.append(_inline(tok, lang).strip())
        elif tok.type == "tr_close":
            (headers.extend if in_head else rows.append)(row)
        i += 1
    if table_mode == "skip" or not rows:
        return i
    count = len(rows)
    add("marker", phrase(lang, "table_one") if count == 1 else phrase(lang, "table_many", n=count))
    for n, cells in enumerate(rows[:MAX_TABLE_ROWS], start=1):
        parts = [f"{h}, {v}" if h else v for h, v in zip(headers or [""] * len(cells), cells) if v]
        if parts:
            add("table_row", f"{phrase(lang, 'row', i=n)}: " + "; ".join(parts) + ".")
    if count > MAX_TABLE_ROWS:
        add("marker", phrase(lang, "rows_omitted"))
    return i
