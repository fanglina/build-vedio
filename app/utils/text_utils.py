import re


def sanitize_filename(value: str) -> str:
    cleaned = re.sub(r"[\\/:*?\"<>|]", "_", value.strip())
    cleaned = re.sub(r"\s+", "_", cleaned)
    return cleaned[:80] or "untitled"


def split_sentences(text: str) -> list[str]:
    normalized = re.sub(r"\s+", " ", text.strip())
    if not normalized:
        return []

    parts = re.split(r"(?<=[。！？!?；;])", normalized)
    sentences = []
    for part in parts:
        part = part.strip()
        if not part:
            continue
        if len(part) <= 22:
            sentences.append(part)
            continue

        chunks = re.split(r"(?<=[，,：:])", part)
        for chunk in chunks:
            chunk = chunk.strip()
            if chunk:
                sentences.append(chunk)
    return sentences or [normalized]
