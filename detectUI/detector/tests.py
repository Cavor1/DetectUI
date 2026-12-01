import io
import tempfile
from pathlib import Path
from unittest.mock import Mock, patch

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError
from django.test import TestCase, override_settings
from PIL import Image
from rest_framework.test import APIClient, APITestCase

from detector.models import UploadedImage, Detection
from detector.services import registry
from detector.services.base import InferenceResult

#test_image
def _pil_bytes(size=(16, 16), color=(255, 0, 0), fmt="PNG"):
    img = Image.new("RGB", size, color)
    buf = io.BytesIO()
    img.save(buf, format=fmt)
    buf.seek(0)
    return buf.getvalue()

class ModelTests(TestCase):
    def setUp(self):
        media = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(override_settings(MEDIA_ROOT=media))
        User = get_user_model()
        self.user = User.objects.create_user(username="u1", password="x")

    def _make_uploaded_image(self, name="test.png"):
        ui = UploadedImage.objects.create(user=self.user)
        ui.image.save(name, ContentFile(_pil_bytes()), save=True)
        return ui

    def test_image_saved_under_user_folder(self):
        ui = self._make_uploaded_image("cat.png")
        rel = ui.image.name  # e.g. "uploads/user_1/cat.png"
        self.assertTrue(rel.startswith(f"uploads/user_{self.user.id}/"))
        self.assertTrue(Path(settings.MEDIA_ROOT, rel).exists())

    def test_add_detections(self):
        ui = self._make_uploaded_image()
        det = Detection.objects.create(
            image=ui, inference_model="yolo", detections=[{"label": "cat", "confidence": 0.9, "bbox": None}]
        )
        self.assertEqual(ui.detections.count(), 1) #ui has one detection
        self.assertEqual(ui.detections.first().id, det.id) #it's the one created

    def test_unique_per_image_and_model(self):
        ui = self._make_uploaded_image()
        Detection.objects.create(image=ui, inference_model="yolo", detections=[])
        with self.assertRaises(IntegrityError):
            Detection.objects.create(image=ui, inference_model="yolo", detections=[])

    def test_detections_json_accepts_none_empty_and_items(self):
        ui = self._make_uploaded_image()
        d,_ = Detection.objects.update_or_create(image=ui, inference_model="yolo", 
                                                 defaults={"detections": None},
                                                 )
        self.assertIsNone(d.detections)
        d2,_ = Detection.objects.update_or_create(image=ui, inference_model="yolo", defaults={"detections":[]})
        self.assertEqual(d2.detections, [])
        payload = [{"label": "cat", "confidence": 0.91, "bbox": None}]
        d3,_ = Detection.objects.update_or_create(image=ui, inference_model="yolo",defaults= { "detections":payload })
        self.assertEqual(d3.detections, payload)

    def test_cascade_delete_uploadedimage_deletes_detections(self):
        ui = self._make_uploaded_image()
        det = Detection.objects.create(image=ui, inference_model="yolo", detections=[])
        self.assertEqual(Detection.objects.filter(image=ui).count(), 1)
        pk = det.pk
        ui.delete()
        self.assertEqual(Detection.objects.filter(pk=pk).count(), 0)


