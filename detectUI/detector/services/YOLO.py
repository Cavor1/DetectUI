from PIL import Image

from .base import DetectionItem, InferenceModel, InferenceResult
from .weights import model_weights_path


class YoloModel(InferenceModel):
    name = "yolo"

    def __init__(self):
        weights = model_weights_path("yolov8n.pt")
        from ultralytics import YOLO

        self.model = YOLO(str(weights))

    def detect(self, image: Image.Image, conf: float = 0.25) -> InferenceResult:
        results = self.model.predict(source=image, verbose=False, conf=conf)
        detections: list[DetectionItem] = []
        boxes = results[0].boxes

        if boxes is not None:
            for box in boxes:
                class_id = int(box.cls[0])
                detections.append(
                    {
                        "label": self.model.names[class_id],
                        "confidence": float(box.conf[0]),
                        "bbox": box.xyxy[0].tolist(),
                    }
                )

        return InferenceResult(annotated_image=None, detections=detections)
