"""TTS engines behind a minimal interface (only Piper for now)."""
from pathlib import Path
from typing import Iterator, Protocol


class Engine(Protocol):
    sample_rate: int

    def synthesize(self, text: str) -> Iterator[bytes]:
        """Yield 16-bit mono PCM, one piece per sentence."""
        ...


class VoiceNotFound(Exception):
    pass


def voice_file(voices_dir: Path, voice: str) -> Path:
    path = voices_dir / f"{voice}.onnx"
    if not path.is_file() or not Path(f"{path}.json").is_file():
        raise VoiceNotFound(f"voice {voice!r} not found in {voices_dir} (is it baked into the image?)")
    return path


class PiperEngine:
    def __init__(self, voices_dir: Path, voice: str, speed: float = 1.0, threads: int = 0):
        from piper_tts import PiperVoice, SynthesisConfig  # imported lazily: tests do not need Piper

        path = voice_file(voices_dir, voice)
        self._voice = PiperVoice.load(path)
        if threads > 0:  # PiperVoice.load() has no thread option: swap in a configured session
            import onnxruntime

            options = onnxruntime.SessionOptions()
            options.intra_op_num_threads = threads
            self._voice.session = onnxruntime.InferenceSession(
                str(path), sess_options=options, providers=["CPUExecutionProvider"])
        self.sample_rate = self._voice.config.sample_rate
        self._syn_config = None if speed == 1.0 else SynthesisConfig(length_scale=1.0 / speed)

    def synthesize(self, text: str) -> Iterator[bytes]:
        for chunk in self._voice.synthesize(text, syn_config=self._syn_config):
            yield chunk.audio_int16_bytes
