import math
import time
import cv2
import numpy as np

try:
    import sounddevice as sd
    HAS_SD = True
except Exception:
    HAS_SD = False


class CameraSource:
    def __init__(self, cam_id: int, name: str, device_index: int = -1, sim_mode: bool = True):
        self.cam_id = cam_id
        self.name = name
        self.device_index = device_index
        self.sim_mode = sim_mode
        self.cap = None
        self.paired_mic_index = cam_id - 1
        self.is_wide = (cam_id == 3)
        self.current_db = -55.0
        self.manual_speak = False
        self.last_frame = None

    def open(self) -> bool:
        if self.device_index >= 0 and not self.sim_mode:
            backend = cv2.CAP_DSHOW if hasattr(cv2, "CAP_DSHOW") else cv2.CAP_ANY
            self.cap = cv2.VideoCapture(self.device_index, backend)
            if self.cap.isOpened():
                self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
                self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
                return True
            self.cap.release()
            self.cap = None
        return False

    def close(self):
        if self.cap is not None:
            self.cap.release()
            self.cap = None

    def read_frame(self, width: int = 640, height: int = 360) -> np.ndarray:
        if self.cap is not None and self.cap.isOpened():
            ok, frame = self.cap.read()
            if ok and frame is not None:
                self.last_frame = cv2.resize(frame, (width, height))
                return self.last_frame
        return self._generate_sim_frame(width, height)

    def _generate_sim_frame(self, width: int, height: int) -> np.ndarray:
        t = time.time()
        frame = np.zeros((height, width, 3), dtype=np.uint8)
        palettes = [
            ((24, 38, 72), (59, 130, 246)),
            ((16, 52, 42), (16, 185, 129)),
            ((42, 26, 68), (139, 92, 246)),
            ((64, 38, 18), (245, 158, 11)),
        ]
        bg_col, accent = palettes[(self.cam_id - 1) % len(palettes)]
        frame[:] = bg_col

        for x in range(0, width, 48):
            cv2.line(frame, (x, 0), (x, height), (255, 255, 255), 1)
        for y in range(0, height, 48):
            cv2.line(frame, (0, y), (width, y), (255, 255, 255), 1)
        frame = cv2.addWeighted(frame, 0.85, np.full_like(frame, bg_col), 0.15, 0)

        cx = width // 2
        cy = int(height * 0.52 + math.sin(t * 2.0 + self.cam_id) * 4)
        if self.is_wide:
            for rx in (0.25, 0.5, 0.75):
                px = int(width * rx)
                cv2.circle(frame, (px, cy - 26), 24, (190, 200, 220), -1)
                cv2.rectangle(frame, (px - 30, cy + 6), (px + 30, cy + 72), (160, 175, 200), -1)
        else:
            if self.current_db > -26:
                cv2.circle(frame, (cx, cy - 22), 54, accent, 3)
            cv2.circle(frame, (cx, cy - 22), 36, (205, 215, 230), -1)
            cv2.rectangle(frame, (cx - 54, cy + 20), (cx + 54, cy + 120), (170, 185, 210), -1)

        cv2.putText(
            frame,
            f"KAM {self.cam_id} - {self.name}",
            (18, 34),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (255, 255, 255),
            2,
            cv2.LINE_AA,
        )
        return frame


class AudioHAL:
    def __init__(self):
        self.devices = []
        self.scan_devices()

    def scan_devices(self):
        self.devices = []
        if HAS_SD:
            try:
                all_devs = sd.query_devices()
                for idx, d in enumerate(all_devs):
                    if d.get("max_input_channels", 0) > 0:
                        self.devices.append({"index": idx, "name": d["name"]})
            except Exception:
                pass
        if not self.devices:
            for i in range(8):
                self.devices.append({"index": i, "name": f"Sanal Stüdyo Mikrofon {i + 1} (WASAPI)"})

    def get_mic_names(self) -> list[str]:
        return [f"[{d['index']}] {d['name']}" for d in self.devices]
