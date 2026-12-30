from __future__ import annotations

import pickle
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .config import Config
from .utils import format_timestamp


def clip_text(
    transcript: dict[str, Any], clip: dict[str, Any]
) -> str:
    parts = [
        item["text"].strip()
        for item in transcript.get("segments", [])
        if item["end"] >= clip["start"]
        and item["start"] <= clip["end"]
        and item["text"].strip()
    ]
    return " ".join(parts)


def buzz_title(
    clip: dict[str, Any],
    transcript: dict[str, Any],
    streamer: dict[str, Any],
) -> tuple[str, str]:
    name = streamer["name"]
    reason = clip.get("reason")
    if reason == "failure":
        return f"{name} rate complètement son action", ""
    if reason == "panic":
        return f"La réaction de {name} devient intense", ""
    if reason == "victory":
        return f"{name} réussit son action", ""
    if reason == "reaction":
        return f"La réaction de {name} face à ce moment", ""
    spoken = " ".join(clip_text(transcript, clip).split()[:8]).strip(" .,!?:;")
    if spoken:
        return f"{name} : {spoken}", ""
    return f"Extrait du live de {name}", ""


def metadata(
    clip: dict[str, Any],
    transcript: dict[str, Any],
    streamer: dict[str, Any],
    config: Config | None = None,
) -> dict[str, str]:
    streamer_tag = re.sub(r"[^A-Za-z0-9_]", "", streamer["name"])
    hashtags = ["#Shorts", "#Gaming", "#VOD"]
    if streamer_tag:
        hashtags.insert(0, f"#{streamer_tag}")
    title, hook = buzz_title(clip, transcript, streamer)
    description = (
        f"Moment marquant du live de {streamer['name']} "
        f"({format_timestamp(clip['start'])} - "
        f"{format_timestamp(clip['end'])}).\n\n"
        + " ".join(hashtags)
    )
    return {
        "title": title[:100],
        "hook": hook,
        "description": description,
        "tags": ",".join(
            tag.removeprefix("#") for tag in hashtags
        ),
    }


def upload(
    video: Path,
    data: dict[str, str],
    publish_at: datetime,
    config: Config,
) -> str:
    from google.auth.transport.requests import Request
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload

    scopes = ["https://www.googleapis.com/auth/youtube.upload"]
    token_path = config.root / "youtube_token.pickle"
    credentials = None
    if token_path.exists():
        with token_path.open("rb") as handle:
            credentials = pickle.load(handle)
    if not credentials or not credentials.valid:
        if credentials and credentials.expired and credentials.refresh_token:
            credentials.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(
                str(config.root / "client_secret.json"), scopes
            )
            credentials = flow.run_local_server(port=0)
        with token_path.open("wb") as handle:
            pickle.dump(credentials, handle)
    youtube = build("youtube", "v3", credentials=credentials)
    body = {
        "snippet": {
            "title": data["title"],
            "description": data["description"],
            "tags": data["tags"].split(","),
            "categoryId": "20",
        },
        "status": {
            "privacyStatus": "private",
            "publishAt": publish_at.astimezone(timezone.utc)
            .isoformat()
            .replace("+00:00", "Z"),
            "selfDeclaredMadeForKids": False,
        },
    }
    response = (
        youtube.videos()
        .insert(
            part="snippet,status",
            body=body,
            media_body=MediaFileUpload(
                str(video), chunksize=-1, resumable=True
            ),
        )
        .execute()
    )
    return response["id"]
