# text2mp3

Converts text documents (Markdown by default) into MP3 narration, fully offline, using
[Piper TTS](https://github.com/OHF-Voice/piper1-gpl). Runs in Docker as a one-shot job.
Default voice: European Portuguese (`pt_PT-tugão-medium`).

## Quick start

```bash
cp .env.example .env      # then edit INPUT_DIR and OUTPUT_DIR (and optionally INPUT_EXTENSION)
docker compose run --build --rm text2mp3
```

The MP3 files appear in `OUTPUT_DIR`, one per input file with the same base name. `--rm` removes
the container when the batch ends, and the command returns the tool's exit code. Skip `--build`
once the image is built. (`docker compose up --build` also works, but leaves a stopped container
behind; clean it with `docker compose down`.)

Exit codes: `0` everything converted or up to date (also when no files matched), `1` at least one
file failed (the rest are still converted; failures are listed at the end), `2` configuration error.

## Configuration (`.env`)

`INPUT_DIR` and `OUTPUT_DIR` are **host** paths used only by Compose for the volume mounts.
Inside the container the tool always reads `/data/in` (read-only) and writes `/data/out`.
On Windows use forward slashes (`C:/Users/you/notes`).

| Variable | Default | Meaning |
|---|---|---|
| `INPUT_DIR` | – (required) | Host folder with the source files |
| `OUTPUT_DIR` | – (required) | Host folder for the MP3 files |
| `INPUT_EXTENSION` | `.md` | Extension to convert, case-insensitive. Not `.md`/`.markdown` means plain text (no Markdown parsing) |
| `RECURSIVE` | `false` | Include subfolders; the output mirrors the folder structure |
| `LANGUAGE` | `pt-PT` | `pt-PT`, `pt-BR`, `en` or `auto` (pt vs en per document). Front matter `lang:` overrides per file |
| `VOICE` | per language | Piper voice name. In the image: `pt_PT-tugão-medium` (Portugal), `pt_BR-faber-medium` (Brazil), `en_GB-alan-medium` (English) |
| `SPEED` | `1.0` | Speaking speed |
| `CODE_BLOCK_MODE` | `marker` | `marker` says "code block omitted", `skip` says nothing |
| `TABLE_MODE` | `rows` | `rows` reads row by row, `skip` omits tables |
| `MP3_BITRATE` | `64k` | Mono MP3 bitrate |
| `SILENCE_SENTENCE` / `SILENCE_PARAGRAPH` / `SILENCE_HEADING` | `0.25` / `0.6` / `0.8` | Pauses in seconds |
| `FORCE` | `false` | Regenerate even if the MP3 is newer than the source |
| `THREADS` | `0` | CPU threads for synthesis (0 = auto) |
| `PUID` / `PGID` | `1000` | User the container runs as (matters on native Linux; Docker Desktop ignores it) |

Notes:
- Files are skipped when their MP3 is newer than the source. Changing voice, speed or other
  settings needs `FORCE=true`.
- `VOICES` (plural, optional) is a build-time setting: the voices baked into the image, passed by
  `docker-compose.yml` as a build arg (default: the three voices above). After changing it, rebuild with
  `docker compose run --build --rm text2mp3`.
- Hidden files and folders (starting with `.`) and symlinks are ignored.
- Mispronounced words: add `word<TAB>respelling` lines to `src/data/pronunciations.tsv` and rebuild.
- Local use without Docker: `python -m text2mp3 --help` (flags override env vars; needs `ffmpeg`,
  the requirements, and `VOICES_DIR` pointing at the voices).

## What gets read aloud

| Markdown | Spoken |
|---|---|
| Headings | Plain sentence with longer pauses around it |
| Bold, italic, strikethrough, inline code | Text only (code identifiers are split into words) |
| Links | Link text; bare URLs become "ligação" |
| Images | "imagem: alt text"; badges are skipped |
| Code blocks | Marker (or nothing with `CODE_BLOCK_MODE=skip`) |
| Tables | "Linha 1: Coluna, valor; …" (first 30 rows) |
| Lists | One sentence per item; numbered items keep their number |
| Blockquotes | Read as normal paragraphs |
| Horizontal rules | Long pause |
| Front matter, HTML comments, footnotes | Skipped (`title` is used as the ID3 title) |
| Emoji | Removed; arrows and check marks are verbalised |
| Versions, file paths, abbreviations | Normalised (`v1.2.3` → "versão 1 ponto 2 ponto 3") |

Out of scope: math, reading code, English words inside Portuguese text (read with Portuguese
phonemes), full number-to-words conversion.

## Development

```bash
pip install -r requirements-dev.txt   # Piper itself is not needed for the unit tests
pytest                                # cleaning rules (golden cases in tests/cases), chunking, scan, config
tests/smoke/smoke.sh                    # end-to-end through Docker Compose, checks the MP3s
```

## Licensing

- The Piper engine is GPL-3.0-or-later. Voices are downloaded at build time from
  [rhasspy/piper-voices](https://huggingface.co/rhasspy/piper-voices); each voice's `MODEL_CARD`
  is kept next to it in `/opt/voices`.
- `pt_PT-tugão-medium` is fine-tuned from a CC BY 4.0 base (attribution applies if you share it).
- `en_GB-alan-medium` is **not licensed for commercial use** (see its model card). Personal use only.
- Do not redistribute the built image without checking these terms.
