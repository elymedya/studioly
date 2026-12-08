import time


class AutoDirector:
    def __init__(self):
        self.enabled = True
        self.vad_threshold = -26.0
        self.cooldown_sec = 2.0
        self.hysteresis_db = 5.0
        self.silence_wide = True
        self.silence_delay_sec = 4.0
        self.split_screen_enabled = True

        self.active_cam_id = 1
        self.split_active = False
        self.split_cam_ids = (1, 2)
        self.last_switch_time = time.time()
        self.last_speech_time = time.time()
        self.edl_logs = []

    def evaluate(self, cameras: list, elapsed_sec: float) -> tuple[bool, str]:
        if not self.enabled or len(cameras) <= 1:
            return False, ""

        now = time.time()
        if now - self.last_switch_time < self.cooldown_sec:
            return False, ""

        speaking = [c for c in cameras if not c.is_wide and c.current_db > self.vad_threshold]
        speaking.sort(key=lambda c: c.current_db, reverse=True)

        if len(speaking) >= 2 and self.split_screen_enabled:
            self.last_speech_time = now
            pair = (speaking[0].cam_id, speaking[1].cam_id)
            if not self.split_active or self.split_cam_ids != pair:
                self.split_active = True
                self.split_cam_ids = pair
                self.last_switch_time = now
                reason = f"Çift Konuşma: KAM {pair[0]} + KAM {pair[1]}"
                self._log_edl(elapsed_sec, f"SPLIT {pair[0]}+{pair[1]}", reason, True)
                return True, reason
            return False, ""

        if len(speaking) >= 1:
            self.last_speech_time = now
            loudest = speaking[0]
            current = next((c for c in cameras if c.cam_id == self.active_cam_id), cameras[0])
            if self.split_active or (
                loudest.cam_id != self.active_cam_id
                and (current.is_wide or loudest.current_db >= current.current_db + self.hysteresis_db)
            ):
                self.split_active = False
                self.active_cam_id = loudest.cam_id
                self.last_switch_time = now
                reason = f"Ses Algılandı: KAM {loudest.cam_id} ({loudest.current_db:.0f} dB)"
                self._log_edl(elapsed_sec, loudest.name, reason, True)
                return True, reason
            return False, ""

        if self.silence_wide and now - self.last_speech_time >= self.silence_delay_sec:
            wide = next((c for c in cameras if c.is_wide), None)
            if wide and (self.split_active or self.active_cam_id != wide.cam_id):
                self.split_active = False
                self.active_cam_id = wide.cam_id
                self.last_switch_time = now
                reason = "Sessizlik → Geniş Açı"
                self._log_edl(elapsed_sec, wide.name, reason, True)
                return True, reason

        return False, ""

    def manual_switch(self, cam_id: int, cam_name: str, elapsed_sec: float):
        self.split_active = False
        self.active_cam_id = cam_id
        self.last_switch_time = time.time()
        self._log_edl(elapsed_sec, cam_name, "Manuel Geçiş", False)

    def _log_edl(self, elapsed_sec: float, target: str, reason: str, is_auto: bool):
        h = int(elapsed_sec // 3600)
        m = int((elapsed_sec % 3600) // 60)
        s = int(elapsed_sec % 60)
        tc = f"{h:02d}:{m:02d}:{s:02d}"
        self.edl_logs.insert(0, {"timecode": tc, "target": target, "reason": reason, "auto": is_auto})
