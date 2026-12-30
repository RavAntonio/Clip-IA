from __future__ import annotations

import json
import os
import re
import textwrap
from typing import Any

from .config import Config
from .processes import run
from .utils import transcript_text


def heuristic_candidates(
    transcript: dict[str, Any], count: int
) -> list[dict[str, Any]]:
    markers = {
        "reaction": re.compile(
            r"\b(wow|wtf|oh my god|what the|no way|incredible|incroyable)\b",
            re.I,
        ),
        "victory": re.compile(
            r"\b(clutch|let's go|win|winner|victory|gagne|victoire|réussi|reuss)\b",
            re.I,
        ),
        "failure": re.compile(
            r"\b(fail|lost|lose|perd|raté|rate|crash|casse|cassé|explose|explosion)\b",
            re.I,
        ),
        "panic": re.compile(
            r"\b(scream|shout|crie|cri|hurle|panique|peur|terrifié|terrifiant)\b",
            re.I,
        ),
    }
    scored = []
    segments = transcript.get("segments", [])
    for index, item in enumerate(segments):
        score = len(item["text"].split()) / 10
        marker_type = next(
            (
                kind
                for kind, pattern in markers.items()
                if pattern.search(item["text"])
            ),
            None,
        )
        if marker_type:
            scored.append((score + 4, index, item, marker_type))
    chosen: list[dict[str, Any]] = []
    for _, index, item, marker_type in sorted(scored, reverse=True):
        start = max(0, item["start"] - 2)
        end = min(
            float(transcript.get("duration") or item["end"] + 28),
            start + 30,
        )
        if all(abs(start - existing["start"]) > 45 for existing in chosen):
            chosen.append(
                {
                    "start": round(start, 2),
                    "end": round(end, 2),
                    "reason": marker_type,
                }
            )
        if len(chosen) == count:
            break
    return sorted(chosen, key=lambda candidate: candidate["start"])


def analyse(
    transcript: dict[str, Any], config: Config
) -> list[dict[str, Any]]:
    count = int(config.raw.get("daily_clips", 3))
    provider = config.raw.get("analysis", {}).get("provider", "heuristic")
    if provider == "heuristic":
        return heuristic_candidates(transcript, count)

    prompt = textwrap.dedent(
        f"""
        Tu sélectionnes {count} moments de stream pour des YouTube Shorts.
        Retourne uniquement un JSON: {{"clips":[{{"start": 12.0, "end": 48.0, "reason": "..."}}]}}.
        Contraintes: clips de 20 à 35 secondes, hook dans les 2 premières secondes,
        moments compréhensibles, pas de chevauchement et aucun temps mort inutile.
        Ne sélectionne aucun extrait simplement parce qu'une phrase contient
        "wait", "wow" ou "no". Si aucun vrai moment fort n'est identifiable,
        retourne {{"clips": []}}. La raison doit décrire l'événement réellement
        visible ou dit dans le transcript, sans inventer une fin spectaculaire.
        Transcript:
        {transcript_text(transcript)}
    """
    ).strip()
    if provider == "ollama":
        model = config.raw.get("analysis", {}).get("model", "qwen2.5:3b")
        output = run(["ollama", "run", model, prompt], capture=True)
    elif provider == "gemini":
        from google import genai

        client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
        output = client.models.generate_content(
            model=config.raw["analysis"].get("model", "gemini-2.0-flash"),
            contents=prompt,
        ).text
    else:
        raise ValueError(f"Provider d'analyse inconnu: {provider}")
    match = re.search(r"\{.*\}", output, re.DOTALL)
    if not match:
        raise ValueError("Le modèle n'a pas retourné le JSON attendu.")
    clips = json.loads(match.group(0))["clips"][:count]
    duration = float(transcript.get("duration") or 0)
    normalized = []
    for item in clips:
        start = max(0.0, float(item["start"]) - 2)
        end = min(float(item["end"]), start + 30)
        if end - start < 20:
            end = min(duration or start + 20, start + 20)
        normalized.append(
            {
                "start": round(start, 2),
                "end": round(end, 2),
                "reason": item.get("reason", ""),
            }
        )
    return normalized
