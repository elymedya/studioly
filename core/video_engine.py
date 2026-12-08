import cv2
import numpy as np


class VideoProcessor:
    def __init__(self):
        self.lut_mode = "natural"
        self.brightness = 100
        self.contrast = 100
        self.lower_third_enabled = True
        self.lower_third_text = "Studioly Pro — Canlı Yayın Stüdyosu"
        self.bg_enabled = False
        self.bg_image = None
        self.bg_path = ""
        self.chroma_key = False

    def load_background_image(self, path: str) -> bool:
        img = cv2.imread(path)
        if img is not None:
            self.bg_image = img
            self.bg_path = path
            self.bg_enabled = True
            return True
        return False

    def apply_filters(self, frame: np.ndarray, active_label: str = "") -> np.ndarray:
        out = frame.copy()

        if self.bg_enabled and self.bg_image is not None:
            bg_resized = cv2.resize(self.bg_image, (out.shape[1], out.shape[0]))
            if self.chroma_key:
                hsv = cv2.cvtColor(out, cv2.COLOR_BGR2HSV)
                mask = cv2.inRange(hsv, np.array([35, 45, 45]), np.array([85, 255, 255]))
                inv_mask = cv2.bitwise_not(mask)
                fg = cv2.bitwise_and(out, out, mask=inv_mask)
                bg_part = cv2.bitwise_and(bg_resized, bg_resized, mask=mask)
                out = cv2.add(fg, bg_part)
            else:
                h, w = out.shape[:2]
                mask = np.zeros((h, w), dtype=np.uint8)
                cv2.ellipse(mask, (w // 2, int(h * 0.56)), (int(w * 0.28), int(h * 0.44)), 0, 0, 360, 255, -1)
                mask = cv2.GaussianBlur(mask, (51, 51), 0)
                alpha = (mask.astype(np.float32) / 255.0)[..., None]
                out = (out.astype(np.float32) * alpha + bg_resized.astype(np.float32) * (1.0 - alpha)).astype(np.uint8)

        alpha_c = self.contrast / 100.0
        beta_b = (self.brightness - 100) * 1.2
        out = cv2.convertScaleAbs(out, alpha=alpha_c, beta=beta_b)

        if self.lut_mode == "bw":
            gray = cv2.cvtColor(out, cv2.COLOR_BGR2GRAY)
            out = cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)
        elif self.lut_mode == "cinematic":
            b, g, r = cv2.split(out)
            b = cv2.add(b, 10)
            r = cv2.add(r, 8)
            out = cv2.merge((b, g, r))
        elif self.lut_mode == "warm":
            b, g, r = cv2.split(out)
            r = cv2.add(r, 16)
            g = cv2.add(g, 6)
            out = cv2.merge((b, g, r))

        if self.lower_third_enabled:
            h, w = out.shape[:2]
            overlay = out.copy()
            cv2.rectangle(overlay, (24, h - 86), (min(w - 24, 540), h - 24), (15, 23, 42), -1)
            out = cv2.addWeighted(overlay, 0.82, out, 0.18, 0)
            cv2.rectangle(out, (24, h - 86), (30, h - 24), (59, 130, 246), -1)
            cv2.putText(out, self.lower_third_text[:48], (44, h - 56), cv2.FONT_HERSHEY_SIMPLEX, 0.62, (255, 255, 255), 2, cv2.LINE_AA)
            if active_label:
                cv2.putText(out, active_label[:54], (44, h - 34), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (148, 163, 184), 1, cv2.LINE_AA)

        return out

    @staticmethod
    def adapt_aspect(frame: np.ndarray, target_aspect: str) -> np.ndarray:
        if target_aspect == "9:16":
            h, w = frame.shape[:2]
            target_w = int(h * 9 / 16)
            x1 = max(0, (w - target_w) // 2)
            cropped = frame[:, x1:x1 + target_w]
            return cv2.resize(cropped, (720, 1280))
        return cv2.resize(frame, (1280, 720))
