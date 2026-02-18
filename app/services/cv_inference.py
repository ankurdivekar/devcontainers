import requests
from PIL import Image
from rfdetr import RFDETRMedium
from rfdetr.util.coco_classes import COCO_CLASSES

from app.services.model_weights import ensure_weights_downloaded

model = None


def _get_model() -> RFDETRMedium:
    global model

    if model is None:
        weights_path = ensure_weights_downloaded()
        model = RFDETRMedium(pretrain_weights=str(weights_path))

    return model


def warmup_model() -> None:
    _get_model()


def _detections_to_list(detections) -> list[dict]:
    return [
        {
            "bbox": det[0].tolist(),  # [x1, y1, x2, y2]
            "class_id": int(det[3]),
            "label": COCO_CLASSES[int(det[3])],
            "confidence": round(float(det[2]), 4),
        }
        for det in zip(
            detections.xyxy,
            detections.mask
            if detections.mask is not None
            else [None] * len(detections),
            detections.confidence,
            detections.class_id,
        )
    ]


def predict_from_url(image_url: str, threshold: float = 0.5) -> list[dict]:
    image = Image.open(requests.get(image_url, stream=True, timeout=10).raw)
    return _detections_to_list(_get_model().predict(image, threshold=threshold))


def predict_from_image(image: Image.Image, threshold: float = 0.5) -> list[dict]:
    return _detections_to_list(_get_model().predict(image, threshold=threshold))
