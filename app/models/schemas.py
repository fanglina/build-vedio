from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal


@dataclass
class VideoTask:
    id: str
    book_name: str
    quote: str
    author: str = ""
    style: str = "成长"
    audience: str = ""
    template: str = "minimalist"
    voice: str = "zh-CN-XiaoxiaoNeural"
    duration: int = 20
    bg_group: str = "default"
    title_mode: str = "共鸣"
    enable: int = 1
    status: str = "pending"
    remark: str = ""


@dataclass
class GeneratedCopy:
    script: str
    publish_copy: str
    titles: list[str] = field(default_factory=list)
    cover_texts: list[str] = field(default_factory=list)
    hashtags: list[str] = field(default_factory=list)


@dataclass
class RenderResult:
    task_id: str
    output_dir: Path
    final_title: str
    script_path: Path
    audio_path: Path
    subtitle_path: Path
    cover_path: Path
    video_path: Path
    metadata_path: Path
    status: Literal["done", "failed"] = "done"
