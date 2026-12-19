from pathlib import Path

from text2mp3.chunk import MAX_CHARS, make_chunks, split_text
from text2mp3.clean_md import Block
from text2mp3.config import Config


def cfg() -> Config:
    return Config(Path("i"), Path("o"), Path("v"))


def test_short_text_is_one_chunk():
    assert split_text("Olá mundo.") == ["Olá mundo."]


def test_long_paragraph_splits_on_sentences_never_mid_word():
    text = " ".join(f"Esta é a frase número {i} do texto." for i in range(60))
    pieces = split_text(text)
    assert len(pieces) > 1
    assert all(len(p) <= MAX_CHARS for p in pieces)
    assert " ".join(pieces) == text


def test_overlong_sentence_is_split_at_spaces():
    text = " ".join(["palavra"] * 200)
    pieces = split_text(text)
    assert all(len(p) <= MAX_CHARS for p in pieces)
    assert " ".join(pieces) == text


def test_pauses_by_block_kind():
    c = cfg()
    chunks = make_chunks([Block("h1", "T."), Block("heading", "S."), Block("para", "P"),
                          Block("list_item", "L"), Block("rule")], c)
    h1, heading, para, item, rule = chunks
    assert h1.before > heading.before > 0
    assert h1.after > heading.after > 0
    assert para.after == c.silence_paragraph
    assert item.after < para.after
    assert rule.text == "" and rule.before == 1.0


def test_sub_chunks_use_sentence_pause_until_last():
    text = " ".join(f"Frase número {i} do texto longo." for i in range(60))
    chunks = make_chunks([Block("para", text)], cfg())
    assert all(c.after == 0.25 for c in chunks[:-1])
    assert chunks[-1].after == 0.6
