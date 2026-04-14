import json
import logging
from datetime import datetime
from pathlib import Path

import pandas as pd

from app.config import get_config
from app.models import RenderResult, VideoTask
from app.services.copy_service import generate_copy
from app.services.cover_service import create_cover
from app.services.subtitle_service import build_subtitle
from app.services.task_service import load_tasks
from app.services.tts_service import synthesize_voice
from app.services.video_service import pick_background, render_video
from app.utils import sanitize_filename

logger = logging.getLogger(__name__)


def _task_output_dir(task: VideoTask) -> Path:
    config = get_config()
    folder = f"{str(task.id).zfill(3)}_{sanitize_filename(task.book_name)}"
    path = config.output_path / folder
    path.mkdir(parents=True, exist_ok=True)
    return path


def _write_text(path: Path, content: str | list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = "\n".join(content) if isinstance(content, list) else content
    path.write_text(text, encoding="utf-8")


def _write_metadata(path: Path, payload: dict) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def process_task(task: VideoTask) -> RenderResult:
    output_dir = _task_output_dir(task)
    copy = generate_copy(task)

    titles_path = output_dir / "titles.txt"
    cover_texts_path = output_dir / "cover_texts.txt"
    script_path = output_dir / "script.txt"
    publish_path = output_dir / "publish.txt"
    hashtags_path = output_dir / "hashtags.txt"
    audio_request_path = output_dir / "voice.mp3"
    subtitle_path = output_dir / "subtitle.srt"
    cover_path = output_dir / "cover.png"
    video_path = output_dir / "final.mp4"
    metadata_path = output_dir / "metadata.json"

    _write_text(titles_path, copy.titles)
    _write_text(cover_texts_path, copy.cover_texts)
    _write_text(script_path, copy.script)
    _write_text(publish_path, copy.publish_copy)
    _write_text(hashtags_path, copy.hashtags)

    audio_file_path, audio_duration = synthesize_voice(copy.script, task.voice, audio_request_path)
    build_subtitle(copy.script, audio_duration, subtitle_path)
    create_cover(task.book_name, copy.cover_texts[0], cover_path, task.template)

    background = pick_background(task)
    render_video(
        background_path=background,
        audio_path=audio_file_path,
        subtitle_path=subtitle_path,
        output_path=video_path,
        title=copy.titles[0],
        template=task.template,
        duration=max(task.duration, int(audio_duration) + 1),
        cover_path=cover_path,
    )

    metadata = {
        "task_id": task.id,
        "book_name": task.book_name,
        "author": task.author,
        "quote": task.quote,
        "style": task.style,
        "template": task.template,
        "voice": task.voice,
        "duration_target": task.duration,
        "audio_duration": audio_duration,
        "final_title": copy.titles[0],
        "final_cover_text": copy.cover_texts[0],
        "background": str(background) if background else "",
        "output_video": str(video_path),
        "created_at": datetime.now().isoformat(timespec="seconds"),
    }
    _write_metadata(metadata_path, metadata)

    logger.info("Processed task %s -> %s", task.id, output_dir)
    return RenderResult(
        task_id=task.id,
        output_dir=output_dir,
        final_title=copy.titles[0],
        script_path=script_path,
        audio_path=audio_file_path,
        subtitle_path=subtitle_path,
        cover_path=cover_path,
        video_path=video_path,
        metadata_path=metadata_path,
        status="done",
    )


def _update_status_file(excel_path: Path, results: list[RenderResult]) -> None:
    if not results:
        return

    suffix = excel_path.suffix.lower()
    ids = {result.task_id: result for result in results}

    if suffix == ".csv":
        df = pd.read_csv(excel_path)
    else:
        df = pd.read_excel(excel_path)

    for idx, row in df.iterrows():
        task_id = str(row.get("id", "")).strip()
        if task_id not in ids:
            continue
        result = ids[task_id]
        df.loc[idx, "status"] = result.status
        df.loc[idx, "output_dir"] = str(result.output_dir)
        df.loc[idx, "final_title"] = result.final_title

    if suffix == ".csv":
        df.to_csv(excel_path, index=False)
    else:
        df.to_excel(excel_path, index=False)


def process_batch(excel_path: str | None = None, task_id: str | None = None, force: bool = False) -> list[RenderResult]:
    config = get_config()
    input_path = Path(excel_path) if excel_path else config.input_path
    tasks = load_tasks(input_path, force=force)

    if task_id is not None:
        tasks = [task for task in tasks if str(task.id) == str(task_id)]

    results: list[RenderResult] = []
    for task in tasks:
        try:
            results.append(process_task(task))
        except Exception as exc:
            logger.exception("Failed to process task %s: %s", task.id, exc)
            output_dir = _task_output_dir(task)
            metadata_path = output_dir / "metadata.json"
            _write_metadata(
                metadata_path,
                {
                    "task_id": task.id,
                    "status": "failed",
                    "error": str(exc),
                    "created_at": datetime.now().isoformat(timespec="seconds"),
                },
            )
            results.append(
                RenderResult(
                    task_id=task.id,
                    output_dir=output_dir,
                    final_title="",
                    script_path=output_dir / "script.txt",
                    audio_path=output_dir / "voice.wav",
                    subtitle_path=output_dir / "subtitle.srt",
                    cover_path=output_dir / "cover.png",
                    video_path=output_dir / "final.mp4",
                    metadata_path=metadata_path,
                    status="failed",
                )
            )

    _update_status_file(input_path, results)
    return results
