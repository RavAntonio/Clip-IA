from __future__ import annotations

from typing import Any


def parse_timestamp(value: str) -> float:
    parts = value.split(":")
    if len(parts) == 2:
        minutes, seconds = parts
        return int(minutes) * 60 + float(seconds)
    if len(parts) == 3:
        hours, minutes, seconds = parts
        return int(hours) * 3600 + int(minutes) * 60 + float(seconds)
    return float(value)


def format_timestamp(seconds: float) -> str:
    total = max(0, int(seconds))
    return f"{total // 3600:02d}:{total // 60 % 60:02d}:{total % 60:02d}"


def transcript_text(transcript: dict[str, Any]) -> str:
    return "\n".join(
        f"[{format_timestamp(item['start'])}] {item['text']}"
        for item in transcript["segments"]
    )
