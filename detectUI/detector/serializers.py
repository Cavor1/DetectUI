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


class DetectionItemSerializer(serializers.Serializer):
    label = serializers.CharField()
    confidence = serializers.FloatField()
    bbox = serializers.ListField(
        child=serializers.FloatField(),
        min_length=4,
        max_length=4,
        allow_null=True,
        help_text="Pixel coordinates [x_min, y_min, x_max, y_max] in the source image.",
    )


class DetectionSerializer(serializers.ModelSerializer):
    detections = DetectionItemSerializer(many=True, read_only=True)

    class Meta:
        model = Detection
        fields = ("image", "inference_model", "detections")
