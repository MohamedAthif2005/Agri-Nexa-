# AgriNexa — AI Crop Disease Detection

A crop-leaf screening feature with a FastAPI inference API and React/Tailwind web UI. The interface supports English and Tamil, including prediction labels and available disease guidance. By default, the API downloads and runs a published MobileNetV2 checkpoint already fine-tuned on PlantVillage; you do **not** need to run the local training script to try detection. The first API prediction downloads the checkpoint once into `backend/models/huggingface-cache` on E:. Later starts reuse that cache. If locally trained Keras artifacts exist, the API prefers those instead.

## Requirements

- Python 3.11 or later
- Node.js 20+
- Internet access the first time the API loads its pretrained checkpoint
- The PlantVillage source folder is `PlantVillage/` at the workspace root. Its `data.zip` is the original archive; the ready-to-train color images are already extracted at `backend/data/plantvillage` (38 class folders, 54,305 images). They are only needed if you choose to train your own model.

## Run the API (no training required)

From `backend`, create and activate an environment, install inference dependencies, and start the API:

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements-dev.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

The model weights are downloaded from [`neghani/plantvillage-mobilenetv2`](https://huggingface.co/neghani/plantvillage-mobilenetv2) on first inference. Its model card reports 99.17% accuracy on a held-out PlantVillage test split, but only 16% top-1 accuracy on a small 25-image real-world set. PlantVillage photos are controlled lab images, so real farm-photo performance can be substantially lower. Treat results as screening, not diagnosis. The checkpoint is Apache-2.0 licensed.

## Optional: train a local model

Training is optional and can take a long time. It is only needed to create a customized checkpoint; it is **not** part of normal setup. From `backend`, set up the small TensorFlow-only training environment and run a quick smoke test that keeps all dataset files but samples at most 3 images per class (2 training + 1 validation), runs one classifier-head epoch, and skips fine-tuning:

```powershell
py -3.11 -m venv .venv-quick
.\.venv-quick\Scripts\Activate.ps1
pip install -r requirements-training.txt
python scripts\train_model.py --quick
```

It saves to `models/quick` so it will not replace a full local model. This tiny sample is only for confirming that the training pipeline works and is **not** suitable for reliable predictions. First-run ImageNet weight downloads, hardware, and TensorFlow startup mean runtime is hardware/network dependent; no command can guarantee a one-minute limit. Install TensorFlow training dependencies in a Python 3.11 environment first. For a full customized model, run:

```powershell
py -3.11 -m venv .venv-train
.\.venv-train\Scripts\Activate.ps1
pip install -r requirements-training.txt
python scripts\train_model.py --output-dir models\full --epochs 8 --fine-tune-epochs 8
```

The training script defaults to `backend/data/plantvillage`; pass `--data-dir` only if your class folders are stored somewhere else.

The training script saves `plant_disease_mobilenetv2.keras` and `class_names.json` in the selected output folder. To use local artifacts, set `DISEASE_MODEL_PATH` and `DISEASE_CLASSES_PATH` to those exact files. Otherwise the API continues to use the published checkpoint. Model artifacts and downloaded weights are excluded from source control.

The API is available at `http://localhost:8000`; interactive docs are at `http://localhost:8000/docs`.

## Run the web app

In a second terminal, from the workspace root:

```powershell
cd frontend
npm install
Copy-Item .env.example .env
npm run dev
```

Open the Vite URL shown in the terminal (normally `http://localhost:5173`). Set `VITE_API_BASE_URL` in `frontend/.env` if the API is hosted elsewhere. Configure `CORS_ORIGINS` in the backend environment to include the frontend origin.

## Test

With backend dependencies installed, from `backend`:

```powershell
python -m pytest
```

The API tests cover health status and invalid/empty uploads. Upload representative healthy and diseased leaf samples through the UI or `/docs` to verify inference. The first valid request requires internet access to fetch the pretrained model if it is not cached yet.

## Response shape

`POST /api/disease/detect` accepts multipart field `file` (JPEG, PNG, WebP; max 10 MB) and returns `predicted_disease`, `crop_name`, `confidence_percentage`, `information`, and `recommended_actions`. Confidence is the winning softmax score, not a calibrated probability. This is an aid for screening, not a substitute for local expert diagnosis.
