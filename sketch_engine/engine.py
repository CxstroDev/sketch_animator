import cv2
import math
import time
import numpy as np
from pathlib import Path
from .config import SketchConfig

class SketchEngine:
    def __init__(self, image_path: str, config: SketchConfig = None):
        self.image_path = Path(image_path)
        if not self.image_path.exists():
            raise FileNotFoundError(f"No se encontró la imagen: {image_path}")
        self.config = config or SketchConfig()
        self.original_image = self._imread_unicode(str(self.image_path))
        if self.original_image is None:
            raise ValueError(f"No se pudo leer la imagen en {image_path}")

    @staticmethod
    def _imread_unicode(path: str) -> np.ndarray:
        with open(path, 'rb') as f:
            data = np.frombuffer(f.read(), dtype=np.uint8)
        return cv2.imdecode(data, cv2.IMREAD_COLOR)

    def generate_animation(self, output_path: str) -> None:
        """Método original sin callback, para compatibilidad."""
        self.generate_animation_with_callback(output_path, frame_callback=None, delay=0.0)

    def generate_animation_with_callback(self, output_path: str, frame_callback=None, delay=0.0) -> None:
        edges = self._get_edges()
        if len(edges) == 0:
            raise ValueError("La imagen no contiene bordes detectables.")
        points = self._order_points(edges)
        self._save_video_from_generator(points, output_path, frame_callback, delay)

    def _get_edges(self) -> np.ndarray:
        gray = cv2.cvtColor(self.original_image, cv2.COLOR_BGR2GRAY)
        edges = cv2.Canny(gray, 50, 150)
        points = np.column_stack(np.where(edges > 0))
        if len(points) == 0:
            _, binary = cv2.threshold(gray, 127, 255, cv2.THRESH_BINARY)
            points = np.column_stack(np.where(binary > 0))
            if len(points) == 0:
                _, binary_inv = cv2.threshold(gray, 127, 255, cv2.THRESH_BINARY_INV)
                points = np.column_stack(np.where(binary_inv > 0))
        points = points[:, ::-1]
        return points

    def _order_points(self, edges: np.ndarray) -> list:
        if len(edges) == 0:
            return []
        start_idx = np.argmin(np.sum(edges**2, axis=1))
        visited = [start_idx]
        remaining = set(range(len(edges)))
        remaining.remove(start_idx)
        current = edges[start_idx]
        ordered = [tuple(current)]
        while remaining:
            dist = np.sum((edges[list(remaining)] - current)**2, axis=1)
            next_idx = list(remaining)[np.argmin(dist)]
            visited.append(next_idx)
            remaining.remove(next_idx)
            current = edges[next_idx]
            ordered.append(tuple(current))
        return ordered

    def _get_hand_image(self):
        size = 50
        hand = np.zeros((size, size, 4), dtype=np.uint8)
        skin = (74, 155, 240, 255)
        pencil = (0, 100, 180, 255)
        cv2.ellipse(hand, (25, 30), (12, 16), 0, 0, 360, skin, -1)
        cv2.rectangle(hand, (22, 15), (28, 5), skin, -1)
        cv2.circle(hand, (25, 5), 4, skin, -1)
        cv2.line(hand, (25, 5), (25, 2), pencil, 3)
        cv2.circle(hand, (25, 2), 1, (0, 0, 0, 255), -1)
        return hand

    def _rotate_hand(self, hand_img: np.ndarray, angle_deg: float) -> tuple[np.ndarray, tuple[int, int]]:
        h, w = hand_img.shape[:2]
        cx, cy = 25, 2
        corners = np.array([[0, 0], [w, 0], [w, h], [0, h]], dtype=np.float32)
        theta = math.radians(angle_deg)
        cos_t, sin_t = math.cos(theta), math.sin(theta)
        rotated_corners = np.dot(corners - [cx, cy], np.array([[cos_t, -sin_t], [sin_t, cos_t]])) + [cx, cy]
        min_x, min_y = np.min(rotated_corners, axis=0)
        max_x, max_y = np.max(rotated_corners, axis=0)
        new_w = int(math.ceil(max_x - min_x))
        new_h = int(math.ceil(max_y - min_y))
        M = cv2.getRotationMatrix2D((cx, cy), angle_deg, 1.0)
        M[0, 2] -= min_x
        M[1, 2] -= min_y
        rotated = cv2.warpAffine(hand_img, M, (new_w, new_h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0,0,0,0))
        new_offset_x = int(cx - min_x)
        new_offset_y = int(cy - min_y)
        return rotated, (new_offset_x, new_offset_y)

    def _frame_generator(self, points: list):
        h, w = self.original_image.shape[:2]
        canvas = np.ones((h, w, 3), dtype=np.uint8) * 255
        if self.config.show_hand:
            base_hand = self._get_hand_image()
            prev_pos = None
            current_angle = 0.0
            movement_enabled = self.config.hand_movement
            for i in range(0, len(points), self.config.draw_speed):
                chunk = points[i:i+self.config.draw_speed]
                if not chunk:
                    continue
                for pt in chunk:
                    cv2.circle(canvas, pt, self.config.pen_thickness, self.config.pen_color, -1)
                hand_pos = chunk[-1]
                if movement_enabled:
                    if prev_pos is not None:
                        dx = hand_pos[0] - prev_pos[0]
                        dy = hand_pos[1] - prev_pos[1]
                    else:
                        dx = chunk[-1][0] - chunk[0][0]
                        dy = chunk[-1][1] - chunk[0][1]
                    target_angle = math.degrees(math.atan2(dx, -dy)) if (dx != 0 or dy != 0) else 0.0
                    current_angle = current_angle + 0.4 * (target_angle - current_angle)
                else:
                    current_angle = 0.0
                hand_rotated, (off_x, off_y) = self._rotate_hand(base_hand, current_angle)
                frame_with_hand = canvas.copy()
                self._overlay_hand(frame_with_hand, hand_rotated, hand_pos[0], hand_pos[1], off_x, off_y)
                yield frame_with_hand
                prev_pos = hand_pos
            yield canvas.copy()
        else:
            for i in range(0, len(points), self.config.draw_speed):
                chunk = points[i:i+self.config.draw_speed]
                for pt in chunk:
                    cv2.circle(canvas, pt, self.config.pen_thickness, self.config.pen_color, -1)
                yield canvas.copy()

    def _overlay_hand(self, frame, hand_img, x, y, off_x, off_y):
        hh, hw = hand_img.shape[:2]
        x1 = max(x - off_x, 0)
        y1 = max(y - off_y, 0)
        x2 = min(x1 + hw, frame.shape[1])
        y2 = min(y1 + hh, frame.shape[0])
        roi_w = x2 - x1
        roi_h = y2 - y1
        if roi_w <= 0 or roi_h <= 0:
            return
        hand_x1 = x1 - (x - off_x)
        hand_y1 = y1 - (y - off_y)
        src_x1 = max(hand_x1, 0)
        src_y1 = max(hand_y1, 0)
        src_x2 = min(hand_x1 + roi_w, hw)
        src_y2 = min(hand_y1 + roi_h, hh)
        src_w = src_x2 - src_x1
        src_h = src_y2 - src_y1
        hand_patch = np.zeros((roi_h, roi_w, 4), dtype=np.uint8)
        if src_w > 0 and src_h > 0:
            dst_x = max(-hand_x1, 0)
            dst_y = max(-hand_y1, 0)
            hand_patch[dst_y:dst_y+src_h, dst_x:dst_x+src_w] = hand_img[src_y1:src_y2, src_x1:src_x2]
        if hand_patch.shape[0] != roi_h or hand_patch.shape[1] != roi_w:
            hand_patch = cv2.resize(hand_patch, (roi_w, roi_h), interpolation=cv2.INTER_LINEAR)
        roi = frame[y1:y2, x1:x2]
        alpha = hand_patch[:, :, 3] / 255.0
        alpha = np.expand_dims(alpha, axis=2)
        hand_rgb = hand_patch[:, :, :3]
        roi[:] = (hand_rgb * alpha + roi * (1 - alpha)).astype(np.uint8)

    def _save_video_from_generator(self, points: list, output_path: str, frame_callback=None, delay=0.0):
        h, w = self.original_image.shape[:2]
        fmt = self.config.output_format.lower()
        out_path = str(output_path)
        if fmt == 'mp4':
            codecs = ['mp4v', 'avc1', 'H264', 'X264']
            ext = '.mp4'
        else:
            codecs = ['XVID', 'DIVX', 'MJPG']
            ext = '.avi'
        if not out_path.lower().endswith(ext):
            out_path = str(Path(out_path).with_suffix(ext))
        writer = None
        for c in codecs:
            fourcc = cv2.VideoWriter_fourcc(*c)
            writer = cv2.VideoWriter(out_path, fourcc, 30.0, (w, h))
            if writer.isOpened():
                break
            writer.release()
        if writer is None or not writer.isOpened():
            out_path = str(Path(out_path).with_suffix('.avi'))
            fourcc = cv2.VideoWriter_fourcc(*'XVID')
            writer = cv2.VideoWriter(out_path, fourcc, 30.0, (w, h))
            if not writer.isOpened():
                raise RuntimeError("No se pudo crear el video con ningún codec disponible.")
        for frame in self._frame_generator(points):
            writer.write(frame)
            if frame_callback:
                frame_callback(frame)
            if delay > 0:
                time.sleep(delay)
        writer.release()