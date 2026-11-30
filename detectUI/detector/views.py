import logging

from django.shortcuts import get_object_or_404
from drf_spectacular.utils import OpenApiResponse, extend_schema, extend_schema_view, inline_serializer
from PIL import Image
from rest_framework import generics, serializers, status
from rest_framework.exceptions import NotFound
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Detection, UploadedImage
from .serializers import DetectionSerializer, UploadedImageSerializer
from .services.registry import get_inference_model, inference_models
from .services.weights import MissingModelWeights

logger = logging.getLogger(__name__)


@extend_schema_view(
    post=extend_schema(request={"multipart/form-data": UploadedImageSerializer}),
)
class ImageListCreateView(generics.ListCreateAPIView):
    serializer_class = UploadedImageSerializer

    def get_queryset(self):
        return UploadedImage.objects.filter(user=self.request.user).order_by("-id")

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class InferenceModelListView(APIView):
    @extend_schema(
        responses=inline_serializer(
            name="InferenceModelList",
            fields={"models": serializers.ListField(child=serializers.CharField())},
        ),
    )
    def get(self, request):
        return Response({"models": list(inference_models)})


class ImageDetectionView(APIView):
    def get_image(self, request, image_id):
        return get_object_or_404(UploadedImage, pk=image_id, user=request.user)

    @extend_schema(
        responses={
            200: DetectionSerializer,
            404: OpenApiResponse(description="Image or saved detection not found."),
        },
    )
    def get(self, request, image_id, model):
        image = self.get_image(request, image_id)
        detection = get_object_or_404(Detection, image=image, inference_model=model)
        return Response(DetectionSerializer(detection).data)

    @extend_schema(
        request=None,
        responses={
            200: OpenApiResponse(DetectionSerializer, description="Saved detection replaced."),
            201: OpenApiResponse(DetectionSerializer, description="Detection created."),
            404: OpenApiResponse(description="Image or inference model not found."),
            500: OpenApiResponse(description="Inference failed."),
            503: OpenApiResponse(description="Model weights are missing from the server."),
        },
    )
    def post(self, request, image_id, model):
        image = self.get_image(request, image_id)
        if model not in inference_models:
            raise NotFound("Unknown inference model.")

        try:
            with image.image.open("rb") as source, Image.open(source) as uploaded_image:
                detector = get_inference_model(model)
                result = detector.detect(uploaded_image)
        except MissingModelWeights as exc:
            logger.error("%s", exc)
            return Response(
                {"detail": f"Weights for '{model}' are missing. See model setup in the README."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        except Exception:
            logger.exception("Inference failed for image %s using %s", image.pk, model)
            return Response(
                {"detail": "Image inference failed."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        detection, created = Detection.objects.update_or_create(
            image=image,
            inference_model=model,
            defaults={"detections": result.detections},
        )
        return Response(
            DetectionSerializer(detection).data,
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )
