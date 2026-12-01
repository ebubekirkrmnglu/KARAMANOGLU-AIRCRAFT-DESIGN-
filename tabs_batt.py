"""13 – Batarya: kapasite (mAh) ve bileşenlerin ortalama akımlarından uçuş süresi."""
from __future__ import annotations
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (QWidget, QHBoxLayout, QVBoxLayout, QGridLayout, QLabel, QComboBox, QGroupBox, QTextBrowser, QLineEdit, QPushButton, QScrollArea, QSplitter)
from widgets import NumField
from tabs_input import Tab
import batt

TIPS = {
 "mah": "mAh = miliamper-saat. Bataryanın etiketteki kapasitesi: 21000 mAh = 21 Ah; 1 amper çekilirse teoride 21 saat, 21 amper çekilirse 1 saat dayanır.",
 "volt": "Nominal gerilim (V) isteğe bağlıdır; yalnız enerjiyi (Wh) göstermek için kullanılır. Hücre başına LiPo ≈ 3,7 V, Li-ion ≈ 3,6 V (6S ≈ 22,2 V).",
 "motor": "Her motorun uçuş boyunca çektiği ORTALAMA akım (A). Seyirde çekilen akım, tam gazdaki (maksimum) akımdan çok daha düşüktür; ölçümünüz/üretici tablonuz seyir gazı içindir.",
 "aux": "Yardımcı bilgisayarın (Raspberry Pi, Jetson vb.) ortalama akımı (A). Gücü P (W) ise akım ≈ P / batarya gerilimi.",
 "fc": "Uçuş kontrol kartının (Pixhawk vb.) ortalama akımı (A). Genelde 0,1–0,5 A mertebesindedir; bağlı sensör/GPS dahil değildir.",
 "other": "Başka elektronikler (kamera, telemetri, servo, alıcı…). İsim verip ortalama akımını yazın; istediğiniz kadar ekleyebilirsiniz.",
 "usable": "Bataryayı sıfıra kadar boşaltmak ömrünü kısaltır ve gerilim çöker. Kapasitenin yalnız bu kadarı kullanılır (LiPo için yaygın değer % 80, yani %20 yedek).",
 "sf": "Güvenlik faktörü (Safety Factor, ≥ 1): hesaplanan süre bu sayıya bölünür. Rüzgâr, soğuk hava, batarya yaşlanması ve akımdaki sapmaları karşılar. 1,2 → %20 pay.",
}
GLOSSARY = """<h3 style='color:#1f3b66'>Batarya etiketinde yazanlar ne demek?</h3>
<ul>
<li><b>mAh (miliamper-saat):</b> Kapasite. <b>21000 mAh = 21 Ah</b>. Bataryanın "ne kadar yakıt" taşıdığını gösterir. 21 A çeken bir sistem bu bataryayı teoride 1 saatte bitirir.</li>
<li><b>A (amper):</b> Anlık çekilen akım. Motorun, bilgisayarın, kartın çektiği akımların toplamı bataryadan çekilen akımdır.</li>
<li><b>V (volt) ve S (hücre sayısı):</b> 6S = seri 6 hücre ≈ 22,2 V (hücre başına 3,7 V). Gerilim ne kadar yüksekse aynı güç için akım o kadar düşer.</li>
<li><b>Wh (watt-saat):</b> Enerji = Ah × V. Farklı gerilimli bataryaları karşılaştırmak için kullanılır (21 Ah × 22,2 V ≈ 466 Wh).</li>
<li><b>C değeri:</b> Bataryanın sürekli verebileceği akımın kapasiteye oranı. 21 Ah, 20C → en çok 420 A. Burada hesaplanan "ortalama C" ise sizin sisteminizin bataryayı ne kadar zorladığını gösterir.</li>
</ul>
<h3 style='color:#1f3b66'>Hesap nasıl yapılıyor?</h3>
<p>Uçuş süresi = <b>kapasite (Ah) ÷ toplam akım (A)</b>. Güvenli süre = kapasite × kullanılabilir oran ÷ (toplam akım × güvenlik faktörü).<br>
Örnek: 21 Ah, toplam 30 A, kullanılabilir %80, SF 1,2 → ideal 42 dk, güvenli 28 dk.</p>
<p><i>İpucu: Akım değerleri uçuşun ortalamasıdır (seyir gazı). Kalkışta ve tırmanışta akım çok yüksektir; bu yüzden güvenlik faktörünü boş bırakmayın.</i></p>"""


class BLabel(QLabel):
    clicked = pyqtSignal(str)

    def __init__(self, key, text):
        super().__init__(text); self.key = key; self.setToolTip(TIPS.get(key, "")); self.setCursor(Qt.CursorShape.PointingHandCursor); self.setWordWrap(True)
        self.setStyleSheet("QLabel{color:#1f3b66;border-bottom:1px dotted #1f3b66}QLabel:hover{color:#d62728;border-bottom:1px solid #d62728}")

    def mousePressEvent(self, e): self.clicked.emit(self.key)


