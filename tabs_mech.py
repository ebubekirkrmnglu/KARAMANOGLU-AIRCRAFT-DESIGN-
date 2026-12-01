"""12 – Mekanik: kanat yüklemesi, RC dayanımı (yük senaryosu + çok borulu lonjeron). Ağırlık/alan/hız diğer sekmelerden okunur; tüm birimler SI."""
from __future__ import annotations
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (QWidget, QHBoxLayout, QVBoxLayout, QGridLayout, QLabel, QComboBox, QGroupBox, QTextBrowser, QTableWidget, QTableWidgetItem, QHeaderView,
                             QTabWidget, QPushButton)
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from core import total_mass
from widgets import NumField
from tabs_input import Tab
import mech
import help_mech as H

TUBE_COLS = [("Boru adı", None), ("Adet", "count"), ("Dış çap (m)", "od"), ("Et kalınlığı (m)", "wall"), ("Malzeme", "mat"), ("E (GPa)", "E"), ("σ_u (MPa)", "su"), ("Başlangıç y₀ (m)", "y0"), ("Bitiş y₁ (m)", "y1")]
HTML_OF = {"wl": H.WL_HTML, "stall": H.STALL_HTML, "target": H.TARGET_HTML, "clmax": H.CLMAX_HTML, "scen": H.SCEN_HTML, "n": H.SCEN_HTML, "sf": H.SF_HTML, "rf": H.TUBES_HTML, "tubes": H.TUBES_HTML}


class MLabel(QLabel):
    """Üstüne gelince ipucu, tıklayınca ayrıntılı açıklama."""
    clicked = pyqtSignal(str)

    def __init__(self, key: str, text: str):
        super().__init__(text); self.key = key; self.setToolTip(H.TIPS.get(key, "")); self.setCursor(Qt.CursorShape.PointingHandCursor); self.setWordWrap(True)
        self.setStyleSheet("QLabel{color:#1f3b66;border-bottom:1px dotted #1f3b66}QLabel:hover{color:#d62728;border-bottom:1px solid #d62728}")

    def mousePressEvent(self, e): self.clicked.emit(self.key)


class MechCanvas(FigureCanvasQTAgg):
    def __init__(self):
        self.fig = Figure(figsize=(7, 3.6)); super().__init__(self.fig)

    def draw_all(self, wl, res, b2):
        import matplotlib
        with matplotlib.rc_context({"font.size": 7.5, "axes.titlesize": 8.5}): self._draw(wl, res, b2)

    def _draw(self, wl, res, b2):
        self.fig.clear(); a, b = self.fig.subplots(1, 2)
        for i, (n, lo, hi, _) in enumerate(mech.WL_BANDS): a.barh(i, hi - lo, left=lo, color=f"C{i}", alpha=.55); a.text(hi + .2, i, n, va="center", fontsize=7)
        a.axvline(wl, color="k", lw=2); a.text(wl, len(mech.WL_BANDS) - .35, f"{wl:.2f}", ha="center", fontsize=8, fontweight="bold"); a.set_yticks([]); a.set_xlabel("W/S (kg/m²)"); a.set_title("Kanat yüklemesi", fontsize=8.5); a.set_xlim(0, 17)
        if res:
            b.plot(res["y"], res["M"], label="M(y) (N·m)"); b.set_xlabel("y: merkezden uca (m)"); b.set_ylabel("Eğilme momenti (N·m)"); b.grid(alpha=.3)
            if res["uncovered_from"] is not None: b.axvspan(res["uncovered_from"], b2, color="r", alpha=.15)
            c = b.twinx(); c.plot(res["y"], [w for w in res["w"]], "r--"); c.set_ylabel("Sehim (m)", color="r"); b.set_title(f"En düşük RF = {res['rf']:.2f}", fontsize=8.5)
        self.fig.set_layout_engine("constrained"); self.draw_idle()


