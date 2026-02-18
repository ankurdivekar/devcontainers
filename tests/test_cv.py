from unittest.mock import MagicMock, patch

import numpy as np
from fastapi.testclient import TestClient
from PIL import Image

from app.main import app

client = TestClient(app)

# ---------------------------------------------------------------------------
# Shared fixture
# ---------------------------------------------------------------------------


def _make_detections(boxes, confidences, class_ids):
    """Build a minimal supervision-style Detections mock."""
    det = MagicMock()
    det.xyxy = np.array(boxes, dtype=float)
    det.confidence = np.array(confidences, dtype=float)
    det.class_id = np.array(class_ids, dtype=int)
    det.mask = None
    det.__len__ = lambda self: len(class_ids)
    return det


# ---------------------------------------------------------------------------
# predict_from_url unit tests
# ---------------------------------------------------------------------------


@patch("app.services.cv_inference.model")
@patch("app.services.cv_inference.requests.get")
def test_predict_from_url_returns_expected_structure(mock_get, mock_model):
    mock_get.return_value.raw = MagicMock()
    mock_model.predict.return_value = _make_detections(
        boxes=[[10.0, 20.0, 100.0, 200.0]],
        confidences=[0.92],
        class_ids=[18],  # "dog" in COCO
    )

    with patch("app.services.cv_inference.Image.open", return_value=MagicMock()):
        from app.services.cv_inference import predict_from_url

        results = predict_from_url("https://media.roboflow.com/dog.jpg", threshold=0.5)

    assert len(results) == 1
    det = results[0]
    assert det["bbox"] == [10.0, 20.0, 100.0, 200.0]
    assert det["class_id"] == 18
    assert det["label"] == "dog"
    assert det["confidence"] == 0.92


@patch("app.services.cv_inference.model")
@patch("app.services.cv_inference.requests.get")
def test_predict_from_url_returns_empty_for_no_detections(mock_get, mock_model):
    mock_get.return_value.raw = MagicMock()
    mock_model.predict.return_value = _make_detections([], [], [])

    with patch("app.services.cv_inference.Image.open", return_value=MagicMock()):
        from app.services.cv_inference import predict_from_url

        results = predict_from_url("https://media.roboflow.com/dog.jpg", threshold=0.9)

    assert results == []


@patch("app.services.cv_inference.model")
@patch("app.services.cv_inference.requests.get")
def test_predict_from_url_passes_threshold_to_model(mock_get, mock_model):
    mock_get.return_value.raw = MagicMock()
    mock_model.predict.return_value = _make_detections([], [], [])

    with patch("app.services.cv_inference.Image.open", return_value=MagicMock()):
        from app.services.cv_inference import predict_from_url

        predict_from_url("https://media.roboflow.com/dog.jpg", threshold=0.75)

    _, call_kwargs = mock_model.predict.call_args
    assert call_kwargs["threshold"] == 0.75


@patch("app.services.cv_inference.model")
@patch("app.services.cv_inference.requests.get")
def test_predict_from_url_multiple_detections(mock_get, mock_model):
    mock_get.return_value.raw = MagicMock()
    mock_model.predict.return_value = _make_detections(
        boxes=[[0, 0, 50, 50], [60, 60, 120, 120]],
        confidences=[0.88, 0.76],
        class_ids=[1, 3],  # "person", "car"
    )

    with patch("app.services.cv_inference.Image.open", return_value=MagicMock()):
        from app.services.cv_inference import predict_from_url

        results = predict_from_url("https://media.roboflow.com/dog.jpg")

    assert len(results) == 2
    assert results[0]["label"] == "person"
    assert results[1]["label"] == "car"


# ---------------------------------------------------------------------------
# POST /cv/detect endpoint tests
# ---------------------------------------------------------------------------


@patch("app.api.routers.cv_router.predict_from_url")
def test_detect_endpoint_returns_detections(mock_predict):
    mock_predict.return_value = [
        {
            "bbox": [10.0, 20.0, 100.0, 200.0],
            "class_id": 16,
            "label": "dog",
            "confidence": 0.92,
        }
    ]

    response = client.post(
        "/cv/detect", json={"image_url": "https://media.roboflow.com/dog.jpg"}
    )

    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 1
    assert body["detections"][0]["label"] == "dog"


@patch("app.api.routers.cv_router.predict_from_url")
def test_detect_endpoint_forwards_threshold(mock_predict):
    mock_predict.return_value = []

    client.post(
        "/cv/detect",
        json={"image_url": "https://media.roboflow.com/dog.jpg", "threshold": 0.8},
    )

    mock_predict.assert_called_once_with("https://media.roboflow.com/dog.jpg", 0.8)


@patch("app.api.routers.cv_router.predict_from_url")
def test_detect_endpoint_default_threshold(mock_predict):
    mock_predict.return_value = []

    client.post("/cv/detect", json={"image_url": "https://media.roboflow.com/dog.jpg"})

    mock_predict.assert_called_once_with("https://media.roboflow.com/dog.jpg", 0.5)


@patch("app.api.routers.cv_router.predict_from_url")
def test_detect_endpoint_empty_detections(mock_predict):
    mock_predict.return_value = []

    response = client.post(
        "/cv/detect", json={"image_url": "https://media.roboflow.com/dog.jpg"}
    )

    assert response.status_code == 200
    assert response.json() == {"detections": [], "count": 0}


def test_detect_endpoint_rejects_invalid_url():
    response = client.post("/cv/detect", json={"image_url": "not-a-url"})
    assert response.status_code == 422


def test_detect_endpoint_rejects_missing_url():
    response = client.post("/cv/detect", json={})
    assert response.status_code == 422


# ---------------------------------------------------------------------------
# predict_from_image unit tests
# ---------------------------------------------------------------------------


@patch("app.services.cv_inference.model")
def test_predict_from_image_returns_expected_structure(mock_model):
    mock_model.predict.return_value = _make_detections(
        boxes=[[10.0, 20.0, 100.0, 200.0]],
        confidences=[0.85],
        class_ids=[18],  # "dog"
    )

    from app.services.cv_inference import predict_from_image

    results = predict_from_image(MagicMock(), threshold=0.5)

    assert len(results) == 1
    assert results[0]["label"] == "dog"
    assert results[0]["confidence"] == 0.85


@patch("app.services.cv_inference.model")
def test_predict_from_image_passes_threshold(mock_model):
    mock_model.predict.return_value = _make_detections([], [], [])

    from app.services.cv_inference import predict_from_image

    predict_from_image(MagicMock(), threshold=0.9)

    _, call_kwargs = mock_model.predict.call_args
    assert call_kwargs["threshold"] == 0.9


# ---------------------------------------------------------------------------
# POST /cv/detect/upload endpoint tests
# ---------------------------------------------------------------------------


def _minimal_png() -> bytes:
    """Return a 1x1 white PNG as bytes, no external files needed."""
    import io

    img = Image.new("RGB", (1, 1), color=(255, 255, 255))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


@patch("app.api.routers.cv_router.predict_from_image")
def test_detect_upload_returns_detections(mock_predict):
    mock_predict.return_value = [
        {
            "bbox": [0.0, 0.0, 50.0, 50.0],
            "class_id": 18,
            "label": "dog",
            "confidence": 0.91,
        }
    ]

    response = client.post(
        "/cv/detect/upload",
        files={"file": ("dog.png", _minimal_png(), "image/png")},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 1
    assert body["detections"][0]["label"] == "dog"


@patch("app.api.routers.cv_router.predict_from_image")
def test_detect_upload_forwards_threshold(mock_predict):
    mock_predict.return_value = []

    client.post(
        "/cv/detect/upload",
        files={"file": ("img.png", _minimal_png(), "image/png")},
        data={"threshold": "0.8"},
    )

    assert mock_predict.call_args[0][1] == 0.8


@patch("app.api.routers.cv_router.predict_from_image")
def test_detect_upload_default_threshold(mock_predict):
    mock_predict.return_value = []

    client.post(
        "/cv/detect/upload",
        files={"file": ("img.png", _minimal_png(), "image/png")},
    )

    assert mock_predict.call_args[0][1] == 0.5


@patch("app.api.routers.cv_router.predict_from_image")
def test_detect_upload_empty_detections(mock_predict):
    mock_predict.return_value = []

    response = client.post(
        "/cv/detect/upload",
        files={"file": ("img.png", _minimal_png(), "image/png")},
    )

    assert response.status_code == 200
    assert response.json() == {"detections": [], "count": 0}


def test_detect_upload_rejects_missing_file():
    response = client.post("/cv/detect/upload")
    assert response.status_code == 422
