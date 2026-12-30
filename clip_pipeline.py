#!/usr/bin/env python3
"""Compatibility entry point for the Clip IA package."""

from clip_ia.analysis import analyse, heuristic_candidates
from clip_ia.cli import main
from clip_ia.config import Config, load_config, validate_config
from clip_ia.media import download_vod, make_clip, transcribe, write_srt
from clip_ia.pipeline import process
from clip_ia.processes import executable, require_binary, run
from clip_ia.utils import format_timestamp, parse_timestamp, transcript_text
from clip_ia.youtube import buzz_title, clip_text, metadata, upload

__all__ = [
    "Config",
    "analyse",
    "buzz_title",
    "clip_text",
    "download_vod",
    "executable",
    "format_timestamp",
    "heuristic_candidates",
    "load_config",
    "make_clip",
    "metadata",
    "parse_timestamp",
    "process",
    "require_binary",
    "run",
    "transcribe",
    "transcript_text",
    "upload",
    "validate_config",
    "write_srt",
]


if __name__ == "__main__":
    raise SystemExit(main())
