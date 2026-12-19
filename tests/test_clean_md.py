from pathlib import Path

import pytest

from text2mp3 import clean_md

CASES = Path(__file__).parent / "cases"


def render(source: str, lang: str = "pt-PT", **kwargs) -> str:
    doc = clean_md.parse(source, lang, **kwargs)
    return "\n".join(f"[{b.kind}] {b.text}".rstrip() for b in doc.blocks)


@pytest.mark.parametrize("md_file", sorted(CASES.glob("*.md")), ids=lambda p: p.stem)
def test_golden(md_file: Path):
    expected = md_file.with_suffix(".expected.txt").read_text(encoding="utf-8").rstrip("\n")
    assert render(md_file.read_text(encoding="utf-8")) == expected


def test_code_block_skip_mode():
    assert render("Olá.\n\n```\nx = 1\n```\n", code_block_mode="skip") == "[para] Olá."


def test_table_skip_mode():
    assert render("| a |\n|---|\n| 1 |\n", table_mode="skip") == ""


def test_table_over_limit_is_truncated():
    rows = "\n".join(f"| {i} |" for i in range(40))
    out = render(f"| n |\n|---|\n{rows}\n")
    assert "Linha 30:" in out and "Linha 31:" not in out
    assert out.endswith("[marker] restantes linhas omitidas")


def test_english_markers():
    assert render("```\nx\n```\n", lang="en") == "[marker] code block omitted"


def test_title_from_first_h1_and_front_matter_fallback():
    assert clean_md.parse("# Olá *mundo*\n", "pt-PT").title == "Olá mundo"
    assert clean_md.parse("---\ntitle: Do Front\n---\n\ntexto\n", "pt-PT").title == "Do Front"


def test_footnote_definitions_are_dropped():
    assert render("Texto[^a].\n\n[^a]: Nota.\n") == "[para] Texto."


def test_script_and_style_dropped():
    assert render("<style>p{}</style>\n\nTexto\n") == "[para] Texto"


def test_front_matter_lang():
    assert clean_md.read_front_matter("---\nlang: en\ntitle: 'X'\n---\nbody")["lang"] == "en"
