from django.urls import path

from .views import ImageDetectionView, ImageListCreateView, InferenceModelListView

urlpatterns = [
    path("images/", ImageListCreateView.as_view(), name="image-list"),
    path("models/", InferenceModelListView.as_view(), name="model-list"),
    path(
        "images/<int:image_id>/detections/<slug:model>/",
        ImageDetectionView.as_view(),
        name="image-detection",
    ),
]
