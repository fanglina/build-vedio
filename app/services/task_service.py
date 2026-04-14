import logging
from pathlib import Path

import pandas as pd

from app.config import get_config
from app.models import VideoTask

logger = logging.getLogger(__name__)

REQUIRED_COLUMNS = {"id", "book_name", "quote"}


def _clean_value(value, default: str = ""):
    if pd.isna(value):
        return default
    return str(value).strip()


def load_tasks(excel_path: str | Path | None = None, force: bool = False) -> list[VideoTask]:
    config = get_config()
    input_path = Path(excel_path) if excel_path else config.input_path
    if not input_path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    suffix = input_path.suffix.lower()
    if suffix == ".csv":
        df = pd.read_csv(input_path)
    else:
        df = pd.read_excel(input_path)

    missing = REQUIRED_COLUMNS - set(df.columns)
    if missing:
        raise ValueError(f"Missing required columns: {', '.join(sorted(missing))}")

    tasks: list[VideoTask] = []
    for _, row in df.iterrows():
        enable = int(row.get("enable", 1) or 1)
        status = _clean_value(row.get("status", "pending"), "pending")
        if enable != 1 or (not force and status.lower() == "done"):
            continue

        template = _clean_value(row.get("template"), config.default_template)
        voice_raw = _clean_value(row.get("voice"))
        voice_default = ("zh-CN-YunxiNeural" if template == "bookish" else config.default_voice)

        task = VideoTask(
            id=_clean_value(row.get("id")),
            book_name=_clean_value(row.get("book_name")),
            author=_clean_value(row.get("author")),
            quote=_clean_value(row.get("quote")),
            style=_clean_value(row.get("style"), config.default_style),
            audience=_clean_value(row.get("audience")),
            template=template,
            voice=voice_raw or voice_default,
            duration=int(row.get("duration", config.default_duration) or config.default_duration),
            bg_group=_clean_value(row.get("bg_group"), "book" if template == "bookish" else "default"),
            title_mode=_clean_value(row.get("title_mode"), "共鸣"),
            enable=enable,
            status=status,
            remark=_clean_value(row.get("remark")),
        )
        tasks.append(task)

    logger.info("Loaded %s pending tasks from %s", len(tasks), input_path)
    return tasks
