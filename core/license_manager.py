import hashlib
import json
import os
from pathlib import Path

SECRET_SALT = "STUDIOLY-PRO-2026-WIN-SECRET"


def get_app_data_dir() -> Path:
    base = os.environ.get("APPDATA") or str(Path.home() / ".studioly")
    p = Path(base) / "Studioly"
    p.mkdir(parents=True, exist_ok=True)
    return p


def compute_checksum(body: str) -> str:
    digest = hashlib.sha256(f"{body}:{SECRET_SALT}".encode("utf-8")).hexdigest().upper()
    return digest[:4]


def generate_pro_key(prefix: str = "STDO", tier: str = "PRO", batch: str = "2026", serial: str = "8CAM") -> str:
    body = f"{prefix}-{tier}-{batch}-{serial}"
    chk = compute_checksum(body)
    return f"{body}-{chk}"


def validate_license_key(key: str) -> tuple[bool, str]:
    cleaned = key.strip().upper()
    parts = cleaned.split("-")
    if len(parts) != 5 or parts[0] != "STDO" or parts[1] != "PRO":
        return False, "Geçersiz lisans anahtarı formatı (Örn: STDO-PRO-XXXX-XXXX-XXXX)."
    body = "-".join(parts[:4])
    expected = compute_checksum(body)
    if parts[4] != expected:
        return False, "Lisans anahtarı doğrulama kodu hatalı."
    return True, "Studioly Pro Lisansı aktif edildi."


class LicenseManager:
    def __init__(self):
        self.license_file = get_app_data_dir() / "license.json"
        self.is_pro = False
        self.license_key = ""
        self.load()

    def load(self):
        if self.license_file.exists():
            try:
                data = json.loads(self.license_file.read_text(encoding="utf-8"))
                ok, _ = validate_license_key(data.get("key", ""))
                if ok:
                    self.is_pro = True
                    self.license_key = data["key"]
            except Exception:
                self.is_pro = False

    def activate(self, key: str) -> tuple[bool, str]:
        ok, msg = validate_license_key(key)
        if ok:
            self.is_pro = True
            self.license_key = key.strip().upper()
            self.license_file.write_text(
                json.dumps({"key": self.license_key, "tier": "PRO"}, indent=2),
                encoding="utf-8",
            )
        return ok, msg
