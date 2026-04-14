import logging
import random
import shutil
import subprocess
from pathlib import Path

from app.config import get_config
from app.models import VideoTask

logger = logging.getLogger(__name__)

VIDEO_EXTENSIONS = {".mp4", ".mov", ".mkv", ".avi"}
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
AUDIO_EXTENSIONS = {".mp3", ".wav", ".m4a", ".aac", ".flac", ".ogg"}


def pick_background(task: VideoTask) -> Path | None:
    config = get_config()
    bg_dir = config.assets_path / "backgrounds" / (task.bg_group or "default")
    if not bg_dir.exists():
        return None

    candidates = [
        path
        for path in bg_dir.iterdir()
        if path.is_file() and path.suffix.lower() in VIDEO_EXTENSIONS | IMAGE_EXTENSIONS
    ]
    if not candidates:
        return None

    return random.choice(candidates)


def pick_bgm(group: str = "book") -> Path | None:
    config = get_config()
    music_dir = config.assets_path / "music" / group
    if not music_dir.exists():
        return None

    candidates = [
        path
        for path in music_dir.iterdir()
        if path.is_file() and path.suffix.lower() in AUDIO_EXTENSIONS
    ]
    if not candidates:
        return None

    return random.choice(candidates)


def _ffmpeg_subtitle_path(path: Path) -> str:
    normalized = path.resolve().as_posix()
    normalized = normalized.replace(":", r"\:")
    normalized = normalized.replace("'", r"\'")
    normalized = normalized.replace("[", r"\[").replace("]", r"\]")
    return normalized


def _subtitle_style_for_template(template: str) -> str:
    # libass style. Colours are &HAABBGGRR
    if template == "bookish":
        return (
            "Fontsize=20,"
            "PrimaryColour=&H00221B16,"
            "OutlineColour=&H00E7D8BC,"
            "BorderStyle=1,Outline=2,Shadow=0,"
            "Alignment=2,MarginV=210"
        )
    if template == "healing":
        return (
            "Fontsize=20,"
            "PrimaryColour=&H00FFFFFF,"
            "OutlineColour=&H00000000,"
            "BorderStyle=1,Outline=2,Shadow=0,"
            "Alignment=2,MarginV=190"
        )

    return (
        "Fontsize=20,"
        "PrimaryColour=&H00FFFFFF,"
        "OutlineColour=&H00000000,"
        "BorderStyle=1,Outline=2,Shadow=0,"
        "Alignment=2,MarginV=180"
    )


def _build_video_filters(subtitle_path: Path, template: str) -> str:
    subtitle_value = _ffmpeg_subtitle_path(subtitle_path)
    style = _subtitle_style_for_template(template)

    pre = (
        "scale=1080:1920:force_original_aspect_ratio=increase,"
        "crop=1080:1920,"
    )

    return pre + f"subtitles='{subtitle_value}':force_style='{style}'"


def _ken_burns_filters() -> str:
    # 30fps. More noticeable push-in and drift.
    return (
        "scale=1300:2312,"
        "zoompan=z='min(zoom+0.0014,1.18)':x='iw/2-(iw/zoom/2)+40*sin(on/40)':y='ih/2-(ih/zoom/2)+55*cos(on/55)':d=1:s=1080x1920:fps=30,"
    )


def _resolve_ffmpeg_bin() -> str:
    config = get_config()
    ffmpeg_bin = config.ffmpeg_bin

    expanded = Path(ffmpeg_bin).expanduser()
    if expanded.exists():
        return str(expanded)

    if shutil.which(ffmpeg_bin):
        return ffmpeg_bin

    raise FileNotFoundError(
        f"ffmpeg executable not found: {ffmpeg_bin}. Install ffmpeg and ensure it is in PATH, or set FFMPEG_BIN in .env (absolute path recommended)."
    )


def render_video(
    background_path: str | Path | None,
    audio_path: str | Path,
    subtitle_path: str | Path,
    output_path: str | Path,
    title: str,
    template: str,
    duration: int,
    cover_path: str | Path | None = None,
) -> None:
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)

    ffmpeg_bin = _resolve_ffmpeg_bin()
    voice_audio = Path(audio_path)
    subtitle = Path(subtitle_path)
    background = Path(background_path) if background_path else None
    cover = Path(cover_path) if cover_path else None
    visual_source = background if background and background.exists() else cover

    if visual_source is None or not visual_source.exists():
        raise FileNotFoundError("No background or cover image available for rendering")
    if not voice_audio.exists():
        raise FileNotFoundError(f"Audio file not found: {voice_audio}")
    if not subtitle.exists():
        raise FileNotFoundError(f"Subtitle file not found: {subtitle}")

    # Pick BGM for bookish/healing by default
    bgm = pick_bgm("book" if template == "bookish" else "book")

    video_filters = _build_video_filters(subtitle, template)
    if visual_source.suffix.lower() in IMAGE_EXTENSIONS:
        video_filters = _ken_burns_filters() + video_filters

    # Audio mix: voice (post-processed) + bgm(low volume). If no bgm, just voice.
    config = get_config()
    bgm_volume = config.bgm_volume
    voice_gain = config.voice_gain

    voice_chain = f"volume={voice_gain}"
    if config.enable_voice_post:
        # Light dynamic stabilization + subtle echo (reverb-like) for a less synthetic feel.
        # Use widely-available filters to keep compatibility.
        voice_chain += ",dynaudnorm=f=150:g=7,highpass=f=90,lowpass=f=12000,aecho=0.8:0.88:25|45:0.10|0.06"

    if bgm is not None:
        audio_filter = (
            f"[1:a]{voice_chain}[a1];"
            f"[2:a]volume={bgm_volume},aloop=loop=-1:size=2e+09[a2];"
            "[a1][a2]amix=inputs=2:duration=first:dropout_transition=2[a]"
        )
    else:
        audio_filter = f"[1:a]{voice_chain}[a]"

    command: list[str]

    if visual_source.suffix.lower() in VIDEO_EXTENSIONS:
        command = [
            ffmpeg_bin,
            "-y",
            "-stream_loop",
            "-1",
            "-i",
            str(visual_source),
            "-i",
            str(voice_audio),
        ]
    else:
        command = [
            ffmpeg_bin,
            "-y",
            "-loop",
            "1",
            "-i",
            str(visual_source),
            "-i",
            str(voice_audio),
        ]

    if bgm is not None:
        command += ["-stream_loop", "-1", "-i", str(bgm)]

    # filter_complex for audio mixing
    filter_complex = audio_filter

    command += [
        "-filter_complex",
        filter_complex,
        "-map",
        "0:v:0",
        "-map",
        "[a]",
        "-vf",
        video_filters,
        "-c:v",
        "libx264",
        "-preset",
        "medium",
        "-crf",
        "23",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
    ]

    if visual_source.suffix.lower() in IMAGE_EXTENSIONS:
        command += ["-t", str(duration)]

    command += ["-shortest", str(output)]

    logger.info("Rendering MP4 with ffmpeg: %s", output)
    completed = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if completed.returncode != 0:
        raise RuntimeError(f"ffmpeg render failed: {completed.stderr.strip()}")
