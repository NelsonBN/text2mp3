"""Batch loop: scan, convert each file, report, exit code."""
import logging
import tempfile
import time
from pathlib import Path
from typing import Callable

from . import clean_md, clean_text, lang as langdetect
from .audio import Mp3Encoder, fade_edges, format_time, silence
from .chunk import make_chunks
from .config import DEFAULT_VOICES, Config, ConfigError
from .engine import Engine, PiperEngine, VoiceNotFound, voice_file
from .scan import find_files, is_up_to_date, output_path

log = logging.getLogger("text2mp3")
MARKDOWN_EXTENSIONS = (".md", ".markdown")
PROGRESS_INTERVAL = 5.0

EngineFactory = Callable[[Config, str], Engine]


def _piper_factory(cfg: Config, voice: str) -> Engine:
    return PiperEngine(cfg.voices_dir, voice, cfg.speed, cfg.threads)


def _normalize_lang(value: str) -> str | None:
    value = value.strip().lower().replace("_", "-")
    if value in ("pt-br",):
        return "pt-BR"
    if value in ("pt", "pt-pt"):
        return "pt-PT"
    if value.startswith("en"):
        return "en"
    return None


def resolve_language(raw: str, cfg: Config, is_markdown: bool) -> str:
    if is_markdown:
        declared = clean_md.read_front_matter(raw).get("lang") or clean_md.read_front_matter(raw).get("language")
        if declared:
            lang = _normalize_lang(declared)
            if lang:
                return lang
            log.warning("  unknown front matter language %r, using %s", declared, cfg.language)
    if cfg.language == "auto":
        return langdetect.detect(raw)
    return cfg.language


def check_setup(cfg: Config) -> None:
    if not cfg.in_dir.is_dir():
        raise ConfigError(f"input folder {cfg.in_dir} does not exist (check INPUT_DIR in .env)")
    try:
        cfg.out_dir.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryFile(dir=cfg.out_dir):
            pass
    except OSError as exc:
        raise ConfigError(
            f"output folder {cfg.out_dir} is not writable ({exc}); check OUTPUT_DIR and PUID/PGID"
        ) from exc
    voices = [cfg.voice] if cfg.voice else (
        list(DEFAULT_VOICES.values()) if cfg.language == "auto" else [DEFAULT_VOICES[cfg.language]]
    )
    for voice in voices:
        try:
            voice_file(cfg.voices_dir, voice)
        except VoiceNotFound as exc:
            raise ConfigError(str(exc)) from exc


def convert(source: Path, target: Path, cfg: Config, engines: dict, factory: EngineFactory) -> None:
    raw = source.read_text(encoding="utf-8-sig")
    is_markdown = source.suffix.lower() in MARKDOWN_EXTENSIONS
    lang = resolve_language(raw, cfg, is_markdown)
    if is_markdown:
        doc = clean_md.parse(raw, lang, cfg.code_block_mode, cfg.table_mode, cfg.pronunciations)
    else:
        blocks = [clean_md.Block("para", clean_text.normalize_text(p, lang, cfg.pronunciations))
                  for p in clean_text.clean_plain(raw)]
        doc = clean_md.Document([b for b in blocks if b.text])
    chunks = [c for c in make_chunks(doc.blocks, cfg)]
    if not any(c.text for c in chunks):
        raise ValueError("no speakable text after cleaning")

    voice = cfg.voice_for(lang)
    if voice not in engines:
        log.info("  loading voice %s", voice)
        engines[voice] = factory(cfg, voice)
    engine = engines[voice]

    rel_parent = source.relative_to(cfg.in_dir).parent.name
    tags = {"title": doc.title or source.stem, "album": rel_parent, "artist": "text2mp3"}
    spoken_total = sum(1 for c in chunks if c.text)
    log.info("  language %s, voice %s, %d chunks", lang, voice, spoken_total)

    started = time.monotonic()
    last_log = started
    done = 0
    pending = 0.0
    first = True
    with Mp3Encoder(target, engine.sample_rate, cfg.bitrate, tags) as encoder:
        for chunk in chunks:
            if not chunk.text:
                pending = max(pending, chunk.before, chunk.after)
                continue
            gap = max(pending, chunk.before)
            if gap > 0 and not first:
                encoder.write(silence(gap, engine.sample_rate))
            first = False
            for n, pcm in enumerate(engine.synthesize(chunk.text)):
                if n:
                    encoder.write(silence(cfg.silence_sentence, engine.sample_rate))
                encoder.write(fade_edges(pcm, engine.sample_rate))
            pending = chunk.after
            done += 1
            now = time.monotonic()
            if now - last_log >= PROGRESS_INTERVAL or done == spoken_total:
                last_log = now
                log.info("  chunk %d/%d | audio %s | elapsed %s", done, spoken_total,
                         format_time(encoder.duration), format_time(now - started))
    elapsed = time.monotonic() - started
    rtf = elapsed / encoder.duration if encoder.duration else 0.0
    log.info("  done: %s of audio in %s (real-time factor %.2f)",
             format_time(encoder.duration), format_time(elapsed), rtf)


def run(cfg: Config, factory: EngineFactory = _piper_factory) -> int:
    """Returns the process exit code: 0 ok, 1 some files failed, 2 fatal config error."""
    try:
        check_setup(cfg)
    except ConfigError as exc:
        log.error("configuration error: %s", exc)
        return 2

    files = find_files(cfg.in_dir, cfg.extension, cfg.recursive)
    if not files:
        log.warning("no %s files found in %s (recursive=%s); nothing to do",
                    cfg.extension, cfg.in_dir, cfg.recursive)
        return 0

    log.info("found %d file(s) with extension %s", len(files), cfg.extension)
    engines: dict = {}
    claimed: dict[Path, Path] = {}
    converted, skipped = 0, 0
    failures: list[tuple[Path, str]] = []
    started = time.monotonic()

    for n, source in enumerate(files, start=1):
        rel = source.relative_to(cfg.in_dir)
        target = output_path(cfg.in_dir, cfg.out_dir, source, cfg.extension)
        log.info("[%d/%d] %s", n, len(files), rel)
        try:
            if target in claimed:
                raise ValueError(f"output {target.name} would overwrite the one from {claimed[target].name}")
            claimed[target] = source
            if not cfg.force and is_up_to_date(source, target):
                log.info("  skipped (up to date)")
                skipped += 1
                continue
            convert(source, target, cfg, engines, factory)
            converted += 1
        except Exception as exc:  # one bad file must not stop the batch
            log.error("  FAILED: %s: %s", type(exc).__name__, exc)
            failures.append((rel, f"{type(exc).__name__}: {exc}"))

    log.info("finished in %s: %d converted, %d skipped, %d failed",
             format_time(time.monotonic() - started), converted, skipped, len(failures))
    for rel, message in failures:
        log.error("  failed: %s (%s)", rel, message)
    return 1 if failures else 0
