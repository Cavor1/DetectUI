# DetectUI

## Description

DetectUI is an object detection API built with Python and Django REST Framework.
Users can sign in, upload an image, and run YOLOv8 Nano and RF-DETR Nano on the
same image. The API saves each model's results separately, so users can compare
labels, confidence scores, and bounding boxes without rerunning either model.

The backend loads each model on first use. GitHub Actions runs the Django test
suite in Docker against PostgreSQL.

## Quick Start

### Requirements

- git
- uv
- wget

### 1. Clone the repository

```bash
git clone https://github.com/Cavor1/DetectUI.git
cd DetectUI
```

### 2. Install dependencies

```bash
uv sync
```

### 3. Download model weights

Create the model weights directory:

```bash
mkdir -p model_weights
```

Download the checkpoints for the detectors you want to use.

#### YOLOv8 Nano

```bash
wget -O model_weights/yolov8n.pt \
  https://github.com/ultralytics/assets/releases/download/v8.4.0/yolov8n.pt
```

#### RF-DETR Nano

```bash
wget -O model_weights/rf-detr-nano.pth \
  https://repo.roboflow.com/rfdetr/nano_coco/checkpoint_best_regular.pth
```

### 4. Apply database migrations

```bash
uv run python detectUI/manage.py migrate
```

### 5. Run the development server

```bash
uv run python detectUI/manage.py runserver
```

You can view docs with Open Swagger UI at http://localhost:8000/api/docs/.

### 6. Access from another device (optional)

Add your machine's local IP address to `ALLOWED_HOSTS`
and run the server on `0.0.0.0:8000`.

Example for `192.168.1.100`:

```bash
ALLOWED_HOSTS=localhost,127.0.0.1,192.168.1.100 \
  uv run python detectUI/manage.py runserver 0.0.0.0:8000
```

# Tests
```
uv run python detectUI/manage.py test detector accounts
```
