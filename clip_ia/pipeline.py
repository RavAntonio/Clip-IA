from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from typing import Any

from .analysis import analyse
from .config import Config, validate_config
from .media import download_vod, make_clip, transcribe, write_srt
from .processes import require_binary
from .youtube import metadata, upload


LOGGER = logging.getLogger("clip_pipeline")


def process(
    config: Config, *, dry_run: bool = False
) -> list[dict[str, Any]]:
    validate_config(config)
    if dry_run:
        LOGGER.info(
            "Configuration valide: %d streamer(s), %d clip(s)/jour, analyse=%s",
            len(config.streamers),
            config.raw.get("daily_clips", 3),
            config.raw.get("analysis", {}).get("provider", "heuristic"),
        )
        return []
    for binary in ("yt-dlp", "ffmpeg"):
        require_binary(binary)
    config.workdir.mkdir(parents=True, exist_ok=True)
    config.outputdir.mkdir(parents=True, exist_ok=True)
    summary = []
    streamer = config.streamers[0]
    video = download_vod(streamer, config.workdir / streamer["name"])
    transcript_path = video.with_suffix(".json")
    transcript = transcribe(
        video,
        transcript_path,
        config.raw.get("whisper_model", "tiny"),
    )
    clips = analyse(transcript, config)
    requested_clips = int(config.raw.get("daily_clips", 3))
    if not clips:
        raise RuntimeError("Aucun moment intéressant trouvé dans la VOD.")
    if len(clips) < requested_clips:
        LOGGER.warning(
            "Seulement %d moment(s) trouvé(s) sur %d demandé(s): "
            "publication des moments disponibles.",
            len(clips),
            requested_clips,
        )
    now = datetime.now(timezone.utc)
    base_time = now.replace(hour=12, minute=0, second=0, microsecond=0)
    if base_time <= now:
        base_time += timedelta(days=1)
    for index, clip in enumerate(clips[:requested_clips], start=1):
        stem = (
            f"{streamer['name']}_"
            f"{datetime.now():%Y%m%d}_{index}"
        )
        subtitle_path = config.outputdir / f"{stem}.srt"
        output = config.outputdir / f"{stem}.mp4"
        write_srt(transcript, clip, subtitle_path)
        data = metadata(clip, transcript, streamer)
        make_clip(video, clip, output, subtitle_path, data["hook"])
        publish_at = base_time + timedelta(hours=(index - 1) * 4)
        video_id = upload(output, data, publish_at, config)
        summary.append(
            {
                "file": str(output),
                "title": data["title"],
                "duration": round(
                    clip["end"] - clip["start"], 1
                ),
                "status": "uploaded",
                "publish_at": publish_at.isoformat(),
                "video_id": video_id,
            }
        )
    return summary
