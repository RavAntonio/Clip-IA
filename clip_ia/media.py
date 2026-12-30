from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

from .processes import executable, run


LOGGER = logging.getLogger("clip_pipeline")


def download_vod(streamer: dict[str, Any], destination: Path) -> Path:
    destination.mkdir(parents=True, exist_ok=True)
    template = str(destination / "%(id)s.%(ext)s")
    archive_path = destination / ".downloaded.txt"
    archived_ids: set[str] = set()
    if archive_path.exists():
        archived_ids = {
            line.strip().split()[-1]
            for line in archive_path.read_text(encoding="utf-8").splitlines()
            if line.strip()
        }
    scan_limit = int(streamer.get("max_vods_scan", 20))
    recent_ids = run(
        [
            executable("yt-dlp"),
            "--flat-playlist",
            "--playlist-end",
            str(scan_limit),
            "--print",
            "%(id)s",
            streamer["url"],
        ],
        capture=True,
    ).splitlines()
    new_ids = [
        video_id.strip()
        for video_id in recent_ids
        if video_id.strip() and video_id.strip() not in archived_ids
    ]
    if not new_ids:
        raise RuntimeError(
            f"Aucune nouvelle VOD dans les {scan_limit} dernières vidéos de "
            f"{streamer['name']}."
        )
    video_url = f"https://www.youtube.com/watch?v={new_ids[0]}"
    before = set(destination.glob("*"))
    run(
        [
            executable("yt-dlp"),
            "--no-playlist",
            "--download-archive",
            str(archive_path),
            "-f",
            "bv*[height<=720]+ba/b[height<=720]/b",
            "--merge-output-format",
            "mp4",
            "-o",
            template,
            video_url,
        ]
    )
    candidates = sorted(
        (
            path
            for path in destination.glob("*")
            if path not in before
            and path.suffix.lower() in {".mp4", ".mkv", ".webm"}
        ),
        key=lambda path: path.stat().st_mtime,
        reverse=True,
    )
    if not candidates:
        raise RuntimeError(
            f"Aucune nouvelle VOD téléchargée pour {streamer['name']}."
        )
    return candidates[0]


def transcribe(video: Path, transcript_path: Path, model_name: str) -> dict[str, Any]:
    from faster_whisper import WhisperModel

    LOGGER.info("Transcription locale de %s avec %s", video.name, model_name)
    model = WhisperModel(model_name, device="cpu", compute_type="int8")
    segments, info = model.transcribe(
        str(video), vad_filter=True, word_timestamps=False
    )
    items = [
        {
            "start": round(segment.start, 2),
            "end": round(segment.end, 2),
            "text": segment.text.strip(),
        }
        for segment in segments
    ]
    transcript = {
        "language": info.language,
        "duration": info.duration,
        "segments": items,
    }
    transcript_path.write_text(
        json.dumps(transcript, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return transcript


def write_srt(
    transcript: dict[str, Any], clip: dict[str, Any], path: Path
) -> None:
    lines = []
    number = 1
    for item in transcript["segments"]:
        if item["end"] < clip["start"] or item["start"] > clip["end"]:
            continue
        start = max(0, item["start"] - clip["start"])
        end = min(
            clip["end"] - clip["start"],
            item["end"] - clip["start"],
        )
        lines.append(
            f"{number}\n{srt_time(start)} --> {srt_time(end)}\n"
            f"{item['text']}\n"
        )
        number += 1
    path.write_text("\n".join(lines), encoding="utf-8")


def srt_time(seconds: float) -> str:
    milliseconds = int(seconds * 1000)
    return (
        f"{milliseconds // 3600000:02d}:"
        f"{milliseconds // 60000 % 60:02d}:"
        f"{milliseconds // 1000 % 60:02d},{milliseconds % 1000:03d}"
    )


def make_clip(
    video: Path,
    clip: dict[str, Any],
    output: Path,
    subtitle_path: Path,
    hook: str,
) -> None:
    duration = clip["end"] - clip["start"]
    filter_graph = (
        "scale=1080:1920:force_original_aspect_ratio=decrease,"
        "pad=1080:1920:(ow-iw)/2:(oh-ih)/2:color=black,setsar=1"
    )
    if subtitle_path.exists():
        filter_graph += (
            f",subtitles={subtitle_path.as_posix().replace(':', '\\:')}"
        )
    if hook:
        title_path = output.with_suffix(".title.txt")
        title_path.write_text(hook, encoding="utf-8")
        escaped_title_path = (
            title_path.as_posix()
            .replace("\\", "\\\\")
            .replace(":", "\\:")
            .replace("'", "\\'")
        )
        filter_graph += (
            f",drawtext=font='DejaVu Sans':textfile='{escaped_title_path}':"
            "fontcolor=white:fontsize=56:line_spacing=8:"
            "x=(w-text_w)/2:y=70:box=1:boxcolor=black@0.65:boxborderw=18"
        )
    run(
        [
            executable("ffmpeg"),
            "-y",
            "-ss",
            str(clip["start"]),
            "-i",
            str(video),
            "-t",
            str(duration),
            "-vf",
            filter_graph,
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "23",
            "-c:a",
            "aac",
            "-b:a",
            "128k",
            "-movflags",
            "+faststart",
            str(output),
        ]
    )
