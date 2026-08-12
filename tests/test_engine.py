import pytest
import cv2
import numpy as np
from pathlib import Path
from sketch_engine import SketchEngine, SketchConfig

@pytest.fixture
def sample_image(tmp_path):
    img = np.ones((32, 32, 3), dtype=np.uint8) * 255
    img[8:24, 8:24] = 0
    img[10:22, 10:22] = 255
    path = tmp_path / "test_square.png"
    cv2.imwrite(str(path), img)
    return str(path)

def test_generate_animation_creates_video(sample_image, tmp_path):
    output = tmp_path / "output.avi"
    config = SketchConfig(grid_size=4, draw_speed=10)
    engine = SketchEngine(sample_image, config)
    engine.generate_animation(str(output))

    assert output.exists()
    cap = cv2.VideoCapture(str(output))
    assert cap.isOpened()
    frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    cap.release()
    assert frame_count > 0