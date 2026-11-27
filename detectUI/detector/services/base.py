from dataclasses import dataclass
from typing import TypedDict

from PIL import Image


class DetectionItem(TypedDict):
    label: str
    confidence: float
    bbox: list[float] | None


@dataclass
class InferenceResult:
    annotated_image: Image.Image | None
    detections: list[DetectionItem]


class InferenceModel:
    name: str

    def detect(self, image: Image.Image) -> InferenceResult:
        raise NotImplementedError
