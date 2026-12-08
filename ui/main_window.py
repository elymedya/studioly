import json
import math
import random
import sys
import time
from pathlib import Path
import cv2
import numpy as np
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QIcon, QImage, QPixmap
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDialog, QFileDialog, QFormLayout, QFrame,
    QGridLayout, QGroupBox, QHBoxLayout, QLabel, QLineEdit, QMainWindow,
    QMessageBox, QProgressBar, QPushButton, QScrollArea, QSlider,
    QTabWidget, QVBoxLayout, QWidget,
)

from core.auto_director import AutoDirector
from core.hardware_hal import AudioHAL, CameraSource
from core.license_manager import LicenseManager, generate_pro_key
from core.stream_recorder import PLATFORM_PRESETS, StreamRecorder
from core.video_engine import VideoProcessor


def resource_path(rel_path: str) -> Path:
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
    return base / rel_path


QSS_DARK = """
QMainWindow, QDialog { background-color: #090c12; color: #e2e8f0; }
QWidget { font-family: 'Segoe UI', 'Inter', sans-serif; color: #e2e8f0; }
QGroupBox {
    background-color: #101520; border: 1px solid #1e293b; border-radius: 8px;
    margin-top: 10px; padding-top: 12px; font-weight: 600; font-size: 12px;
}
QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 4px; color: #93c5fd; }
QPushButton {
    background-color: #1e293b; border: 1px solid #334155; border-radius: 6px;
    padding: 6px 12px; font-size: 12px; font-weight: 600;
}
QPushButton:hover { background-color: #283548; }
QPushButton#BtnLive { background-color: #dc2626; border-color: #ef4444; color: #ffffff; }
QPushButton#BtnLive:hover { background-color: #ef4444; }
QPushButton#BtnPro { background-color: #312e81; border-color: #6366f1; color: #c7d2fe; }
QComboBox, QLineEdit {
    background-color: #090c12; border: 1px solid #334155; border-radius: 5px;
    padding: 5px 8px; font-size: 12px;
}
QTabWidget::pane { border: 1px solid #1e293b; background-color: #101520; border-radius: 6px; }
QTabBar::tab {
    background-color: #0d111a; color: #94a3b8; padding: 8px 12px;
    border-top-left-radius: 6px; border-top-right-radius: 6px; font-size: 12px;
}
QTabBar::tab:selected { background-color: #101520; color: #60a5fa; font-weight: 600; }
QProgressBar { background-color: #1e293b; border-radius: 3px; height: 7px; text-align: center; }
QProgressBar::chunk { background-color: #10b981; border-radius: 3px; }
"""


class LicenseDialog(QDialog):
    def __init__(self, license_mgr: LicenseManager, parent=None):
        super().__init__(parent)
        self.license_mgr = license_mgr
        self.setWindowTitle("Studioly Pro — Lisans Aktivasyonu")
        self.setMinimumWidth(420)
        layout = QVBoxLayout(self)

        info = QLabel(
            f"Durum: {'PRO LİSANS AKTİF' if license_mgr.is_pro else 'DEMO / DENEME MODU'}\n"
            f"Test Pro Anahtarı: {generate_pro_key()}"
        )
        info.setStyleSheet("color: #93c5fd; font-size: 12px; padding: 6px;")
        layout.addWidget(info)

        self.input_key = QLineEdit()
        self.input_key.setPlaceholderText("STDO-PRO-XXXX-XXXX-XXXX")
        if license_mgr.license_key:
            self.input_key.setText(license_mgr.license_key)
        layout.addWidget(self.input_key)

        btn = QPushButton("Lisansı Aktifleştir")
        btn.clicked.connect(self.on_activate)
        layout.addWidget(btn)

    def on_activate(self):
        ok, msg = self.license_mgr.activate(self.input_key.text())
        if ok:
            QMessageBox.information(self, "Studioly Pro", msg)
            self.accept()
        else:
            QMessageBox.warning(self, "Hata", msg)


class StudiolyMainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Studioly Pro v1.0 — Çoklu Kamera & Otomatik Stüdyo")
        self.resize(1380, 840)
        self.setStyleSheet(QSS_DARK)

        logo_path = resource_path("assets/studioly_logo.png")
        if logo_path.exists():
            self.setWindowIcon(QIcon(str(logo_path)))

        self.license_mgr = LicenseManager()
        self.audio_hal = AudioHAL()
        self.video_proc = VideoProcessor()
        self.director = AutoDirector()
        self.recorder = StreamRecorder()

        self.cam_count = 3
        self.aspect_mode = "16:9"
        self.sim_mode = True
        self.is_live = False
        self.live_start = 0.0
        self.cameras: list[CameraSource] = []
        self.cam_widgets = {}

        self._build_ui()
        self._rebuild_cameras(3)

        self.render_timer = QTimer(self)
        self.render_timer.timeout.connect(self._tick)
        self.render_timer.start(40)

        self.sim_speech_timer = QTimer(self)
        self.sim_speech_timer.timeout.connect(self._sim_speech_tick)
        self.sim_speech_timer.start(3000)
        self.sim_speaker_idx = 1

    def _build_ui(self):
        root = QWidget()
        self.setCentralWidget(root)
        main_layout = QVBoxLayout(root)
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(8)

        top_bar = QHBoxLayout()
        logo_lbl = QLabel()
        logo_path = resource_path("assets/studioly_logo.png")
        if logo_path.exists():
            pix = QPixmap(str(logo_path)).scaled(32, 32, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            logo_lbl.setPixmap(pix)
        top_bar.addWidget(logo_lbl)

        brand = QLabel("STUDIOLY")
        brand.setStyleSheet("font-size: 18px; font-weight: 800; color: #ffffff; letter-spacing: 1px;")
        top_bar.addWidget(brand)

        self.btn_pro = QPushButton("PRO LİSANS" if self.license_mgr.is_pro else "DEMO • PRO AKTİFLEŞTİR")
        self.btn_pro.setObjectName("BtnPro")
        self.btn_pro.clicked.connect(self._open_license)
        top_bar.addWidget(self.btn_pro)

        top_bar.addStretch()

        top_bar.addWidget(QLabel("Kamera Sayısı:"))
        self.combo_cam_count = QComboBox()
        for n in range(1, 9):
            self.combo_cam_count.addItem(f"{n} Kamera", n)
        self.combo_cam_count.setCurrentIndex(2)
        self.combo_cam_count.currentIndexChanged.connect(lambda: self._rebuild_cameras(self.combo_cam_count.currentData()))
        top_bar.addWidget(self.combo_cam_count)

        top_bar.addWidget(QLabel("Format:"))
        self.combo_aspect = QComboBox()
        self.combo_aspect.addItem("16:9 Yatay (YouTube)", "16:9")
        self.combo_aspect.addItem("9:16 Dikey (TikTok/Instagram)", "9:16")
        self.combo_aspect.currentIndexChanged.connect(self._on_aspect_changed)
        top_bar.addWidget(self.combo_aspect)

        self.btn_hw_mode = QPushButton("Mod: Simülasyon")
        self.btn_hw_mode.clicked.connect(self._toggle_hw_mode)
        top_bar.addWidget(self.btn_hw_mode)

        self.lbl_timer = QLabel("00:00:00")
        self.lbl_timer.setStyleSheet("font-family: Consolas; font-size: 14px; font-weight: bold; padding: 0 8px;")
        top_bar.addWidget(self.lbl_timer)

        self.btn_live = QPushButton("Yayını & Kaydı Başlat")
        self.btn_live.setObjectName("BtnLive")
        self.btn_live.clicked.connect(self._toggle_live)
        top_bar.addWidget(self.btn_live)

        main_layout.addLayout(top_bar)

        body = QHBoxLayout()
        left_col = QVBoxLayout()

        pgm_box = QGroupBox("PROGRAM ÇIKIŞI (PGM)")
        pgm_lay = QVBoxLayout(pgm_box)
        self.lbl_pgm = QLabel()
        self.lbl_pgm.setMinimumSize(640, 360)
        self.lbl_pgm.setAlignment(Qt.AlignCenter)
        self.lbl_pgm.setStyleSheet("background-color: #000000; border-radius: 6px;")
        pgm_lay.addWidget(self.lbl_pgm)
        left_col.addWidget(pgm_box, stretch=3)

        cam_box = QGroupBox("ÇOKLU KAMERA & MİKROFON MATRİSİ (1–8 KANAL)")
        cam_scroll = QScrollArea()
        cam_scroll.setWidgetResizable(True)
        self.cam_grid_widget = QWidget()
        self.cam_grid_layout = QGridLayout(self.cam_grid_widget)
        cam_scroll.setWidget(self.cam_grid_widget)
        cam_lay = QVBoxLayout(cam_box)
        cam_lay.addWidget(cam_scroll)
        left_col.addWidget(cam_box, stretch=2)

        body.addLayout(left_col, stretch=7)

        tabs = QTabWidget()
        tabs.setMinimumWidth(380)
        tabs.addTab(self._build_director_tab(), "Yönetmen & Eşleştirme")
        tabs.addTab(self._build_bg_filter_tab(), "Arka Plan & Filtre")
        tabs.addTab(self._build_stream_tab(), "Yayın & Montaj")
        body.addWidget(tabs, stretch=3)

        main_layout.addLayout(body)

    def _build_director_tab(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)

        chk_auto = QCheckBox("Sese Duyarlı Otomatik Yönetmen")
        chk_auto.setChecked(True)
        chk_auto.toggled.connect(lambda v: setattr(self.director, "enabled", v))
        lay.addWidget(chk_auto)

        chk_split = QCheckBox("Çift Konuşmacıda Split-Screen")
        chk_split.setChecked(True)
        chk_split.toggled.connect(lambda v: setattr(self.director, "split_screen_enabled", v))
        lay.addWidget(chk_split)

        chk_wide = QCheckBox("Sessizlikte Geniş Açıya (KAM 3) Dön")
        chk_wide.setChecked(True)
        chk_wide.toggled.connect(lambda v: setattr(self.director, "silence_wide", v))
        lay.addWidget(chk_wide)

        form = QFormLayout()
        sld_vad = QSlider(Qt.Horizontal)
        sld_vad.setRange(-45, -8)
        sld_vad.setValue(-26)
        sld_vad.valueChanged.connect(lambda v: setattr(self.director, "vad_threshold", float(v)))
        form.addRow("Ses Eşiği (VAD dB):", sld_vad)

        sld_cd = QSlider(Qt.Horizontal)
        sld_cd.setRange(1, 8)
        sld_cd.setValue(2)
        sld_cd.valueChanged.connect(lambda v: setattr(self.director, "cooldown_sec", float(v)))
        form.addRow("Min. Kalma Süresi (sn):", sld_cd)
        lay.addLayout(form)

        self.pairing_group = QGroupBox("Kamera ↔ Mikrofon Eşleştirme")
        self.pairing_layout = QFormLayout(self.pairing_group)
        lay.addWidget(self.pairing_group)
        lay.addStretch()
        return w

    def _build_bg_filter_tab(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)

        bg_grp = QGroupBox("Arka Plan Görseli & Sanal Stüdyo")
        bg_lay = QVBoxLayout(bg_grp)
        chk_bg = QCheckBox("Özel Arka Planı Etkinleştir")
        chk_bg.toggled.connect(lambda v: setattr(self.video_proc, "bg_enabled", v))
        bg_lay.addWidget(chk_bg)

        chk_chroma = QCheckBox("Yeşil Perde (Chroma Key) Modu")
        chk_chroma.toggled.connect(lambda v: setattr(self.video_proc, "chroma_key", v))
        bg_lay.addWidget(chk_chroma)

        btn_pick_bg = QPushButton("Arka Plan Görseli Seç (.jpg / .png)...")
        btn_pick_bg.clicked.connect(self._pick_bg_image)
        bg_lay.addWidget(btn_pick_bg)
        self.lbl_bg_path = QLabel("Seçili görsel yok")
        self.lbl_bg_path.setStyleSheet("font-size: 11px; color: #94a3b8;")
        bg_lay.addWidget(self.lbl_bg_path)
        lay.addWidget(bg_grp)

        flt_grp = QGroupBox("Lokal Renk (LUT) & Alt Bant")
        flt_lay = QFormLayout(flt_grp)
        combo_lut = QComboBox()
        for label, code in [("Doğal", "natural"), ("Sinematik", "cinematic"), ("Sıcak Stüdyo", "warm"), ("Siyah-Beyaz", "bw")]:
            combo_lut.addItem(label, code)
        combo_lut.currentIndexChanged.connect(lambda: setattr(self.video_proc, "lut_mode", combo_lut.currentData()))
        flt_lay.addRow("Renk Profili:", combo_lut)

        sld_b = QSlider(Qt.Horizontal)
        sld_b.setRange(60, 140)
        sld_b.setValue(100)
        sld_b.valueChanged.connect(lambda v: setattr(self.video_proc, "brightness", v))
        flt_lay.addRow("Parlaklık:", sld_b)

        txt_lt = QLineEdit(self.video_proc.lower_third_text)
        txt_lt.textChanged.connect(lambda t: setattr(self.video_proc, "lower_third_text", t))
        flt_lay.addRow("Alt Bant Metni:", txt_lt)

        lay.addWidget(flt_grp)
        lay.addStretch()
        return w

    def _build_stream_tab(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)

        str_grp = QGroupBox("Çoklu Platform Canlı Yayın (YouTube / IG / TikTok)")
        str_lay = QFormLayout(str_grp)
        self.combo_platform = QComboBox()
        for k in PLATFORM_PRESETS:
            self.combo_platform.addItem(k)
        self.combo_platform.currentTextChanged.connect(self._on_platform_change)
        str_lay.addRow("Platform:", self.combo_platform)

        self.txt_rtmp = QLineEdit(PLATFORM_PRESETS["YouTube Live (RTMP)"])
        str_lay.addRow("RTMP Sunucu:", self.txt_rtmp)

        self.txt_key = QLineEdit()
        self.txt_key.setEchoMode(QLineEdit.Password)
        self.txt_key.setPlaceholderText("Yayın Anahtarı (Stream Key)...")
        str_lay.addRow("Yayın Anahtarı:", self.txt_key)

        self.txt_rec_path = QLineEdit(str(Path.home() / "Desktop" / "studioly_kayit.mp4"))
        str_lay.addRow("Yerel Kayıt (MP4):", self.txt_rec_path)
        lay.addWidget(str_grp)

        edl_grp = QGroupBox("Otomatik Montaj (EDL)")
        edl_lay = QVBoxLayout(edl_grp)
        self.lbl_edl_info = QLabel("Kayıtlı Kesme: 0")
        edl_lay.addWidget(self.lbl_edl_info)
        btn_edl = QPushButton("EDL Zaman Çizelgesini Dışa Aktar (.json)")
        btn_edl.clicked.connect(self._export_edl)
        edl_lay.addWidget(btn_edl)
        lay.addWidget(edl_grp)
        lay.addStretch()
        return w

    def _rebuild_cameras(self, count: int):
        for c in self.cameras:
            c.close()
        self.cameras = []
        self.cam_count = count

        while self.cam_grid_layout.count():
            item = self.cam_grid_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        while self.pairing_layout.count():
            item = self.pairing_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        mic_names = self.audio_hal.get_mic_names()
        roles = ["Ana Sunucu", "Konuk 1", "Geniş Açı", "Konuk 2", "Konuk 3", "Konuk 4", "Tepe Açı", "Salon"]
        self.cam_widgets = {}

        for i in range(count):
            cid = i + 1
            cam = CameraSource(cid, roles[i], device_index=i, sim_mode=self.sim_mode)
            cam.open()
            self.cameras.append(cam)

            card = QFrame()
            card.setStyleSheet("background-color: #0d111a; border: 1px solid #334155; border-radius: 6px;")
            clay = QVBoxLayout(card)
            clay.setContentsMargins(6, 6, 6, 6)

            lbl_vid = QLabel()
            lbl_vid.setFixedSize(220, 124)
            lbl_vid.setStyleSheet("background-color: #000;")
            clay.addWidget(lbl_vid)

            vu = QProgressBar()
            vu.setRange(0, 100)
            vu.setTextVisible(False)
            clay.addWidget(vu)

            btn_row = QHBoxLayout()
            btn_spk = QPushButton("Ses Testi")
            btn_spk.clicked.connect(lambda _, c=cam: setattr(c, "manual_speak", not c.manual_speak))
            btn_cut = QPushButton("Yayına Al")
            btn_cut.clicked.connect(lambda _, c=cam: self.director.manual_switch(c.cam_id, c.name, self._elapsed()))
            btn_row.addWidget(btn_spk)
            btn_row.addWidget(btn_cut)
            clay.addLayout(btn_row)

            self.cam_grid_layout.addWidget(card, i // 4, i % 4)
            self.cam_widgets[cid] = {"card": card, "vid": lbl_vid, "vu": vu}

            combo_mic = QComboBox()
            for mn in mic_names:
                combo_mic.addItem(mn)
            combo_mic.setCurrentIndex(i % len(mic_names))
            combo_mic.currentIndexChanged.connect(lambda idx, c=cam: setattr(c, "paired_mic_index", idx))
            self.pairing_layout.addRow(f"KAM {cid} Mikrofonu:", combo_mic)

        if self.director.active_cam_id > count:
            self.director.active_cam_id = 1

    def _on_aspect_changed(self):
        self.aspect_mode = self.combo_aspect.currentData()

    def _on_platform_change(self, name: str):
        self.txt_rtmp.setText(PLATFORM_PRESETS.get(name, ""))

    def _pick_bg_image(self):
        path, _ = QFileDialog.getOpenFileName(self, "Arka Plan Görseli Seç", "", "Görseller (*.png *.jpg *.jpeg)")
        if path and self.video_proc.load_background_image(path):
            self.lbl_bg_path.setText(Path(path).name)

    def _open_license(self):
        dlg = LicenseDialog(self.license_mgr, self)
        if dlg.exec():
            self.btn_pro.setText("PRO LİSANS" if self.license_mgr.is_pro else "DEMO • PRO AKTİFLEŞTİR")

    def _toggle_hw_mode(self):
        self.sim_mode = not self.sim_mode
        self.btn_hw_mode.setText("Mod: Simülasyon" if self.sim_mode else "Mod: Gerçek Kamera")
        self._rebuild_cameras(self.cam_count)

    def _toggle_live(self):
        if not self.is_live:
            self.is_live = True
            self.live_start = time.time()
            self.btn_live.setText("Yayını Durdur")
            w, h = (720, 1280) if self.aspect_mode == "9:16" else (1280, 720)
            key = self.txt_key.text().strip()
            rtmp = f"{self.txt_rtmp.text().strip()}{key}" if key else ""
            ok, msg = self.recorder.start(w, h, 25, rtmp_url=rtmp, record_path=self.txt_rec_path.text().strip())
            if not ok:
                QMessageBox.information(self, "Studioly Bilgi", msg)
        else:
            self.is_live = False
            self.recorder.stop()
            self.btn_live.setText("Yayını & Kaydı Başlat")

    def _export_edl(self):
        path, _ = QFileDialog.getSaveFileName(self, "EDL Kaydet", "studioly_montaj.json", "JSON (*.json)")
        if path:
            Path(path).write_text(json.dumps(self.director.edl_logs, indent=2, ensure_ascii=False), encoding="utf-8")
            QMessageBox.information(self, "Başarılı", "EDL montaj dosyası kaydedildi.")

    def _elapsed(self) -> float:
        return time.time() - self.live_start if self.is_live else 0.0

    def _sim_speech_tick(self):
        self.sim_speaker_idx = random.choice([c.cam_id for c in self.cameras])

    def _tick(self):
        t = time.time()
        frames = {}
        for cam in self.cameras:
            is_spk = cam.manual_speak or (self.sim_mode and cam.cam_id == self.sim_speaker_idx)
            target_db = -14.0 + math.sin(t * 6 + cam.cam_id) * 4 if is_spk else -50.0 + random.uniform(-2, 2)
            cam.current_db = cam.current_db * 0.7 + target_db * 0.3

            frame = cam.read_frame(640, 360)
            frames[cam.cam_id] = frame

            w_info = self.cam_widgets.get(cam.cam_id)
            if w_info:
                is_active = (
                    cam.cam_id in self.director.split_cam_ids
                    if self.director.split_active
                    else cam.cam_id == self.director.active_cam_id
                )
                border = "#dc2626" if is_active else "#334155"
                w_info["card"].setStyleSheet(f"background-color: #0d111a; border: 2px solid {border}; border-radius: 6px;")
                w_info["vu"].setValue(int(max(0, min(100, (cam.current_db + 60) * 100 / 60))))
                self._set_pixmap(w_info["vid"], cv2.resize(frame, (220, 124)))

        self.director.evaluate(self.cameras, self._elapsed())
        self.lbl_edl_info.setText(f"Kayıtlı Kesme: {len(self.director.edl_logs)}")

        if self.is_live:
            sec = int(self._elapsed())
            self.lbl_timer.setText(f"{sec // 3600:02d}:{(sec % 3600) // 60:02d}:{sec % 60:02d}")

        if self.director.split_active and all(i in frames for i in self.director.split_cam_ids):
            f1 = cv2.resize(frames[self.director.split_cam_ids[0]], (640, 720))
            f2 = cv2.resize(frames[self.director.split_cam_ids[1]], (640, 720))
            pgm = np.hstack((f1, f2))
            label = f"SPLIT: KAM {self.director.split_cam_ids[0]} & KAM {self.director.split_cam_ids[1]}"
        else:
            raw = frames.get(self.director.active_cam_id, next(iter(frames.values())))
            pgm = cv2.resize(raw, (1280, 720))
            cam_obj = next((c for c in self.cameras if c.cam_id == self.director.active_cam_id), self.cameras[0])
            label = f"KAM {cam_obj.cam_id} - {cam_obj.name}"

        pgm = self.video_proc.apply_filters(pgm, label)
        pgm_out = self.video_proc.adapt_aspect(pgm, self.aspect_mode)

        if self.is_live:
            self.recorder.write_frame(pgm_out)

        preview_w, preview_h = (270, 480) if self.aspect_mode == "9:16" else (640, 360)
        self._set_pixmap(self.lbl_pgm, cv2.resize(pgm_out, (preview_w, preview_h)))

    @staticmethod
    def _set_pixmap(label: QLabel, bgr: np.ndarray):
        rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb.shape
        qimg = QImage(rgb.data, w, h, ch * w, QImage.Format_RGB888)
        label.setPixmap(QPixmap.fromImage(qimg))
