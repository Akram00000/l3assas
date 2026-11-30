import os
import sys

import cv2
import numpy as np
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


@pytest.fixture(scope="module")
def client():
    import server
    server.app.config["TESTING"] = True
    with server.app.test_client() as c:
        yield c


def test_status_reports_models(client):
    import server
    assert server.SENSORS_OK and server.VISION_OK  # all four ONNX models load
    assert client.get("/status").status_code == 200


def test_sensor_pipeline_scales_with_danger(client):
    calm = client.post("/predict", json={"mq2": 120, "mq6": 90, "temperature": 18, "rh": 70, "wind": 5,
                                         "rain": 2, "month_num": 3}).get_json()
    hot = client.post("/predict", json={"mq2": 900, "mq6": 700, "temperature": 42, "rh": 12, "wind": 45,
                                        "rain": 0, "month_num": 8}).get_json()
    assert calm["success"] and hot["success"]
    order = {"SAFE": 0, "WARNING": 1, "ALERT": 1, "FIRE": 2, "DANGER": 2}
    assert order.get(hot["alert"], 1) >= order.get(calm["alert"], 0)
    assert hot["fire_risk_prob"] >= calm["fire_risk_prob"] and hot["alert"] == "FIRE" and calm["alert"] == "SAFE"
    assert hot["model_mode"] == "onnx"


def test_frame_endpoint_runs_both_detectors(client):
    img = np.full((360, 640, 3), 40, np.uint8)
    cv2.rectangle(img, (200, 120), (420, 300), (0, 120, 255), -1)
    ok, jpg = cv2.imencode(".jpg", img)
    r = client.post("/camera/frame", data={"image": (bytes_io(jpg.tobytes()), "frame.jpg")},
                    content_type="multipart/form-data")
    d = r.get_json()
    assert r.status_code == 200 and d["ok"], d
    assert set(d) >= {"fire", "intruder", "vision_alert", "image"} and d["image"].startswith("data:image/jpeg")


def test_frame_endpoint_rejects_non_images(client):
    assert client.post("/camera/frame", data=b"not an image").status_code == 400


def bytes_io(b):
    import io
    return io.BytesIO(b)
