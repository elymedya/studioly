import shutil
import subprocess
import numpy as np


PLATFORM_PRESETS = {
    "YouTube Live (RTMP)": "rtmp://a.rtmp.youtube.com/live2/",
    "TikTok Live (RTMPS)": "rtmp://push.tiktokv.com/live/",
    "Instagram Live (RTMPS)": "rtmps://live-upload.instagram.com:443/rtmp/",
    "Özel RTMP Sunucusu": "",
}


class StreamRecorder:
    def __init__(self):
        self.proc = None
        self.is_running = False
        self.output_path = ""

    @staticmethod
    def has_ffmpeg() -> bool:
        return shutil.which("ffmpeg") is not None

    def start(self, width: int, height: int, fps: int = 25, rtmp_url: str = "", record_path: str = "") -> tuple[bool, str]:
        if not self.has_ffmpeg():
            return False, "Sistemde FFmpeg bulunamadı; yalnızca yerel EDL zaman çizelgesi kaydedilecek."

        cmd = [
            "ffmpeg", "-y",
            "-f", "rawvideo", "-vcodec", "rawvideo",
            "-pix_fmt", "bgr24", "-s", f"{width}x{height}", "-r", str(fps),
            "-i", "-",
            "-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=44100",
            "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p",
            "-g", str(fps * 2), "-c:a", "aac", "-b:a", "128k",
        ]

        targets = []
        if record_path:
            self.output_path = record_path
            targets.extend(["-f", "mp4", record_path])
        if rtmp_url:
            targets.extend(["-f", "flv", rtmp_url])

        if not targets:
            return False, "Kayıt yolu veya RTMP adresi belirtilmedi."

        cmd.extend(targets)
        try:
            self.proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            self.is_running = True
            return True, "FFmpeg yayın ve kayıt motoru başlatıldı."
        except Exception as exc:
            return False, f"FFmpeg başlatılamadı: {exc}"

    def write_frame(self, frame: np.ndarray):
        if self.is_running and self.proc and self.proc.stdin:
            try:
                self.proc.stdin.write(frame.tobytes())
            except Exception:
                self.stop()

    def stop(self):
        self.is_running = False
        if self.proc:
            try:
                if self.proc.stdin:
                    self.proc.stdin.close()
                self.proc.wait(timeout=5)
            except Exception:
                self.proc.kill()
            self.proc = None
