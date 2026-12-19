"""PCM helpers and the ffmpeg MP3 encoder (one continuous encode, so no clicks between chunks)."""
import os
import subprocess
from array import array
from pathlib import Path

FADE_MS = 8


def silence(seconds: float, sample_rate: int) -> bytes:
    return bytes(2 * int(round(seconds * sample_rate)))


def fade_edges(pcm: bytes, sample_rate: int, ms: int = FADE_MS) -> bytes:
    """Short linear fade-in/out on 16-bit mono PCM to avoid clicks at chunk boundaries."""
    samples = array("h")
    samples.frombytes(pcm)
    n = min(int(sample_rate * ms / 1000), len(samples) // 2)
    for k in range(n):
        gain = k / n
        samples[k] = int(samples[k] * gain)
        samples[-1 - k] = int(samples[-1 - k] * gain)
    return samples.tobytes()


def format_time(seconds: float) -> str:
    seconds = int(round(seconds))
    hours, rest = divmod(seconds, 3600)
    minutes, secs = divmod(rest, 60)
    return f"{hours:d}:{minutes:02d}:{secs:02d}" if hours else f"{minutes:02d}:{secs:02d}"


class Mp3Encoder:
    """Context manager: pipe s16le mono PCM in, get `<path>` out (atomic via `.part`)."""

    def __init__(self, path: Path, sample_rate: int, bitrate: str, tags: dict[str, str]):
        self.path = path
        self.part = path.with_name(path.name + ".part")
        self.sample_rate = sample_rate
        self.bitrate = bitrate
        self.tags = tags
        self.samples = 0
        self._proc: subprocess.Popen | None = None

    @property
    def duration(self) -> float:
        return self.samples / self.sample_rate

    def __enter__(self) -> "Mp3Encoder":
        self.path.parent.mkdir(parents=True, exist_ok=True)
        cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
               "-f", "s16le", "-ar", str(self.sample_rate), "-ac", "1", "-i", "-",
               "-map_metadata", "-1", "-c:a", "libmp3lame", "-b:a", self.bitrate,
               "-fflags", "+bitexact", "-flags:a", "+bitexact", "-id3v2_version", "3"]
        for key, value in self.tags.items():
            if value:
                cmd += ["-metadata", f"{key}={' '.join(value.split())}"]
        cmd += ["-f", "mp3", str(self.part)]
        self._proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
        return self

    def write(self, pcm: bytes) -> None:
        assert self._proc and self._proc.stdin
        try:
            self._proc.stdin.write(pcm)
        except OSError as exc:
            raise RuntimeError(f"ffmpeg stopped unexpectedly: {self._stderr()}") from exc
        self.samples += len(pcm) // 2

    def _stderr(self) -> str:
        assert self._proc and self._proc.stderr
        self._proc.wait()
        return self._proc.stderr.read().decode("utf-8", "replace").strip()

    def __exit__(self, exc_type, exc, tb) -> None:
        assert self._proc and self._proc.stdin
        if exc_type:
            self._proc.kill()
            self._proc.wait()
            self.part.unlink(missing_ok=True)
            return
        try:
            self._proc.stdin.close()
        except OSError:
            pass
        error = self._stderr()
        if self._proc.returncode != 0:
            self.part.unlink(missing_ok=True)
            raise RuntimeError(f"ffmpeg failed ({self._proc.returncode}): {error}")
        os.replace(self.part, self.path)
