from collections.abc import Callable
from threading import Lock

from .base import InferenceModel
from .rf_detr import RFDetrNanoModel
from .YOLO import YoloModel

inference_models: dict[str, Callable[[], InferenceModel]] = {
    "yolo": YoloModel,
    "rf-detr-nano": RFDetrNanoModel,
}

_loaded_models: dict[str, InferenceModel] = {}
_load_lock = Lock()


def get_inference_model(name: str) -> InferenceModel:
    """Load a registered detector on demand and reuse it in this process."""
    with _load_lock:
        if name not in _loaded_models:
            _loaded_models[name] = inference_models[name]()
        return _loaded_models[name]