class BatteryTab(Tab):
    MAX_MOTORS = 4

    def __init__(self, p):
        super().__init__(p); self._busy = False
        root = QHBoxLayout(self); sp = QSplitter(Qt.Orientation.Horizontal); root.addWidget(sp)
        left = QWidget(); L = QVBoxLayout(left); sc = QScrollArea(); sc.setWidgetResizable(True); sc.setWidget(left); sp.addWidget(sc)
        # --- batarya
        g = QGroupBox("Batarya"); gl = QGridLayout(g)
        self.mah, self.volt = NumField("örn. 21000"), NumField("isteğe bağlı")
        self._row(gl, 0, "mah", "Kapasite (mAh)", self.mah); self._row(gl, 1, "volt", "Nominal gerilim (V)", self.volt); L.addWidget(g)
        # --- akımlar
        g = QGroupBox("Anlık (ortalama) çekilen akımlar – amper (A)"); self.cl = QGridLayout(g)
        self.mcount = QComboBox(); self.mcount.addItems([str(i) for i in range(1, self.MAX_MOTORS + 1)]); self.mcount.currentIndexChanged.connect(self._motor_vis)
        self.cl.addWidget(BLabel("motor", "Motor sayısı"), 0, 0); self.cl.addWidget(self.mcount, 0, 1)
        self.motors = [NumField("A") for _ in range(self.MAX_MOTORS)]; self.mlab = []
        for i, f in enumerate(self.motors):
            lb = BLabel("motor", f"Motor {i + 1} akımı (A)"); lb.clicked.connect(self.show_help); self.mlab.append(lb); self.cl.addWidget(lb, 1 + i, 0); self.cl.addWidget(f, 1 + i, 1)
        r = 1 + self.MAX_MOTORS
        self.aux, self.fc = NumField("A"), NumField("A")
        self._row(self.cl, r, "aux", "Yardımcı bilgisayar (A)", self.aux); self._row(self.cl, r + 1, "fc", "Uçuş kontrol kartı (A)", self.fc)
        lb = BLabel("other", "Diğer elektronikler (kendi adınızı verin)"); lb.clicked.connect(self.show_help); self.cl.addWidget(lb, r + 2, 0, 1, 2)
        self.ol = QVBoxLayout(); w = QWidget(); w.setLayout(self.ol); self.ol.setContentsMargins(0, 0, 0, 0); self.cl.addWidget(w, r + 3, 0, 1, 2); self.others = []
        add = QPushButton("+ Elektronik ekle"); add.clicked.connect(lambda: self.add_other()); self.cl.addWidget(add, r + 4, 0, 1, 2); L.addWidget(g)
        # --- güvenlik
        g = QGroupBox("Güvenlik (Safety)"); gl = QGridLayout(g); self.usable, self.sf = NumField(), NumField()
        self.usable.setValue(80); self.sf.setValue(1.2)
        self._row(gl, 0, "usable", "Kullanılabilir kapasite (%)", self.usable); self._row(gl, 1, "sf", "Güvenlik faktörü (SF ≥ 1)", self.sf); L.addWidget(g)
        self.go = QPushButton("Uçuş süresini hesapla"); self.go.clicked.connect(self.calc); L.addWidget(self.go); L.addStretch()
        # --- sağ
        right = QWidget(); R = QVBoxLayout(right); self.res = QTextBrowser(); self.res.setHtml("<i>Değerleri girip <b>Uçuş süresini hesapla</b>'ya basın.</i>")
        self.info = QTextBrowser(); self.info.setHtml(GLOSSARY); R.addWidget(self.res, 3); R.addWidget(self.info, 4); sp.addWidget(right); sp.setSizes([520, 620])
        self.add_other("Kamera"); self._motor_vis()
        for f in [self.mah, self.volt, self.aux, self.fc, self.usable, self.sf, *self.motors]: f.textChanged.connect(self._store)
        self.mcount.currentIndexChanged.connect(self._store); self._default = self.state()

    def _row(self, gl, r, key, text, field):
        lb = BLabel(key, text); lb.clicked.connect(self.show_help); gl.addWidget(lb, r, 0); gl.addWidget(field, r, 1); field.focused.connect(lambda k=key: self.show_help(k))

    def show_help(self, key):
        self.info.setHtml(f"<h3 style='color:#1f3b66'>{key.upper()}</h3><p>{TIPS.get(key, '')}</p><hr>" + GLOSSARY)

    def _motor_vis(self):
        n = int(self.mcount.currentText())
        for i in range(self.MAX_MOTORS): self.motors[i].setVisible(i < n); self.mlab[i].setVisible(i < n)

    def add_other(self, name="", amps=None):
        row = QWidget(); h = QHBoxLayout(row); h.setContentsMargins(0, 0, 0, 0); nm = QLineEdit(name); nm.setPlaceholderText("Ad (örn. Kamera)"); a = NumField("A")
        if amps is not None: a.setValue(amps)
        rm = QPushButton("×"); rm.setFixedWidth(28); h.addWidget(nm, 3); h.addWidget(a, 2); h.addWidget(QLabel("A")); h.addWidget(rm)
        ent = (row, nm, a); self.others.append(ent); self.ol.addWidget(row)
        rm.clicked.connect(lambda: self._rm(ent)); nm.textChanged.connect(self._store); a.textChanged.connect(self._store); self._store()

    def _rm(self, ent):
        if ent in self.others: self.others.remove(ent); ent[0].setParent(None); ent[0].deleteLater(); self._store()

    # ---- durum (proje JSON'una yazılır)
    @staticmethod
    def _v(f):
        try: return f.value()
        except Exception: return None

    def state(self):
        return dict(mah=self.mah.text(), volt=self.volt.text(), nm=int(self.mcount.currentText()), motors=[f.text() for f in self.motors], aux=self.aux.text(), fc=self.fc.text(),
                    others=[[nm.text(), a.text()] for _, nm, a in self.others], usable=self.usable.text(), sf=self.sf.text())

    def _store(self, *_):
        if not self._busy: self.p.extras["batt"] = self.state()

    def apply(self, d):
        self._busy = True
        try:
            self.mah.setText(d.get("mah", "")); self.volt.setText(d.get("volt", "")); self.mcount.setCurrentIndex(max(0, min(self.MAX_MOTORS - 1, d.get("nm", 1) - 1)))
            for f, t in zip(self.motors, d.get("motors", [])): f.setText(t)
            self.aux.setText(d.get("aux", "")); self.fc.setText(d.get("fc", "")); self.usable.setText(d.get("usable", "80")); self.sf.setText(d.get("sf", "1.2"))
            for ent in list(self.others): self._rm(ent)
            for n, a in d.get("others", []): self.add_other(n); self.others[-1][2].setText(a)
            self._motor_vis()
        finally: self._busy = False

    def refresh(self):
        d = self.p.extras.get("batt") or self._default            # proje temizlenince form da varsayılana döner
        if d != self.state(): self.apply(d)

    # ---- hesap
    def loads(self):
        n = int(self.mcount.currentText()); L = []
        for i in range(n):
            v = self._v(self.motors[i])
            if v is not None: L.append((f"Motor {i + 1}", v))
        for nm, f in (("Yardımcı bilgisayar", self.aux), ("Uçuş kontrol kartı", self.fc)):
            v = self._v(f)
            if v is not None: L.append((nm, v))
        for k, (_, nm, a) in enumerate(self.others):
            v = self._v(a)
            if v is not None: L.append((nm.text().strip() or f"Elektronik {k + 1}", v))
        return L

    def calc(self):
        try:
            mah, us, sf = self._v(self.mah), self._v(self.usable), self._v(self.sf)
            if us is None or sf is None: raise ValueError("Kullanılabilir kapasite ve güvenlik faktörü boş bırakılamaz")
            r = batt.flight_time(mah, self.loads(), us / 100.0, sf, self._v(self.volt))
        except ValueError as ex:
            self.res.setHtml(f"<p style='color:#b00020'><b>Hesaplanamadı:</b> {ex}</p>"); return None
        self.res.setHtml(self.html(r, us, sf)); return r

    @staticmethod
    def html(r, us, sf):
        rows = "".join(f"<tr><td>{n}</td><td align='right'>{a:.2f} A</td><td align='right'>%{s:.0f}</td></tr>" for n, a, s in r["share"])
        wh = f" · enerji ≈ {r['wh']:.0f} Wh" if r["wh"] else ""
        return (f"<h3 style='color:#1f3b66'>Uçuş süresi</h3>"
                f"<p style='font-size:15px'><b style='color:#1a7f37'>Güvenli süre: {r['t_safe_min']:.1f} dk</b><br>"
                f"Kullanılabilir kapasiteyle (%{us:g}): {r['t_usable_min']:.1f} dk &nbsp;|&nbsp; Teorik (tüm kapasite): {r['t_ideal_min']:.1f} dk</p>"
                f"<p>Toplam akım <b>{r['I']:.2f} A</b> · kapasite {r['C_ah']:.1f} Ah{wh} · ortalama {r['c_rate']:.2f}C · SF {sf:g}</p>"
                f"<table cellspacing='4'><tr><th align='left'>Bileşen</th><th>Akım</th><th>Pay</th></tr>{rows}</table>")
