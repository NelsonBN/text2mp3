"""Configuration: environment variables are primary, CLI flags override them."""
import argparse
import os
from dataclasses import dataclass, field
from pathlib import Path

DEFAULT_VOICES = {
    "pt-PT": "pt_PT-tugão-medium",
    "pt-BR": "pt_BR-faber-medium",
    "en": "en_GB-alan-medium",
}
LANGUAGES = {"pt-PT", "pt-BR", "en", "auto"}


class ConfigError(Exception):
    """Invalid configuration (exit code 2)."""


@dataclass
class Config:
    in_dir: Path
    out_dir: Path
    voices_dir: Path
    extension: str = ".md"
    recursive: bool = False
    language: str = "pt-PT"
    voice: str = ""
    speed: float = 1.0
    code_block_mode: str = "marker"
    table_mode: str = "rows"
    bitrate: str = "64k"
    silence_sentence: float = 0.25
    silence_paragraph: float = 0.6
    silence_heading: float = 0.8
    force: bool = False
    threads: int = 0
    pronunciations: dict = field(default_factory=dict)

    def voice_for(self, lang: str) -> str:
        return self.voice or DEFAULT_VOICES[lang]


# (flag, env key, help)
OPTIONS = [
    ("input-dir", "IN_DIR", "folder with source files"),
    ("output-dir", "OUT_DIR", "folder for the MP3 files"),
    ("voices-dir", "VOICES_DIR", "folder with Piper voices"),
    ("extension", "INPUT_EXTENSION", "extension to convert (default .md)"),
    ("recursive", "RECURSIVE", "true|false"),
    ("language", "LANGUAGE", "pt-PT|pt-BR|en|auto"),
    ("voice", "VOICE", "Piper voice: pt_PT-tugão-medium (Portugal), pt_BR-faber-medium (Brazil), en_GB-alan-medium (English)"),
    ("speed", "SPEED", "1.0 = normal"),
    ("code-block-mode", "CODE_BLOCK_MODE", "marker|skip"),
    ("table-mode", "TABLE_MODE", "rows|skip"),
    ("bitrate", "MP3_BITRATE", "e.g. 64k"),
    ("silence-sentence", "SILENCE_SENTENCE", "seconds"),
    ("silence-paragraph", "SILENCE_PARAGRAPH", "seconds"),
    ("silence-heading", "SILENCE_HEADING", "seconds"),
    ("force", "FORCE", "true|false"),
    ("threads", "THREADS", "0 = auto"),
    ("pronunciations", "PRONUNCIATIONS", "TSV file: word<TAB>replacement"),
]


def _bool(value: str, name: str) -> bool:
    v = value.strip().lower()
    if v in ("1", "true", "yes", "on"):
        return True
    if v in ("0", "false", "no", "off", ""):
        return False
    raise ConfigError(f"{name}: expected true or false, got {value!r}")


def _number(value: str, name: str, cast, minimum: float = 0):
    try:
        number = cast(value)
    except ValueError:
        raise ConfigError(f"{name}: invalid number {value!r}") from None
    if number < minimum:
        raise ConfigError(f"{name}: must be >= {minimum}")
    return number


def _choice(value: str, name: str, choices: set) -> str:
    value = value.strip()
    if value not in choices:
        raise ConfigError(f"{name}: must be one of {sorted(choices)}, got {value!r}")
    return value


def load_pronunciations(path: str) -> dict:
    result: dict = {}
    if not path or not os.path.isfile(path):
        return result
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            if not line.strip() or line.startswith("#") or "\t" not in line:
                continue
            word, spoken = line.rstrip("\n").split("\t", 1)
            if word.strip():
                result[word.strip()] = spoken.strip()
    return result


def load(argv: list[str] | None = None, environ: dict | None = None) -> Config:
    env = dict(os.environ if environ is None else environ)
    parser = argparse.ArgumentParser(
        prog="text2mp3", description="Convert text documents to MP3 with Piper (offline)."
    )
    for flag, key, help_text in OPTIONS:
        parser.add_argument(f"--{flag}", help=f"{help_text} (env {key})")
    args = vars(parser.parse_args(argv))
    for flag, key, _ in OPTIONS:
        value = args.get(flag.replace("-", "_"))
        if value is not None:
            env[key] = value

    def get(key: str, default: str) -> str:
        value = env.get(key)
        return default if value is None else value

    extension = get("INPUT_EXTENSION", ".md").strip().lower() or ".md"
    if not extension.startswith("."):
        extension = "." + extension

    return Config(
        in_dir=Path(get("IN_DIR", "/data/in")),
        out_dir=Path(get("OUT_DIR", "/data/out")),
        voices_dir=Path(get("VOICES_DIR", "/opt/voices")),
        extension=extension,
        recursive=_bool(get("RECURSIVE", "false"), "RECURSIVE"),
        language=_choice(get("LANGUAGE", "pt-PT"), "LANGUAGE", LANGUAGES),
        voice=get("VOICE", "").strip(),
        speed=_number(get("SPEED", "1.0"), "SPEED", float, 0.1),
        code_block_mode=_choice(get("CODE_BLOCK_MODE", "marker"), "CODE_BLOCK_MODE", {"marker", "skip"}),
        table_mode=_choice(get("TABLE_MODE", "rows"), "TABLE_MODE", {"rows", "skip"}),
        bitrate=get("MP3_BITRATE", "64k").strip() or "64k",
        silence_sentence=_number(get("SILENCE_SENTENCE", "0.25"), "SILENCE_SENTENCE", float),
        silence_paragraph=_number(get("SILENCE_PARAGRAPH", "0.6"), "SILENCE_PARAGRAPH", float),
        silence_heading=_number(get("SILENCE_HEADING", "0.8"), "SILENCE_HEADING", float),
        force=_bool(get("FORCE", "false"), "FORCE"),
        threads=_number(get("THREADS", "0"), "THREADS", int),
        pronunciations=load_pronunciations(get("PRONUNCIATIONS", "")),
    )
