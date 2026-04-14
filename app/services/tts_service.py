import asyncio
import json
import logging
import shutil
import subprocess
import wave
from pathlib import Path

from app.config import get_config

logger = logging.getLogger(__name__)

try:
    import edge_tts
except ImportError:  # pragma: no cover
    edge_tts = None


def _estimate_duration(text: str) -> float:
    return max(len(text) / 5.0, 6.0)


def _write_silent_wav(output_path: Path, duration_sec: float, sample_rate: int = 16000) -> None:
    frames = int(duration_sec * sample_rate)
    with wave.open(str(output_path), "w") as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(sample_rate)
        wav_file.writeframes(b"\x00\x00" * frames)


async def _generate_edge_tts(text: str, voice: str, output_path: Path, rate: str, pitch: str) -> None:
    try:
        communicate = edge_tts.Communicate(text=text, voice=voice, rate=rate, pitch=pitch)
    except TypeError:
        # Some edge-tts versions may not accept rate/pitch kwargs
        communicate = edge_tts.Communicate(text=text, voice=voice)
    await communicate.save(str(output_path))


def _resolve_ffprobe_bin() -> str | None:
    config = get_config()
    candidate = config.ffprobe_bin
    if Path(candidate).exists() or shutil.which(candidate):
        return candidate
    return None


def _probe_duration(audio_path: Path) -> float | None:
    ffprobe_bin = _resolve_ffprobe_bin()
    if not ffprobe_bin:
        return None

    command = [
        ffprobe_bin,
        "-v",
        "error",
        "-show_entries",
        "format=duration",
        "-of",
        "json",
        str(audio_path),
    ]
    completed = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if completed.returncode != 0:
        return None

    try:
        payload = json.loads(completed.stdout)
        return float(payload["format"]["duration"])
    except (KeyError, ValueError, TypeError, json.JSONDecodeError):
        return None


def synthesize_voice(text: str, voice: str, output_path: str | Path) -> tuple[Path, float]:
    config = get_config()
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    estimated_duration = _estimate_duration(text)

    if config.use_real_tts:
        if edge_tts is None:
            logger.warning("edge-tts is not installed, fallback to silent wav")
        else:
            try:
                asyncio.run(_generate_edge_tts(text, voice, output, config.tts_rate, config.tts_pitch))
                actual_duration = _probe_duration(output) or estimated_duration
                logger.info("Generated real TTS audio: %s", output)
                return output, actual_duration
            except Exception as exc:  # pragma: no cover
                logger.warning("Real TTS failed, fallback to silent wav: %s", exc)

    silent_output = output.with_suffix(".wav")
    _write_silent_wav(silent_output, estimated_duration)
    logger.info("Created placeholder silent audio: %s", silent_output)
    return silent_output, estimated_duration
