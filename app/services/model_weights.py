import os
from contextlib import contextmanager
from pathlib import Path

from rfdetr import RFDETRMedium

WEIGHTS_FILENAME = "rf-detr-medium.pth"


def get_weights_dir() -> Path:
    configured_dir = os.getenv("MODEL_WEIGHTS_DIR")
    if configured_dir:
        return Path(configured_dir).expanduser()

    return Path.home() / ".cache" / "rfdetr"


def get_weights_path() -> Path:
    return get_weights_dir() / WEIGHTS_FILENAME


@contextmanager
def _within_dir(path: Path):
    current_working_dir = Path.cwd()
    os.chdir(path)
    try:
        yield
    finally:
        os.chdir(current_working_dir)


def ensure_weights_downloaded() -> Path:
    weights_dir = get_weights_dir()
    weights_path = weights_dir / WEIGHTS_FILENAME

    weights_dir.mkdir(parents=True, exist_ok=True)

    if weights_path.exists():
        return weights_path

    with _within_dir(weights_dir):
        RFDETRMedium()

    if not weights_path.exists():
        raise RuntimeError(
            f"Expected model weights at {weights_path} after download, but file was not found."
        )

    return weights_path
