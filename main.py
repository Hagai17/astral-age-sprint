"""Astral Age Sprint entrypoint: hand the finished sheet to the runner.

The artwork already lives next to this script as keyframes.jpg; the job
here is simply to place a byte-identical copy where the harness looks.
"""

import os
import shutil
from pathlib import Path


def deliver() -> Path:
    here = Path(__file__).resolve().parent
    target_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    target_dir.mkdir(parents=True, exist_ok=True)
    destination = target_dir / "entry.png"
    shutil.copyfile(here / "keyframes.jpg", destination)
    return destination


if __name__ == "__main__":
    print(deliver())
