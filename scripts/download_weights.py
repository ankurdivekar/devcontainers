"""
Pre-download RF-DETR model weights to a deterministic directory.

Run this script once (e.g., at Docker image build time) so the weights are
baked into the image and never fetched at runtime.

Usage:
    MODEL_WEIGHTS_DIR=/app/weights uv run python scripts/download_weights.py
"""

import os
from pathlib import Path

weights_dir = Path(os.getenv("MODEL_WEIGHTS_DIR", "/app/weights"))
weights_file = weights_dir / "rf-detr-medium.pth"

weights_dir.mkdir(parents=True, exist_ok=True)

if weights_file.exists():
    print(f"Weights already present at {weights_file}, skipping download.")
else:
    print(f"Downloading RF-DETR Medium weights to {weights_dir} ...")
    # rfdetr resolves the weights path relative to CWD, so we change into the
    # target directory before initialising the model to control where the file
    # is saved.
    os.chdir(weights_dir)
    from rfdetr import RFDETRMedium  # noqa: E402 – import after chdir is intentional

    RFDETRMedium()
    print(f"Weights saved to {weights_file}")
