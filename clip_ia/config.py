from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class Config:
    raw: dict[str, Any]
    root: Path

    @property
    def workdir(self) -> Path:
        return self.root / self.raw.get("workdir", "work")

    @property
    def outputdir(self) -> Path:
        return self.root / self.raw.get("outputdir", "output")

    @property
    def streamers(self) -> list[dict[str, Any]]:
        return self.raw.get("streamers", [])


def load_config(path: Path) -> Config:
    with path.open(encoding="utf-8") as handle:
        raw = json.load(handle)
    if not isinstance(raw, dict):
        raise ValueError("Le fichier de configuration doit contenir un objet JSON.")
    return Config(raw=raw, root=path.resolve().parent)


def validate_config(config: Config) -> None:
    if not config.streamers:
        raise ValueError("Aucun streamer configuré dans config.json.")
    for streamer in config.streamers:
        if not streamer.get("name") or not streamer.get("url"):
            raise ValueError("Chaque streamer doit avoir un nom et une URL.")
        if not streamer.get("authorized", False):
            raise ValueError(
                f"Autorisation manquante pour {streamer.get('name', 'streamer inconnu')}."
            )
    provider = config.raw.get("analysis", {}).get("provider", "heuristic")
    if provider not in {"heuristic", "ollama", "gemini"}:
        raise ValueError(f"Provider d'analyse inconnu: {provider}")
