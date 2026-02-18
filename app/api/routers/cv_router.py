import io

from fastapi import APIRouter, File, Form, UploadFile
from PIL import Image
from pydantic import BaseModel, Field, HttpUrl

from app.services.cv_inference import predict_from_image, predict_from_url

router = APIRouter(prefix="/cv", tags=["computer-vision"])


class DetectRequest(BaseModel):
    image_url: HttpUrl = Field(examples=["https://media.roboflow.com/dog.jpg"])
    threshold: float = Field(default=0.5, examples=[0.5])


@router.get("/ping")
async def cv_ping():
    return {"message": "CV router is available"}


@router.post("/detect")
async def detect(request: DetectRequest):
    detections = predict_from_url(str(request.image_url), request.threshold)
    return {"detections": detections, "count": len(detections)}


@router.post("/detect/upload")
async def detect_upload(
    file: UploadFile = File(...),
    threshold: float = Form(default=0.5),
):
    image = Image.open(io.BytesIO(await file.read()))
    detections = predict_from_image(image, threshold)
    return {"detections": detections, "count": len(detections)}
