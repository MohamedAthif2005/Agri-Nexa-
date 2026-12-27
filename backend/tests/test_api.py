from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_health_reports_model_artifacts() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert isinstance(response.json()["model_loaded"], bool)
    assert response.json()["model_source"]


def test_rejects_non_image_content_type() -> None:
    response = client.post(
        "/api/disease/detect",
        files={"file": ("notes.txt", b"not an image", "text/plain")},
    )
    assert response.status_code == 415


def test_rejects_invalid_image_payload() -> None:
    response = client.post(
        "/api/disease/detect",
        files={"file": ("leaf.jpg", b"not a real image", "image/jpeg")},
    )
    assert response.status_code == 400


def test_rejects_empty_upload() -> None:
    response = client.post(
        "/api/disease/detect",
        files={"file": ("empty.jpg", b"", "image/jpeg")},
    )
    assert response.status_code == 400


def test_rejects_upload_over_size_limit() -> None:
    response = client.post(
        "/api/disease/detect",
        files={"file": ("large.jpg", b"0" * (10 * 1024 * 1024 + 1), "image/jpeg")},
    )
    assert response.status_code == 413


def test_valid_image_reports_unavailable_model_errors(monkeypatch) -> None:
    from io import BytesIO

    from PIL import Image

    from app.services.disease_detector import ModelUnavailableError, detector

    def fail_to_load(_image):
        raise ModelUnavailableError("Test model unavailable")

    monkeypatch.setattr(detector, "predict", fail_to_load)
    image_data = BytesIO()
    Image.new("RGB", (32, 32), color="green").save(image_data, format="JPEG")
    response = client.post(
        "/api/disease/detect",
        files={"file": ("leaf.jpg", image_data.getvalue(), "image/jpeg")},
    )
    assert response.status_code == 503
    assert "Test model unavailable" in response.json()["detail"]
