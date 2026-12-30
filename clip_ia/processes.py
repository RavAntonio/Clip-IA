from __future__ import annotations

import logging
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any


LOGGER = logging.getLogger("clip_pipeline")


def executable(name: str) -> str:
    path = shutil.which(name)
    if path:
        return path
    virtualenv_path = Path(sys.executable).parent / name
    if virtualenv_path.is_file() and os.access(virtualenv_path, os.X_OK):
        return str(virtualenv_path)
    raise RuntimeError(f"Dépendance manquante: {name}. Voir README.md.")


def run(command: list[str], *, capture: bool = False) -> str:
    LOGGER.debug("$ %s", " ".join(command))
    result = subprocess.run(command, check=True, text=True, capture_output=capture)
    return result.stdout if capture else ""


def require_binary(name: str) -> None:
    executable(name)
