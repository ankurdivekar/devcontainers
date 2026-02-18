"""
Download RF-DETR model weights to the runtime cache location.

Usage:
    uv run python scripts/download_weights.py
    MODEL_WEIGHTS_DIR=/tmp/model-weights uv run python scripts/download_weights.py
"""

from app.services.model_weights import ensure_weights_downloaded

weights_path = ensure_weights_downloaded()
print(f"Weights available at {weights_path}")
