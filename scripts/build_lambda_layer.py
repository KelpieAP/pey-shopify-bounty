#!/usr/bin/env python3
"""
Construye un AWS Lambda Layer liviano en backend/layer/python con segno (Python puro)
para que los códigos QR en <svg> se generen en AWS Lambda sin Docker ni servidores externos.
"""

import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LAYER_PYTHON = ROOT / "backend" / "layer" / "python"


def main() -> int:
    if LAYER_PYTHON.exists():
        shutil.rmtree(LAYER_PYTHON)
    LAYER_PYTHON.mkdir(parents=True, exist_ok=True)

    cmd = [
        sys.executable,
        "-m",
        "pip",
        "install",
        "--no-deps",
        "--upgrade",
        "--target",
        str(LAYER_PYTHON),
        "segno>=1.6.1",
    ]
    res = subprocess.run(cmd, check=False)
    if res.returncode != 0:
        return res.returncode

    for info_dir in LAYER_PYTHON.glob("*.dist-info"):
        shutil.rmtree(info_dir, ignore_errors=True)
    for cache_dir in LAYER_PYTHON.rglob("__pycache__"):
        shutil.rmtree(cache_dir, ignore_errors=True)

    print(f"Built Lambda Layer at: {LAYER_PYTHON}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
