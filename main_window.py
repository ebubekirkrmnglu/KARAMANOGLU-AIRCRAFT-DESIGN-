from __future__ import annotations
import sys
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QAction
from PyQt6.QtWidgets import QApplication, QMainWindow, QStackedWidget, QLabel, QListWidget, QWidget, QHBoxLayout, QVBoxLayout, QMessageBox
from project import Project
from demo import load_demo
from tabs_input import ConfigTab, AeroTab, WBTab
from tabs_mech import MechTab
from tabs_batt import BatteryTab
from tabs_view import ViewsTab, DashboardTab, LongitudinalTab, LateralTab, NPTab, AutoTab, ResultsTab, ReportTab

OWNER = "KARAMANOĞLU UÇAK TASARIMI"


class MainWindow(QMainWindow):
    def __init__(self, project: Project | None = None):
        super().__init__(); self.p = project or Project(); self.setWindowTitle("Aircraft Weight, Balance & Stability Analyzer"); self.resize(1380, 860)
        root = QWidget(); self.setCentralWidget(root); col = QVBoxLayout(root); col.setContentsMargins(0, 0, 0, 0)
        header = QWidget(); header.setStyleSheet("background:#eef2f8;border-bottom:1px solid #c5cfe0"); hl = QHBoxLayout(header)
        title = QLabel("Aircraft Weight, Balance & Stability Analyzer"); title.setStyleSheet("font-weight:bold;font-size:15px;color:#1f3b66")
        self.owner = QLabel(OWNER); self.owner.setObjectName("owner"); self.owner.setStyleSheet("font-weight:bold;font-size:15px;color:#1f3b66")
        hl.addWidget(title); hl.addStretch(); hl.addWidget(self.owner)        # her ekranda sabit, sağ üst köşe
        col.addWidget(header)
        body = QHBoxLayout(); col.addLayout(body); self.nav = QListWidget(); self.nav.setFixedWidth(250); self.nav.setWordWrap(True); self.nav.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff); self.tabs = QStackedWidget()
        self.nav.setStyleSheet("QListWidget{font-size:13px;background:#f6f8fc} QListWidget::item{padding:7px}"
                               "QListWidget::item:selected{background:#1f3b66;color:white}")
        body.addWidget(self.nav); body.addWidget(self.tabs, 1)
        self.t = dict(dash=DashboardTab(self.p), cfg=ConfigTab(self.p), aero=AeroTab(self.p), wb=WBTab(self.p), views=ViewsTab(self.p), lon=LongitudinalTab(self.p),
                      lat=LateralTab(self.p), np=NPTab(self.p), auto=AutoTab(self.p), res=ResultsTab(self.p), rep=ReportTab(self.p),
                      mech=MechTab(self.p), batt=BatteryTab(self.p))
        names = ["1  Dashboard", "2  Uçak Konfigürasyonu (Aircraft Configuration)", "3  Aerodinamik Parametreler (Aerodynamic Parameters)",
                 "4  Ağırlık ve Denge (Weight & Balance)", "5  Üç Görünüş (3-View) – eksenler ve ekipman", "6  Boylamsal Denge (Longitudinal Balance)",
                 "7  Yanal Denge (Lateral Balance)", "8  Neutral Point ve Static Margin", "9  Otomatik Dengeleme (Automatic Balancing)",
                 "10  Analiz Sonuçları (Analysis Results)", "11  Mühendislik Raporu (Engineering Report)",
                 "12  Mekanik (Mechanics: wing loading, strength)", "13  Batarya (Battery: flight time)"]
        for n, w in zip(names, self.t.values()):
            self.tabs.addWidget(w); self.nav.addItem(n.replace(" (", "\n      (", 1))
        self.nav.currentRowChanged.connect(self.tabs.setCurrentIndex); self.tabs.currentChanged.connect(self.nav.setCurrentRow); self.nav.setCurrentRow(0)
        self.t["rep"].on_loaded = self.reload_forms; self.mark_saved()
        m = self.menuBar().addMenu("Dosya")
        for txt, fn in (("Yeni proje", self.new), ("Proje yükle (JSON)…", self.t["rep"].load), ("Proje kaydet (JSON)…", self.save_project)):
            a = QAction(txt, self); a.triggered.connect(fn); m.addAction(a)

    def _snap(self):
        """Proje verisi + formlarda yazılı (henüz uygulanmamış) değerler."""
        import json
        from PyQt6.QtWidgets import QLineEdit, QComboBox, QAbstractSpinBox, QCheckBox, QTableWidget, QTextEdit
        try: proj = json.dumps(self.p.to_dict(), sort_keys=True, default=str)
        except Exception: proj = None
        form = []
        try:
            for w in self.findChildren(QWidget):
                if isinstance(w, QLineEdit) and w.isReadOnly(): continue
                if isinstance(w, QLineEdit) and w.parent() is not None and type(w.parent()).__name__ == "QAbstractSpinBox": continue
                if isinstance(w, QLineEdit): form.append(w.text())
                elif isinstance(w, QComboBox): form.append(w.currentText())
                elif isinstance(w, QAbstractSpinBox): form.append(w.text())
                elif isinstance(w, QCheckBox): form.append(str(w.isChecked()))
                elif isinstance(w, QTableWidget):
                    form.append("|".join((w.item(r, c).text() if w.item(r, c) else "") for r in range(w.rowCount()) for c in range(w.columnCount())))
        except Exception: pass
        return proj, tuple(form)

    def is_dirty(self): return self._snap() != getattr(self, "_saved", None)

    def mark_saved(self): self._saved = self._snap()

    def save_project(self):
        ok = self.t["rep"].save()
        if ok: self.mark_saved()
        return ok

    def closeEvent(self, e):
        """Kaydedilmemiş değişiklik varsa kapatmadan önce sorar."""
        if self.is_dirty() and not getattr(self, "_force_close", False):
            box = QMessageBox(self); box.setWindowTitle("Çıkış"); box.setIcon(QMessageBox.Icon.Question)
            box.setText("Projede kaydedilmemiş değişiklikler var.\nÇıkmadan önce projeyi JSON dosyasına kaydetmek ister misiniz?")
            bs, bd, bc = box.addButton("Kaydet", QMessageBox.ButtonRole.AcceptRole), box.addButton("Kaydetmeden çık", QMessageBox.ButtonRole.DestructiveRole), box.addButton("İptal", QMessageBox.ButtonRole.RejectRole)
            box.setDefaultButton(bs); box.exec(); c = box.clickedButton()
            if c is bc or c is None: e.ignore(); return
            if c is bs and not self.save_project(): e.ignore(); return        # kayıt iptal/başarısız → kapatma
        super().closeEvent(e)

    def reload_forms(self): self.t["cfg"].load_from_project(); self.t["aero"].load_from_project(); self.refresh_all(); self.mark_saved()
    def refresh_all(self):
        for t in self.t.values(): t.refresh()

    def demo(self): load_demo(self.p, 1); self.reload_forms()
    def demo2(self): load_demo(self.p, 2); self.reload_forms()
    def new(self):
        if self.is_dirty() and QMessageBox.question(self, "Yeni proje", "Kaydedilmemiş değişiklikler silinecek. Devam edilsin mi?") != QMessageBox.StandardButton.Yes: return
        self.p.clear(); [t.load_from_project() for t in (self.t["cfg"], self.t["aero"])]; self.refresh_all(); self.mark_saved()


def main():
    app = QApplication(sys.argv); app.setStyle("Fusion"); w = MainWindow(); w.show(); sys.exit(app.exec())
