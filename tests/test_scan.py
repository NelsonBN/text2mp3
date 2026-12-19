from pathlib import Path

from text2mp3.scan import find_files, is_up_to_date, output_path


def touch(path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("x", encoding="utf-8")
    return path


def test_case_insensitive_extension_and_non_recursive(tmp_path):
    touch(tmp_path / "a.md")
    touch(tmp_path / "B.MD")
    touch(tmp_path / "c.txt")
    touch(tmp_path / "sub" / "d.md")
    names = [p.name for p in find_files(tmp_path, ".md", recursive=False)]
    assert names == ["B.MD", "a.md"]


def test_recursive_skips_hidden(tmp_path):
    touch(tmp_path / "sub" / "d.md")
    touch(tmp_path / ".git" / "e.md")
    touch(tmp_path / ".hidden.md")
    found = find_files(tmp_path, ".md", recursive=True)
    assert [p.relative_to(tmp_path).as_posix() for p in found] == ["sub/d.md"]


def test_empty_folder(tmp_path):
    assert find_files(tmp_path, ".md", recursive=True) == []


def test_extension_alone_is_not_a_match(tmp_path):
    touch(tmp_path / ".md")
    assert find_files(tmp_path, ".md", recursive=False) == []


def test_output_mapping_mirrors_subfolders(tmp_path):
    src = tmp_path / "in" / "a" / "b" / "x.MD"
    assert output_path(tmp_path / "in", tmp_path / "out", src, ".md") == tmp_path / "out" / "a" / "b" / "x.mp3"


def test_up_to_date(tmp_path):
    src = touch(tmp_path / "a.md")
    out = tmp_path / "a.mp3"
    assert not is_up_to_date(src, out)
    out.write_text("x")
    import os
    os.utime(src, (1, 1))
    assert is_up_to_date(src, out)
    os.utime(src, (out.stat().st_mtime + 100,) * 2)
    assert not is_up_to_date(src, out)
