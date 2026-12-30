from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path

from .config import load_config
from .pipeline import process


LOGGER = logging.getLogger("clip_pipeline")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Pipeline quotidien VOD vers YouTube Shorts."
    )
    parser.add_argument(
        "--config", type=Path, default=Path("config.json")
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Vérifie la configuration sans téléchargement ni upload",
    )
    parser.add_argument("--verbose", action="store_true")
    return parser


def main() -> int:
    args = build_parser().parse_args()
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(levelname)s %(message)s",
    )
    try:
        summary = process(load_config(args.config), dry_run=args.dry_run)
        print(json.dumps({"clips": summary}, ensure_ascii=False, indent=2))
        return 0
    except Exception as error:
        LOGGER.error("Échec: %s", error)
        return 1
