from __future__ import annotations

import json
import os
import threading
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image


BACKEND_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_MODEL_PATH = BACKEND_ROOT / "models" / "plant_disease_mobilenetv2.keras"
DEFAULT_CLASSES_PATH = BACKEND_ROOT / "models" / "class_names.json"
DEFAULT_HF_MODEL_ID = "neghani/plantvillage-mobilenetv2"
DEFAULT_HF_REVISION = "v1.0"
DEFAULT_HF_CACHE = BACKEND_ROOT / "models" / "huggingface-cache"


class ModelUnavailableError(RuntimeError):
    """Raised when trained model artifacts are not available or invalid."""


class DiseaseDetector:
    """Lazy-loading MobileNetV2 inference service backed by trained artifacts."""

    def __init__(self, model_path: Path | None = None, classes_path: Path | None = None) -> None:
        self.model_path = Path(os.getenv("DISEASE_MODEL_PATH", model_path or DEFAULT_MODEL_PATH))
        self.classes_path = Path(os.getenv("DISEASE_CLASSES_PATH", classes_path or DEFAULT_CLASSES_PATH))
        self._model: Any = None
        self._processor: Any = None
        self._class_names: list[str] | None = None
        self._backend: str | None = None
        self._load_lock = threading.Lock()

    @property
    def is_ready(self) -> bool:
        return self._model is not None and self._class_names is not None

    @property
    def source(self) -> str:
        if self.model_path.is_file() and self.classes_path.is_file():
            return "local Keras model"
        if self._backend == "keras":
            return "local Keras model"
        return os.getenv("DISEASE_HF_MODEL_ID", DEFAULT_HF_MODEL_ID)

    def _load(self) -> tuple[Any, Any, list[str], str]:
        if self._model is not None and self._class_names is not None:
            return self._model, self._processor, self._class_names, self._backend or "huggingface"

        with self._load_lock:
            if self._model is not None and self._class_names is not None:
                return self._model, self._processor, self._class_names, self._backend or "huggingface"

            try:
                # Prefer user-trained artifacts if present; no training is performed here.
                if self.model_path.is_file() and self.classes_path.is_file():
                    import tensorflow as tf

                    with self.classes_path.open("r", encoding="utf-8") as classes_file:
                        class_names = json.load(classes_file)
                    if not isinstance(class_names, list) or not class_names or not all(
                        isinstance(name, str) for name in class_names
                    ):
                        raise ValueError("class_names.json must contain a non-empty list of labels")
                    model = tf.keras.models.load_model(self.model_path, compile=False)
                    if int(model.output_shape[-1]) != len(class_names):
                        raise ValueError("Model output count does not match class_names.json")
                    self._model = model
                    self._class_names = class_names
                    self._backend = "keras"
                else:
                    self._load_huggingface_model()
            except Exception as error:
                raise ModelUnavailableError(
                    "Could not load the disease model. Check the model download/network and installed backend dependencies."
                ) from error

        return self._model, self._processor, self._class_names, self._backend or "huggingface"

    def _load_huggingface_model(self) -> None:
        # Keep downloaded weights and Transformers caches on the E: workspace drive.
        cache_dir = Path(os.getenv("HF_HOME", DEFAULT_HF_CACHE))
        cache_dir.mkdir(parents=True, exist_ok=True)
        os.environ["HF_HOME"] = str(cache_dir)

        from transformers import AutoImageProcessor, AutoModelForImageClassification

        model_id = os.getenv("DISEASE_HF_MODEL_ID", DEFAULT_HF_MODEL_ID)
        revision = os.getenv("DISEASE_HF_REVISION", DEFAULT_HF_REVISION)
        processor = AutoImageProcessor.from_pretrained(
            model_id, revision=revision, cache_dir=cache_dir
        )
        model = AutoModelForImageClassification.from_pretrained(
            model_id, revision=revision, cache_dir=cache_dir
        )
        model.eval()
        class_names = [
            model.config.id2label[index]
            for index in range(model.config.num_labels)
        ]
        if not class_names or any(not isinstance(name, str) for name in class_names):
            raise ValueError("The downloaded model does not contain valid class labels")
        self._model = model
        self._processor = processor
        self._class_names = class_names
        self._backend = "huggingface"

    def predict(self, image: Image.Image) -> tuple[str, float]:
        model, processor, class_names, backend = self._load()
        if backend == "keras":
            input_shape = model.input_shape
            height, width = int(input_shape[1]), int(input_shape[2])
            resized = image.convert("RGB").resize((width, height), Image.Resampling.BILINEAR)
            batch = np.expand_dims(np.asarray(resized, dtype=np.float32), axis=0)
            probabilities = np.asarray(model(batch, training=False))[0]
        else:
            import torch

            inputs = processor(images=image.convert("RGB"), return_tensors="pt")
            with torch.inference_mode():
                logits = model(**inputs).logits[0]
                probabilities = torch.softmax(logits, dim=-1).cpu().numpy()
        if probabilities.ndim != 1 or len(probabilities) != len(class_names):
            raise ValueError("Model returned an unexpected prediction shape")
        if not np.all(np.isfinite(probabilities)):
            raise ValueError("Model returned non-finite predictions")
        index = int(np.argmax(probabilities))
        confidence = float(np.clip(probabilities[index], 0.0, 1.0))
        return class_names[index], confidence


# The service loads the actual trained artifacts on its first inference request.
detector = DiseaseDetector()
