from PIL import Image

from .base import DetectionItem, InferenceModel, InferenceResult


class RFDetrNanoModel(InferenceModel):
    name = "rf-detr-nano"

    def __init__(self):
        from rfdetr import RFDETRNano

        self.model = RFDETRNano()

    def detect(self, image: Image.Image) -> InferenceResult:
        prediction = self.model.predict(
            image.convert("RGB"), threshold=0.5, include_source_image=False
        )
        detections: list[DetectionItem] = [
            {"label": str(label), "confidence": float(confidence), "bbox": box.tolist()}
            for label, confidence, box in zip(
                prediction.data["class_name"],
                prediction.confidence,
                prediction.xyxy,
                strict=True,
            )
        ]
        return InferenceResult(annotated_image=None, detections=detections)