class MechTab(Tab):
    def __init__(self, p):
        super().__init__(p); self._seeded = False; self.res = None; self.last = {}
        root = QHBoxLayout(self); left = QVBoxLayout()
        box = QGroupBox("Veriler (diğer sekmelerden)"); gb = QVBoxLayout(box); self.info = QLabel("—"); self.info.setWordWrap(True); gb.addWidget(self.info); left.addWidget(box)
        b2 = QGroupBox("Hedef ve yük"); g = QGridLayout(b2)
        self.target, self.clmax = NumField("kg/m² (isteğe bağlı)"), NumField("1.2 kullanılır")
        self.lbl_t, self.lbl_c = MLabel("target", "Hedef kanat yüklemesi (kg/m²)"), MLabel("clmax", "CLmax (kanat)")
        g.addWidget(self.lbl_t, 0, 0); g.addWidget(self.target, 0, 1); g.addWidget(self.lbl_c, 1, 0); g.addWidget(self.clmax, 1, 1); left.addWidget(b2)
        b3 = QGroupBox("RC dayanımı (yük koşulu)"); g3 = QGridLayout(b3); self.scen = QComboBox(); [self.scen.addItem(n, v) for n, v in mech.SCENARIOS]; self.scen.addItem("Özel (n'yi elle girin)", None); self.scen.setCurrentIndex(2)
        self.nf, self.sf = NumField(), NumField(); self.nf.setText("4"); self.sf.setText("1.5")
        self.lbl_s, self.lbl_n, self.lbl_sf = MLabel("scen", "Uçuş senaryosu"), MLabel("n", "Yük faktörü n"), MLabel("sf", "Güvenlik katsayısı")
        for r, (l, w) in enumerate(((self.lbl_s, self.scen), (self.lbl_n, self.nf), (self.lbl_sf, self.sf))): g3.addWidget(l, r, 0); g3.addWidget(w, r, 1)
        left.addWidget(b3); left.addStretch(); lw = QWidget(); lw.setLayout(left); lw.setFixedWidth(340); root.addWidget(lw)
        right = QVBoxLayout(); root.addLayout(right, 1); top = QHBoxLayout()
        self.lbl_wl, self.lbl_st, self.lbl_rf = MLabel("wl", "Kanat yüklemesi"), MLabel("stall", "Stall hızı"), MLabel("rf", "Rezerv faktörü (RF)")
        self.val_wl, self.val_st, self.val_rf = QLabel("—"), QLabel("—"), QLabel("—")
        for l, v in ((self.lbl_wl, self.val_wl), (self.lbl_st, self.val_st), (self.lbl_rf, self.val_rf)): v.setStyleSheet("font-size:15px;font-weight:bold"); top.addWidget(l); top.addWidget(v); top.addSpacing(18)
        top.addStretch(); right.addLayout(top); self.tabs = QTabWidget(); right.addWidget(self.tabs, 1)
        self.canvas = MechCanvas(); self.adv = QTextBrowser(); w1 = QWidget(); v1 = QVBoxLayout(w1); v1.addWidget(self.canvas, 2); v1.addWidget(self.adv, 1)
        self.tt = QTableWidget(0, len(TUBE_COLS)); self.tt.setHorizontalHeaderLabels([c[0] for c in TUBE_COLS]); self.tt.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.tt.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        for j, (_, k) in enumerate(TUBE_COLS): self.tt.horizontalHeaderItem(j).setToolTip(H.TIPS.get(k, "Borunun adı (istediğiniz gibi)") if k else "Borunun adı")
        self.tt.horizontalHeader().sectionClicked.connect(lambda j: self._explain("tubes")); self.rt = QTableWidget(0, 7)
        self.rt.setHorizontalHeaderLabels(["Boru", "Boy (m)", "Maks. σ (MPa)", "İzinli σ (MPa)", "RF", "Kütle (kg)", "Durum"]); self.rt.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        bar = QHBoxLayout(); ba, bd = QPushButton("Boru ekle"), QPushButton("Seçili boruyu sil"); bar.addWidget(ba); bar.addWidget(bd); bar.addStretch()
        self.tnote = QLabel(); self.tnote.setWordWrap(True); w2 = QWidget(); v2 = QVBoxLayout(w2)
        ql = MLabel("tubes", "Kaç boru kullanıyorsunuz, nereden nereye (merkezden metre) ve hangi özellikte? Satırları kendi borularınıza göre düzenleyin (tıklayınca açıklama).")
        v2.addWidget(ql); v2.addLayout(bar); v2.addWidget(self.tt, 2); v2.addWidget(QLabel("<b>Sonuçlar</b>")); v2.addWidget(self.rt, 2); v2.addWidget(self.tnote)
        self.explain = QTextBrowser(); self.explain.setHtml(H.WL_HTML)
        self.tabs.addTab(w1, "Özet ve öneri"); self.tabs.addTab(w2, "Lonjeron boruları"); self.tabs.addTab(self.explain, "Açıklama")
        for l in (self.lbl_wl, self.lbl_st, self.lbl_rf, self.lbl_t, self.lbl_c, self.lbl_s, self.lbl_n, self.lbl_sf, ql): l.clicked.connect(self._explain)
        for w in (self.target, self.clmax, self.nf, self.sf): w.editingFinished.connect(self.refresh)
        self.scen.currentIndexChanged.connect(self._scen); ba.clicked.connect(lambda: (self.add_tube(), self.refresh())); bd.clicked.connect(self._del); self.tt.cellChanged.connect(lambda *_: self.refresh())

    # ------------------------------------------------------------ yardımcılar
    def _explain(self, key):
        self.explain.setHtml(HTML_OF.get(key, H.WL_HTML)); self.tabs.setCurrentIndex(2)

    def _scen(self):
        v = self.scen.currentData()
        if v is not None: self.nf.setText(f"{v:g}")
        self.refresh()

    def add_tube(self, name=None, count=1, od=0.016, wall=0.001, mat="Karbon tüp (CFRP)", y0=0.0, y1=1.0):
        t = self.tt; r = t.rowCount(); t.blockSignals(True); t.insertRow(r)
        E, su, rho = mech.MATERIALS[mat]; cb = QComboBox(); cb.addItems(list(mech.MATERIALS)); cb.setCurrentText(mat); cb.setToolTip(H.TIPS["mat"])
        vals = [name or f"Boru {r + 1}", f"{count}", f"{od:g}", f"{wall:g}", None, f"{E:g}", f"{su:g}", f"{y0:g}", f"{y1:g}"]
        for j, v in enumerate(vals):
            if v is not None: t.setItem(r, j, QTableWidgetItem(v))
        t.setCellWidget(r, 4, cb); cb.currentTextChanged.connect(lambda m, row=r: self._mat(cb, m)); t.blockSignals(False)

    def _mat(self, cb, m):
        for r in range(self.tt.rowCount()):
            if self.tt.cellWidget(r, 4) is cb:
                E, su, _ = mech.MATERIALS[m]; self.tt.blockSignals(True); self.tt.item(r, 5).setText(f"{E:g}"); self.tt.item(r, 6).setText(f"{su:g}"); self.tt.blockSignals(False)
        self.refresh()

    def _del(self):
        r = self.tt.currentRow()
        if r >= 0: self.tt.removeRow(r); self.refresh()

    def read_tubes(self):
        out = []
        for r in range(self.tt.rowCount()):
            g = lambda j: (self.tt.item(r, j).text().strip().replace(",", ".") if self.tt.item(r, j) else "")
            name = g(0) or f"Boru {r + 1}"
            try: v = dict(name=name, count=int(float(g(1))), od=float(g(2)), wall=float(g(3)), E=float(g(5)), su=float(g(6)), y0=float(g(7)), y1=float(g(8)))
            except ValueError: raise ValueError(f"'{name}' satırında boş veya geçersiz sayı var.")
            v["rho"] = mech.MATERIALS[self.tt.cellWidget(r, 4).currentText()][2]; out.append(v)
        return out

    def inputs(self):
        ac, ex = self.p.ac, self.p.extras
        if ac is None: return None
        m = total_mass(self.p.eq) if self.p.eq else (ex.get("w_design") or 0)
        return (m, ac.wing_area, ac.span, ex.get("v_design")) if m else None

    # ------------------------------------------------------------ yenile
    def refresh(self):
        d = self.inputs()
        if d is None: self.info.setText("<span style='color:#a05a00'>Kütle ve kanat verisi yok: sekme 2 ve 4'ü doldurun.</span>"); self.res = None; return
        m, S, b, V = d
        if not self._seeded:
            self._seeded = True; self.add_tube("Boru 1 (Ø16)", 1, 0.016, 0.001, "Karbon tüp (CFRP)", 0.0, b / 2); self.add_tube("Boru 2 (Ø12)", 1, 0.012, 0.001, "Karbon tüp (CFRP)", 0.0, b / 4)
        try:
            n, sf = self.nf.value() or 4.0, self.sf.value() or 1.5; cm = self.clmax.value(); clmax = cm or 1.2; tw = self.target.value()
            wl = mech.wing_loading(m, S); vs = mech.stall_speed(m, S, clmax)
        except Exception as ex: self.info.setText(f"<span style='color:#b00020'>{ex}</span>"); return
        res, err = None, ""
        try: res = mech.multi_beam(m, b, self.read_tubes(), n, sf)
        except ValueError as ex: err = str(ex)
        self.res = res; self.last = dict(wl=wl, vs=vs, clmax=clmax)
        self.info.setText(f"Kütle {m:.3f} kg · S = {S:.4f} m² · b = {b:.3f} m · V = {V if V else '—'} m/s<br>CLmax = {clmax:.2f} ({'sizin girdiğiniz' if cm else 'varsayılan, girmediniz'})")
        pos = [x[0] for x in mech.position(wl["kg_m2"]) if x[4]]
        self.val_wl.setText(f"{wl['kg_m2']:.2f} kg/m²"); self.val_wl.setToolTip(f"{wl['N_m2']:.1f} N/m² · {pos[0] + ' yükleme' if pos else 'bant dışı'}")
        self.val_st.setText(f"{vs:.1f} m/s"); self.val_rf.setText(f"{res['rf']:.2f}" if res else "—")
        self.val_rf.setStyleSheet("font-size:15px;font-weight:bold;color:" + ("#1a7f37" if res and res["ok"] else "#b00020"))
        lines = mech.advice(m, S, tw, V, clmax)
        if res:
            lines.append(f"Kök eğilme momenti {res['M_root']:.1f} N·m (n = {n:g}); en düşük RF = {res['rf']:.2f}; uç sehimi {res['tip']:.3f} m (yarı açıklığın %{res['tip_pct']:.1f}'i); boru kütlesi toplam {res['mass']:.3f} kg.")
            if res["uncovered"]: lines.append(f"✘ y = {res['uncovered_from']:.2f} m'den uca kadar HİÇ boru yok ama orada hâlâ eğilme momenti var: boru bitişini uzatın veya boru ekleyin.")
            lines.append("✔ Dayanım yeterli." if res["ok"] else "✘ Dayanım yetersiz: dış çap/et kalınlığını artırın, daha sert malzeme/ek boru kullanın ya da n'yi düşürün.")
        elif err: lines.append(f"<span style='color:#b00020'>Boru verisi: {err}</span>")
        self.adv.setHtml("<ul>" + "".join(f"<li>{l}</li>" for l in lines) + "</ul><p><i>Ön boyutlandırma; burulma, burkulma ve bağlantılar dahil değildir.</i></p>")
        self.canvas.draw_all(wl["kg_m2"], res, b / 2); self._fill_results(res, err)

    def _fill_results(self, res, err):
        t = self.rt; t.setRowCount(len(res["tubes"]) if res else 0); self.tnote.setText(f"<span style='color:#b00020'>{err}</span>" if err else "")
        if not res: return
        for i, r in enumerate(res["tubes"]):
            vals = [r["name"], f"{r['length']:.3f}", f"{r['sigma']:.1f}", f"{r['sigma_allow']:.1f}", f"{r['rf']:.2f}", f"{r['mass']:.3f}", "yeterli" if r["ok"] else "YETERSİZ"]
            for j, v in enumerate(vals):
                it = QTableWidgetItem(v); it.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                if j == 6 and not r["ok"]: it.setForeground(Qt.GlobalColor.darkRed)
                t.setItem(i, j, it)
