"""Build-time download of Piper voices (model, config, model card).

`piper_tts.download_voices` does not URL-quote non-ASCII voice names such as
`pt_PT-tugão-medium`, so we fetch the files ourselves from the same repository.
"""
import sys
import unicodedata
import urllib.parse
import urllib.request
from pathlib import Path

BASE = "https://huggingface.co/rhasspy/piper-voices/resolve/main"


def download(url: str, dest: Path) -> None:
    tmp = dest.with_name(dest.name + ".tmp")
    with urllib.request.urlopen(url, timeout=120) as resp, open(tmp, "wb") as out:
        while block := resp.read(1 << 20):
            out.write(block)
    tmp.replace(dest)


def main() -> None:
    target = Path(sys.argv[1])
    target.mkdir(parents=True, exist_ok=True)
    for voice in sys.argv[2:]:
        voice = unicodedata.normalize("NFC", voice)
        locale, speaker, quality = voice.split("-")
        folder = f"{locale.split('_')[0]}/{locale}/{speaker}/{quality}"
        for suffix, required in ((".onnx", True), (".onnx.json", True), (".MODEL_CARD", False)):
            remote = "MODEL_CARD" if suffix == ".MODEL_CARD" else f"{voice}{suffix}"
            url = f"{BASE}/{urllib.parse.quote(folder + '/' + remote)}"
            try:
                download(url, target / f"{voice}{suffix}")
                print(f"downloaded {voice}{suffix}")
            except Exception as exc:
                if required:
                    raise SystemExit(f"failed to download {url}: {exc}")
                print(f"warning: no model card for {voice}: {exc}")


main()
