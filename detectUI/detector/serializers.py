from pathlib import PurePosixPath

from rest_framework import serializers

from .models import Detection, UploadedImage


class UploadedImageSerializer(serializers.ModelSerializer):
    image = serializers.ImageField(write_only=True)
    filename = serializers.SerializerMethodField()

    class Meta:
        model = UploadedImage
        fields = ("id", "image", "filename", "uploaded_at")
        read_only_fields = ("uploaded_at",)

    def get_filename(self, image) -> str:
        return PurePosixPath(image.image.name).name


class DetectionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Detection
        fields = ("image", "inference_model", "detections")
