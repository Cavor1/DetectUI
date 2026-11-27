from dataclasses import dataclass
from PIL import Image
@dataclass
class InferenceResult():
    annotated_image : Image.Image | None
    labels : list[list[str]]

class InferenceModel():
    name : str
    def detect(self,image) -> InferenceResult:
        raise NotImplementedError

