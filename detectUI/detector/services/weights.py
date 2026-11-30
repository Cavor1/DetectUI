from pathlib import Path

from django.conf import settings


class MissingModelWeights(FileNotFoundError):
    pass


def model_weights_path(filename: str) -> Path:
    path = settings.MODEL_WEIGHTS_DIR / filename
    if not path.is_file():
        raise MissingModelWeights(f"Expected model weights at {path}")
    return path