class DetectorAPITests(APITestCase):
    def setUp(self):
        self.media = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(override_settings(MEDIA_ROOT=self.media))

    def test_signup_upload_and_saved_detection(self):
        self.client = APIClient(enforce_csrf_checks=True)
        self.assertEqual(self.client.get("/api/images/").status_code, 403)
        response = self.client.post(
            "/api/signup/",
            {"username": "demo", "password": "A-demo-passphrase-2026"},
            format="json",
        )
        self.assertEqual(response.status_code, 201, response.data)
        self.assertNotIn("password", response.data)
        user = get_user_model().objects.get(username="demo")
        self.assertTrue(user.check_password("A-demo-passphrase-2026"))
        credentials = {"username": "demo", "password": "A-demo-passphrase-2026"}
        csrf = self.client.get("/api/csrf/").data["csrf_token"]
        self.assertEqual(
            self.client.post("/api/login/", credentials, format="json").status_code,
            403,
        )
        response = self.client.post(
            "/api/login/", credentials, format="json", HTTP_X_CSRFTOKEN=csrf
        )
        self.assertEqual(response.status_code, 200, response.data)
        self.assertIn(settings.SESSION_COOKIE_NAME, response.cookies)
        self.assertEqual(
            self.client.post("/api/images/", HTTP_X_CSRFTOKEN=csrf).status_code,
            403,
        )
        self.client.credentials(HTTP_X_CSRFTOKEN=response.data["csrf_token"])

        response = self.client.get("/api/models/")
        self.assertEqual(response.data, {"models": ["yolo", "rf-detr-nano"]})
        response = self.client.post(
            "/api/images/",
            {"image": SimpleUploadedFile("test.png", _pil_bytes(), "image/png")},
            format="multipart",
        )
        self.assertEqual(response.status_code, 201, response.data)
        image_id = response.data["id"]
        url = f"/api/images/{image_id}/detections/yolo/"
        self.assertEqual(self.client.get(url).status_code, 404)

        with override_settings(MODEL_WEIGHTS_DIR=self.media / "missing-weights"):
            with self.assertLogs("detector.views", level="ERROR"):
                self.assertEqual(self.client.post(url).status_code, 503)
        self.assertFalse(Detection.objects.exists())

        with patch("detector.views.get_inference_model") as get_model:
            detections = [
                {"label": "cat", "confidence": 0.90, "bbox": [1.0, 2.0, 12.0, 14.0]},
                {"label": "dog", "confidence": 0.75, "bbox": None},
            ]
            get_model.return_value.detect.return_value = InferenceResult(None, detections)
            self.assertEqual(self.client.post(url).status_code, 201)
        self.assertEqual(self.client.get(url).data["detections"], detections)
        self.assertEqual(Detection.objects.count(), 1)

        other_user = get_user_model().objects.create_user(username="other")
        self.assertEqual(self.client.post("/api/logout/").status_code, 204)
        self.assertEqual(self.client.get("/api/images/").status_code, 403)
        self.client.credentials()
        self.client.force_authenticate(other_user)
        self.assertEqual(self.client.get("/api/images/").data, [])
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.client.post(url).status_code, 404)


    def test_two_models_save_independent_results_and_reruns_update_only_yolo(self):
        user = get_user_model().objects.create_user(username="owner")
        self.client.force_authenticate(user)
        image = UploadedImage.objects.create(
            user=user, image=ContentFile(_pil_bytes(), name="test.png")
        )
        yolo_url = f"/api/images/{image.pk}/detections/yolo/"
        rf_detr_url = f"/api/images/{image.pk}/detections/rf-detr-nano/"
        first_result = [{"label": "cat", "confidence": 0.9, "bbox": None}]
        updated_result = [{"label": "dog", "confidence": 0.8, "bbox": None}]
        rf_detr_result = [{"label": "bird", "confidence": 0.7, "bbox": None}]

        yolo = Mock()
        yolo.detect.side_effect = [
            InferenceResult(None, first_result),
            InferenceResult(None, updated_result),
            RuntimeError("Inference failed"),
        ]
        rf_detr = Mock()
        rf_detr.detect.return_value = InferenceResult(None, rf_detr_result)
        fake_models = {"yolo": yolo, "rf-detr-nano": rf_detr}

        with patch("detector.views.get_inference_model", side_effect=fake_models.__getitem__):
            self.assertEqual(self.client.post(yolo_url).status_code, 201)
            self.assertEqual(self.client.get(yolo_url).data["detections"], first_result)
            self.assertEqual(self.client.post(rf_detr_url).status_code, 201)

            self.assertEqual(self.client.post(yolo_url).status_code, 200)
            self.assertEqual(self.client.get(yolo_url).data["detections"], updated_result)
            with self.assertLogs("detector.views", level="ERROR"):
                self.assertEqual(self.client.post(yolo_url).status_code, 500)

        self.assertEqual(self.client.get(yolo_url).data["detections"], updated_result)
        self.assertEqual(self.client.get(rf_detr_url).data["detections"], rf_detr_result)
        self.assertEqual(image.detections.count(), 2)

    def test_listing_models_is_lazy_and_lookup_reuses_the_detector(self):
        user = get_user_model().objects.create_user(username="reviewer")
        self.client.force_authenticate(user)
        factory = Mock()

        with (
            patch.dict(registry.inference_models, {"fake": factory}, clear=True),
            patch.dict(registry._loaded_models, clear=True),
        ):
            response = self.client.get("/api/models/")
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.data, {"models": ["fake"]})
            factory.assert_not_called()

            detector = registry.get_inference_model("fake")
            self.assertIs(detector, factory.return_value)
            self.assertIs(registry.get_inference_model("fake"), detector)
            factory.assert_called_once_with()
