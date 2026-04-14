from datetime import timedelta
from pathlib import Path

from app.utils import split_sentences


def _format_srt_time(seconds: float) -> str:
    td = timedelta(seconds=max(seconds, 0))
    total_ms = int(td.total_seconds() * 1000)
    hours, remainder = divmod(total_ms, 3600 * 1000)
    minutes, remainder = divmod(remainder, 60 * 1000)
    secs, milliseconds = divmod(remainder, 1000)
    return f"{hours:02}:{minutes:02}:{secs:02},{milliseconds:03}"


def build_subtitle(script: str, total_duration: float, output_path: str | Path) -> None:
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    sentences = split_sentences(script)
    if not sentences:
        sentences = [script.strip() or "精彩内容即将开始"]

    segment = max(total_duration / len(sentences), 1.5)
    current = 0.0
    lines: list[str] = []

    for index, sentence in enumerate(sentences, start=1):
        start = current
        end = min(current + segment, total_duration + 0.3)
        current = end
        lines.append(str(index))
        lines.append(f"{_format_srt_time(start)} --> {_format_srt_time(end)}")
        lines.append(sentence)
        lines.append("")

    path.write_text("\n".join(lines), encoding="utf-8")
