from __future__ import annotations

import io
import os

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from PIL import Image, UnidentifiedImageError
from pydantic import BaseModel

from app.data.disease_guidance import get_guidance
from app.services.disease_detector import ModelUnavailableError, detector


MAX_IMAGE_BYTES = 10 * 1024 * 1024
MAX_IMAGE_PIXELS = 20_000_000
ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}
Image.MAX_IMAGE_PIXELS = MAX_IMAGE_PIXELS

app = FastAPI(title="AgriNexa Crop Disease Detection", version="1.0.0")
origins = os.getenv(
    "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
).split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in origins if origin.strip()],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


class DiseaseDetectionResponse(BaseModel):
    predicted_disease: str
    crop_name: str
    confidence_percentage: float
    information: str
    recommended_actions: list[str]


def _decode_image(contents: bytes) -> Image.Image:
    try:
        with Image.open(io.BytesIO(contents)) as source:
            if source.format not in ALLOWED_FORMATS:
                raise HTTPException(status_code=415, detail="Upload a JPEG, PNG, or WebP image.")
            if source.width * source.height > MAX_IMAGE_PIXELS:
                raise HTTPException(status_code=413, detail="Image dimensions exceed the supported limit.")
            source.verify()
        with Image.open(io.BytesIO(contents)) as source:
            source.load()
            return source.convert("RGB")
    except HTTPException:
        raise
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError, Image.DecompressionBombWarning) as error:
        raise HTTPException(status_code=400, detail="The uploaded file is not a valid supported image.") from error


@app.get("/health")
def health() -> dict[str, str | bool]:
    return {
        "status": "ok",
        "model_loaded": detector.is_ready,
        "model_source": detector.source,
    }


@app.post("/api/disease/detect", response_model=DiseaseDetectionResponse)
async def detect_disease(file: UploadFile = File(...)) -> DiseaseDetectionResponse:
    if file.content_type not in {"image/jpeg", "image/png", "image/webp"}:
        raise HTTPException(status_code=415, detail="Upload a JPEG, PNG, or WebP image.")

    contents = await file.read(MAX_IMAGE_BYTES + 1)
    if not contents:
        raise HTTPException(status_code=400, detail="The uploaded image is empty.")
    if len(contents) > MAX_IMAGE_BYTES:
        raise HTTPException(status_code=413, detail="Image exceeds the 10 MB upload limit.")
    image = _decode_image(contents)

    try:
        class_name, confidence = await run_in_threadpool(detector.predict, image)
    except ModelUnavailableError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    except Exception as error:
        raise HTTPException(status_code=500, detail="Disease inference failed. Please try another image.") from error

    crop_name, _, disease_label = class_name.partition("___")
    if not disease_label:
        crop_name, disease_label = "Unknown crop", class_name
    crop_name = crop_name.replace("_", " ").strip().title()
    disease_name = disease_label.replace("_", " ").strip().title()
    guidance = get_guidance(class_name)
    return DiseaseDetectionResponse(
        predicted_disease=disease_name,
        crop_name=crop_name,
        confidence_percentage=round(confidence * 100, 2),
        information=guidance["information"],
        recommended_actions=guidance["recommended_actions"],
    )
