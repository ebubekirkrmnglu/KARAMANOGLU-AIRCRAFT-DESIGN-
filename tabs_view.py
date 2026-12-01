"""Görünüm/analiz sekmeleri: Dashboard, Longitudinal, Lateral, NP&SM, Automatic Balancing, Results, Report."""
from __future__ import annotations
from PyQt6.QtCore import Qt
from matplotlib.backends.backend_qtagg import NavigationToolbar2QT, FigureCanvasQTAgg
from matplotlib.figure import Figure
from PyQt6.QtWidgets import (QCheckBox, QWidget, QHBoxLayout, QVBoxLayout, QGridLayout, QLabel, QPushButton, QTextEdit, QTextBrowser, QComboBox, QTableWidget,
                             QTableWidgetItem, QHeaderView, QDoubleSpinBox, QMessageBox, QFileDialog, QGroupBox, QAbstractItemView)
from core import suggest, apply_moves, ValidationError, G
from analysis import COLOR_HEX
from widgets import LevelGauge, BalanceCanvas, NumField, ThreeViewCanvas
from tabs_input import Tab
import report


class DashboardTab(Tab):
    def __init__(self, p):
        super().__init__(p); lay = QVBoxLayout(self)
        self.gl, self.gt = LevelGauge("long"), LevelGauge("lat"); lay.addWidget(self.gl); lay.addWidget(self.gt)
        row = QHBoxLayout(); self.cards = {}
        for k in ("Toplam kütle", "CG (X)", "Yanal CG (Y)", "Neutral Point", "Static Margin"):
            b = QGroupBox(k); v = QVBoxLayout(b); l = QLabel("—"); l.setStyleSheet("font-size:16px;font-weight:bold"); l.setAlignment(Qt.AlignmentFlag.AlignCenter)
            v.addWidget(l); self.cards[k] = l; b.setMaximumHeight(80); row.addWidget(b)
        lay.addLayout(row); self.check = QLabel(); self.check.setWordWrap(True); lay.addWidget(self.check)
        self.warn = QLabel(); self.warn.setWordWrap(True); lay.addWidget(self.warn); lay.addStretch()

    def refresh(self):
        an = self.p.analysis(); self.gl.refresh(an); self.gt.refresh(an); c = self.cards
        c["Toplam kütle"].setText(f"{an['mass']:.3f} kg" if "mass" in an else "—")
        c["CG (X)"].setText(f"{an['cg'][0]:.4f} m" if "cg" in an else "—")
        c["Yanal CG (Y)"].setText(f"{an['cg'][1]:.5f} m" if "cg" in an else "—")
        c["Neutral Point"].setText(f"{an['np']['x_np']:.4f} m" if "np" in an else "veri eksik")
        c["Static Margin"].setText(f"%{an['sm']['sm_percent']:.1f}" if "sm" in an else "—")
        ok = lambda b: "✔" if b else "✘"
        self.check.setText(f"<b>Aşamalar:</b> {ok(self.p.ac)} Geometri &nbsp; {ok(self.p.aero.a_w is not None and self.p.aero.x_ac_t is not None)} Aerodinamik "
                           f"&nbsp; {ok(self.p.lim)} Sınırlar &nbsp; {ok(self.p.eq)} Ekipman &nbsp; {ok('np' in an)} NP/SM")
        w = [f"⚠ {m}" for m in an["missing"] + an["errors"]]
        self.warn.setText("<br>".join(w) if w else "Tüm analizler güncel. (CG'nin izinli aralıkta olması uçuşa elverişlilik kanıtı değildir.)")


class _BalanceTab(Tab):
    MODE, AX = "side", "x"

    def __init__(self, p):
        super().__init__(p); lay = QHBoxLayout(self); self.canvas = BalanceCanvas(p, self.MODE)
        left = QVBoxLayout(); self.toolbar = NavigationToolbar2QT(self.canvas, self); self.canvas.toolbar = self.toolbar
        left.addWidget(self.toolbar); left.addWidget(self.canvas); lay.addLayout(left, 4)
        side = QVBoxLayout(); self.gauge = LevelGauge("long" if self.MODE == "side" else "lat"); self.gauge.setMinimumWidth(360); side.addWidget(self.gauge)
        self.info = QLabel(); self.info.setWordWrap(True); self.info.setTextFormat(Qt.TextFormat.RichText); side.addWidget(self.info)
        self.name = QLabel("Ekipman seçilmedi (tuvalde tıklayın; sürükleyerek taşıyın)"); self.spin = QDoubleSpinBox(); self.spin.setRange(-5000, 5000)
        self.spin.setDecimals(1); self.spin.setSuffix(f" mm  ({self.AX.upper()})"); self.spin.setEnabled(False); self.spin.valueChanged.connect(self._spin)
        side.addWidget(self.name); side.addWidget(self.spin); self.msg = QLabel(); self.msg.setWordWrap(True); side.addWidget(self.msg); side.addStretch()
        lay.addLayout(side, 2); self.canvas.selected.connect(self._select); self.canvas.message.connect(self.msg.setText)

    def _select(self, i):
        e = self.p.eq[i]; self.name.setText(f"Seçili: <b>{e.name}</b>" + (" (SABİT)" if e.fixed else "")); self.name.setTextFormat(Qt.TextFormat.RichText)
        self.spin.blockSignals(True); self.spin.setValue(getattr(e, self.AX) * 1e3); self.spin.blockSignals(False); self.spin.setEnabled(not e.fixed)

    def _spin(self, v):
        i = self.canvas.sel
        if i is None or i >= len(self.p.eq): return
        try: self.p.update_equipment(i, **{self.AX: v * 1e-3})
        except ValidationError as ex: self.msg.setText(str(ex))

    def refresh(self):
        an = self.p.analysis(); self.canvas.redraw(); self.gauge.refresh(an); i = self.canvas.sel
        if i is not None and i < len(self.p.eq):
            self.spin.blockSignals(True); self.spin.setValue(getattr(self.p.eq[i], self.AX) * 1e3); self.spin.blockSignals(False)
        self.info.setText(self._info(an))


class LongitudinalTab(_BalanceTab):
    MODE, AX = "side", "x"

    def _info(self, an):
        if "cg" not in an: return "Ekipman/geometri eksik."
        t = f"<b>Toplam kütle:</b> {an['mass']:.3f} kg<br><b>X_CG:</b> {an['cg'][0]:.4f} m"
        if "np" in an: t += f"<br><b>X_NP:</b> {an['np']['x_np']:.4f} m<br><b>SM:</b> %{an['sm']['sm_percent']:.2f} ({an['sm']['state']})"
        if "longitudinal" in an: t += f"<br><b>Durum:</b> <span style='color:{COLOR_HEX[an['longitudinal']['color']]}'>{an['longitudinal']['label']}</span>"
        return t + ("<br><i>" + "; ".join(an["missing"]) + "</i>" if an["missing"] else "")


class LateralTab(_BalanceTab):
    MODE, AX = "top", "y"

    def __init__(self, p):
        super().__init__(p); z = QCheckBox("Gövdeye yakınlaştır (dar yanal CG bandını görmek için)"); z.toggled.connect(self._zoom)
        self.layout().itemAt(1).layout().insertWidget(0, z)

    def _zoom(self, on): self.canvas.zoom = on; self.canvas.redraw()

    def _info(self, an):
        if "lateral" not in an: return "Ekipman/geometri eksik."
        l = an["lateral"]
        t = (f"<b>Y_CG:</b> {l['y_cg']:.5f} m ({l['heavy_side']})<br><b>Sol:</b> {l['mass_left']:.3f} kg, {l['moment_left']:.3f} N·m<br>"
             f"<b>Sağ:</b> {l['mass_right']:.3f} kg, {l['moment_right']:.3f} N·m<br><b>Yanal moment (net):</b> {l['net_moment']:+.3f} N·m (+ sağ)")
        if "lateral_status" in an: t += f"<br><b>Durum:</b> <span style='color:{COLOR_HEX[an['lateral_status']['color']]}'>{an['lateral_status']['label']}</span>"
        return t


class SMScale(FigureCanvasQTAgg):
    """Renkli Static Margin ölçeği: bölgeler kullanıcının SM sınırlarından, işaretçi mevcut SM'den gelir."""
    def __init__(self):
        self.fig = Figure(figsize=(8, 1.9)); super().__init__(self.fig); self.setMinimumHeight(150)

    def draw_scale(self, sm, lim):
        import matplotlib
        with matplotlib.rc_context({"font.size": 7.5}): self._draw(sm, lim)

    def _draw(self, sm, lim):
        f = self.fig; f.clear(); ax = f.add_axes([0.04, 0.34, 0.92, 0.36])
        if sm is None or lim is None: ax.axis("off"); ax.text(0.5, 0.5, "SM hesaplanamadı (veri eksik)", ha="center"); self.draw_idle(); return
        a0, a1, t0, t1 = (lim.sm_allow_min * 100, lim.sm_allow_max * 100, lim.sm_target_min * 100, lim.sm_target_max * 100); v = sm * 100
        lo, hi = min(-10.0, v - 4), max(a1 + 10, v + 4)
        zones = [(lo, 0, "#d62728", "KARARSIZ\n(SM<0)"), (0, a0, "#ff9f1c", "sınırda"), (a0, t0, "#f3e34a", "kabul"), (t0, t1, "#35b44a", "HEDEF"), (t1, a1, "#f3e34a", "kabul"), (a1, hi, "#ff9f1c", "çok kararlı\n(burun ağır)")]
        for x0, x1, c, t in zones:
            ax.axvspan(x0, x1, color=c, alpha=.85); 
            if x1 - x0 > 3: ax.text((x0 + x1) / 2, 0.5, t, ha="center", va="center", fontsize=7, transform=ax.get_xaxis_transform())
        ax.axvline(v, color="k", lw=2.5); ax.annotate(f"SM = %{v:.1f}", (v, 1.0), xytext=(0, 12), textcoords="offset points", xycoords=ax.get_xaxis_transform(), ha="center", fontweight="bold", fontsize=9)
        ax.set_xlim(lo, hi); ax.set_yticks([]); ax.set_xlabel("Static Margin (SM) — % MAC     ← CG arkada (kuyruk ağır)  |  CG önde (burun ağır) →", fontsize=7.5); self.draw_idle()


def sm_verdict(sm, lim):
    """(renk, başlık, açıklama) — sözel yorum, sınırlar kullanıcıdan."""
    v = sm * 100; a0, a1, t0, t1 = lim.sm_allow_min * 100, lim.sm_allow_max * 100, lim.sm_target_min * 100, lim.sm_target_max * 100
    if v < 0: return "#d62728", "KARARSIZ", f"SM negatif (%{v:.1f}): CG, neutral point'in ARKASINDA. Burun yukarı kalkınca uçak bunu kendi düzeltemez, daha da kalkar; uçmak çok zor/tehlikeli. CG'yi öne alın."
    if v < a0: return "#ff9f1c", "SINIRDA (neredeyse nötr)", f"SM %{v:.1f}; izin verilen alt sınır %{a0:.1f}. Uçak çok az kararlı: pitch aşırı hassas, rüzgârda ve manevrada savrulur. CG'yi öne alın."
    if v < t0: return "#d4c200", "KABUL EDİLEBİLİR (kuyruk ağırlıklı taraf)", f"SM %{v:.1f}: izinli bölgede ama hedefin (%{t0:.1f}–%{t1:.1f}) gerisinde. Uçar, fakat çevik/hassas; mümkünse CG'yi biraz öne alın."
    if v <= t1: return "#2e9d3f", "HEDEFTE (ideal)", f"SM %{v:.1f}: seçtiğiniz hedef aralığın (%{t0:.1f}–%{t1:.1f}) içinde. Pitch kararlı ve kontrol edilebilir."
    if v <= a1: return "#d4c200", "KABUL EDİLEBİLİR (burun ağırlıklı taraf)", f"SM %{v:.1f}: hedefin üstünde. Çok kararlı, ama manevra zayıflar, trim için daha fazla elevatör gerekir. CG'yi biraz arkaya alabilirsiniz."
    return "#ff9f1c", "ÇOK KARARLI (burun çok ağır)", f"SM %{v:.1f} > izinli üst sınır %{a1:.1f}: kalkışta/inişte burun kaldırmak için büyük elevatör gerekir, stall hızı artar. CG'yi arkaya alın."


class NPTab(Tab):
    def __init__(self, p):
        super().__init__(p); lay = QVBoxLayout(self); self.scale = SMScale(); self.scale.setMaximumHeight(165); lay.addWidget(self.scale); self.verdict = QLabel(); self.verdict.setWordWrap(True); lay.addWidget(self.verdict); self.t = QTextBrowser(); lay.addWidget(self.t, 1)

    def refresh(self):
        an, ac, ae, lim = self.p.analysis(), self.p.ac, self.p.aero, self.p.lim
        h = ["<h2>Neutral Point (NP) ve Static Margin (SM)</h2>",
             "<h3>1) Önce kavramlar</h3><ul>"
             "<li><b>CG (Center of Gravity, ağırlık merkezi):</b> uçağın tüm parçalarının ağırlığının bileşkesinin etki ettiği nokta. Bataryayı öne/arkaya taşıyınca CG kayar. Sizin kontrol ettiğiniz şey budur.</li>"
             "<li><b>NP (Neutral Point, nötr nokta):</b> CG'nin bu noktada olması durumunda uçak pitch'te <i>tam nötr</i> olur: burun yukarı-aşağı bozulunca ne geri döner ne kaçar. NP uçağın şekline (kanat, kuyruk büyüklüğü, kuyruk kolu) bağlıdır, yükleme ile değişmez. 'CG, NP'nin önünde olmalı' kuralı buradan gelir. (MIT 16.885: 'boylamsal statik kararlılık için CG her zaman neutral point'in önünde olmalıdır'.)</li>"
             "<li><b>SM (Static Margin, statik marjin):</b> CG ile NP arasındaki mesafenin MAC'a oranı: <b>SM = (X_NP − X_CG) / MAC</b>. Pozitif ve büyük SM = daha kararlı; SM = 0 nötr; negatif = kararsız. MIT 16.01 küçük RC uçaklar için <b>+0.05 … +0.15 (%5–%15)</b> önerir. Çok büyük SM güvenlidir ama kontrolü ağırlaştırır (büyük trim değişimi, kötü manevra).</li></ul>",
             "<p><b>Benzetme:</b> NP, bir sallanan tahtanın dayandığı çubuk gibidir; CG bu çubuğun ÖNÜNDE kalırsa tahta ‘kendini toparlar’. SM, çubuğa ne kadar uzak olduğunuzdur.</p>"]
        if "np" in an and lim is not None:
            n, s = an["np"], an["sm"]; xcg = an["cg"][0]; col, tit, txt = sm_verdict(s["sm"], lim)
            k = ae.eta_t * ae.a_t * (1 - ae.deps_dalpha) * ac.htail_area / ac.wing_area
            h += ["<h3>2) NP nasıl hesaplanıyor? (sizin sayılarınızla)</h3>",
                  "<p>Kanat ve kuyruk birer 'kaldırma yayıdır'. Kanadın aerodinamik merkezi (AC) ve kuyruğun AC'si, her birinin lift eğimiyle (CLα) ağırlıklandırılarak birleştirilir:</p>"
                  "<p><code>NP = ( a_w · X_AC,kanat + k · X_AC,kuyruk ) / ( a_w + k )</code>,&nbsp; <code>k = η_t · a_t · (1 − dε/dα) · S_t / S_w</code></p><ul>"
                  f"<li>a_w = {ae.a_w:.3f} 1/rad (kanat CLα), a_t = {ae.a_t:.3f} 1/rad (kuyruk CLα)</li>"
                  f"<li>η_t = {ae.eta_t:.2f} (kuyruk dinamik basınç oranı), dε/dα = {ae.deps_dalpha:.3f} (kanadın kuyruğa verdiği downwash; kuyruk etkisini azaltır)</li>"
                  f"<li>S_t/S_w = {ac.htail_area:.4f}/{ac.wing_area:.4f} m² → <b>k = {k:.3f}</b> (kuyruğun 'ağırlığı': büyüdükçe NP arkaya gider)</li>"
                  f"<li>X_AC,kanat = {ae.x_ac_w:.4f} m, X_AC,kuyruk = {ae.x_ac_t:.4f} m (burun ucundan)</li>"
                  f"<li>Kanat+kuyruk NP = <b>{n['x_np_wing_tail']:.4f} m</b>; gövde katkısı {n['x_np']-n['x_np_wing_tail']:+.4f} m (gövde NP'yi öne iter) → <b>X_NP = {n['x_np']:.4f} m</b></li></ul>",
                  f"<p>Ağırlık verilerinizden <b>X_CG = {xcg:.4f} m</b>, <b>MAC = {ac.mac:.4f} m</b>.<br><code>SM = (X_NP − X_CG)/MAC = ({n['x_np']:.4f} − {xcg:.4f}) / {ac.mac:.4f} = {s['sm']:.4f}</code> = <b>%{s['sm_percent']:.1f}</b> MAC</p>",
                  f"<h3>3) Sonucunuz ne anlama geliyor?</h3><div style='border-left:8px solid {col};padding:6px 10px;background:#fafafa'><b style='color:{col};font-size:15px'>{tit}</b><br>{txt}</div>"]
            if "cg_limits" in an:
                c = an["cg_limits"]; d = c["target_cg"] - xcg
                h.append(f"<p><b>İzinli CG aralığı:</b> {c['allow_fwd']:.4f} – {c['allow_aft']:.4f} m &nbsp; <b>Hedef CG:</b> {c['target_fwd']:.4f} – {c['target_aft']:.4f} m<br>"
                         + (f"Hedefin ortasına ulaşmak için CG'yi yaklaşık <b>{abs(d):.4f} m {'arkaya' if d > 0 else 'öne'}</b> kaydırmanız gerekir (Otomatik Dengeleme sekmesi hangi ekipmanı taşıyacağınızı önerir)." if abs(d) > 5e-4 else "CG hedef ortasında.") + "</p>")
            h.append(f"<p><b>Güvenilirlik:</b> {n['reliability']}</p><p><b>Varsayımlar:</b></p><ul>" + "".join(f"<li>{a}</li>" for a in n["assumptions"]) + "</ul>")
            self.scale.draw_scale(s["sm"], lim); self.verdict.setText(f"<span style='font-size:14px'><b style='color:{col}'>{tit}</b> — {txt}</span>")
        else:
            h.append("<h3>Sonuç</h3><span style='color:#c00'><b>Kesin NP üretilemedi.</b></span><ul>" + "".join(f"<li>{m}</li>" for m in an["missing"] + an["errors"]) + "</ul>"); self.scale.draw_scale(None, None); self.verdict.setText("")
        h.append("<hr><small>SM yalnızca boylamsal STATİK kararlılığı değerlendirir (dinamik kararlılık, trim ve kontrol yetkisi ayrıca incelenmelidir). Hedef SM aralığı sizin Aerodinamik sekmesinde girdiğiniz sınırlardır. "
                 "Kaynaklar: MIT 16.01 Unified Engineering (SM = (x_np − x_cg)/c, önerilen +0.05…+0.15); MIT 16.885J Aircraft Systems Engineering (CG, NP'nin önünde olmalı; SM = NP − CG; SM büyüdükçe kararlılık artar).</small>")
        self.t.setHtml("".join(h))


class AutoTab(Tab):
    def __init__(self, p):
        super().__init__(p); self.sug = []; lay = QVBoxLayout(self); top = QHBoxLayout()
        self.axis = QComboBox(); self.axis.addItems(["Boylamsal (X)", "Yanal (Y)"]); self.target, self.ballast = NumField("hedef (mm)"), NumField("balast konumu (mm)")
        fill = QPushButton("Hedefi otomatik doldur"); fill.clicked.connect(self.fill_target); go = QPushButton("Öneri Üret"); go.clicked.connect(self.generate)
        for w in (QLabel("Eksen:"), self.axis, QLabel("Hedef CG:"), self.target, fill, QLabel("Balast konumu:"), self.ballast, go): top.addWidget(w)
        lay.addLayout(top); self.table = QTableWidget(0, 4); self.table.setHorizontalHeaderLabels(["Strateji", "Uygulanabilir", "Öneri", "Sonuç CG (mm)"])
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch); self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents); self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers); lay.addWidget(self.table)
        row = QHBoxLayout(); ap = QPushButton("Seçili Öneriyi Uygula (onay ister)"); ap.clicked.connect(lambda: self.apply_selected())
        un = QPushButton("Geri Al"); un.clicked.connect(self.undo);
        row.addWidget(ap); row.addWidget(un); lay.addLayout(row)
        self.msg = QLabel("Uygulama hiçbir ekipmanı onayınız olmadan değiştirmez. Sabit ekipman ve yerleşim sınırları dikkate alınır."); self.msg.setWordWrap(True); lay.addWidget(self.msg)

    def _ax(self): return "x" if self.axis.currentIndex() == 0 else "y"

    def fill_target(self):
        an = self.p.analysis()
        if self._ax() == "x":
            if "cg_limits" in an: self.target.setValue(an["cg_limits"]["target_cg"] * 1e3)
            else: self.msg.setText("Hedef CG için NP ve SM sınırları gerekli.")
        else: self.target.setValue(0.0)

    def generate(self):
        try:
            if not self.p.eq or not self.p.ac: raise ValidationError("Geometri ve ekipman gerekli.")
            t = self.target.value()
            if t is None: self.fill_target(); t = self.target.value()
            if t is None: raise ValidationError("Hedef girin.")
            b = self.ballast.value(); ax = self._ax(); bound = self.p.ac.fuselage_length if ax == "x" else self.p.ac.span / 2
            self.sug = suggest(self.p.eq, ax, t * 1e-3, bound=bound, ballast_pos=None if b is None else b * 1e-3)
        except (ValidationError, ValueError) as ex:
            self.msg.setText(f"Hata: {ex}"); return
        self.axis_used, self.target_used = ax, t * 1e-3; self.table.setRowCount(len(self.sug)); u = ax.upper()
        for r, s in enumerate(self.sug):
            d = "; ".join(f"{n}: {dl*1e3:+.1f} mm" for n, dl in s.moves)
            if s.ballast: d += f"Balast {s.ballast[0]:.3f} kg @ {s.ballast[1]:.4f} m"
            vals = [s.strategy, "Evet" if s.feasible else "Hayır", (d or s.note) + (f"  [{s.note}]" if d and s.note else ""), f"{s.new_value*1e3:.1f}"]
            for c, v in enumerate(vals): self.table.setItem(r, c, QTableWidgetItem(v))
        if self.sug: self.table.selectRow(0)
        self.msg.setText(f"{len(self.sug)} öneri üretildi (eksen {u}). Hiçbir değişiklik uygulanmadı.")

    def apply_selected(self, confirmed=None):
        r = self.table.currentRow()
        if r < 0 or r >= len(self.sug): self.msg.setText("Önce öneri üretip bir satır seçin."); return False
        s = self.sug[r]
        if not s.feasible or (not s.moves and not s.ballast): self.msg.setText("Seçili öneri uygulanabilir değil."); return False
        if confirmed is None:
            confirmed = QMessageBox.question(self, "Onay", f"'{s.strategy}' önerisi ekipman konumlarını değiştirecek. Uygulansın mı?") == QMessageBox.StandardButton.Yes
        if not confirmed: self.msg.setText("İptal edildi; değişiklik yapılmadı."); return False
        from dataclasses import replace
        from core import Equipment
        before = {e.name: getattr(e, self.axis_used) for e in self.p.eq}
        self.p.snapshot()
        if s.moves: self.p.eq = apply_moves(self.p.eq, s.moves, self.axis_used)
        if s.ballast:
            mb, pos = s.ballast; kw = {self.axis_used: pos}; self.p.eq.append(Equipment(self.p.unique_name("Balast"), mb, **({"x": pos} if self.axis_used == "x" else {"x": self.p.ac.mac_le_x, "y": pos})))
        self.p.last_plan = dict(axis=self.axis_used, target=self.target_used, strategy=s.strategy, moves=s.moves, ballast=s.ballast, before=before, applied=True)
        self.p.notify(); self.msg.setText("✔ Öneri uygulandı. 'Geri Al' ile eski yerleşime dönebilirsiniz."); return True

    def undo(self):
        self.msg.setText("Geri alındı." if self.p.undo() else "Geri alınacak işlem yok.")

    def refresh(self): pass


class ResultsTab(Tab):
    def __init__(self, p):
        super().__init__(p); lay = QVBoxLayout(self)
        self.sum = QTableWidget(0, 2); self.sum.setHorizontalHeaderLabels(["Parametre", "Değer"]); self.sum.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.eq = QTableWidget(0, 8); self.eq.setHorizontalHeaderLabels(["Ekipman", "m (kg)", "X (mm)", "m·X (kg·m)", "Y (mm)", "m·Y (kg·m)", "Z (mm)", "m·Z (kg·m)"])
        self.eq.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch); self.note = QLabel(); self.note.setWordWrap(True)
        for w in (QLabel("<b>Analiz Sonuçları</b>"), self.sum, QLabel("<b>Ekipman Kütle / Moment Tablosu</b>"), self.eq, self.note): lay.addWidget(w)

    def refresh(self):
        d = report.collect(self.p); rows = d["summary"]; self.sum.setRowCount(len(rows))
        for r, (k, v) in enumerate(rows): self.sum.setItem(r, 0, QTableWidgetItem(k)); self.sum.setItem(r, 1, QTableWidgetItem(str(v)))
        self.eq.setRowCount(len(self.p.eq) + (1 if self.p.eq else 0))
        for r, e in enumerate(self.p.eq):
            for c, v in enumerate([e.name, f"{e.mass:.3f}", f"{e.x*1e3:.1f}", f"{e.mass*e.x:.4f}", f"{e.y*1e3:.1f}", f"{e.mass*e.y:.4f}", f"{e.z*1e3:.1f}", f"{e.mass*e.z:.4f}"]):
                self.eq.setItem(r, c, QTableWidgetItem(v))
        if self.p.eq:
            M = sum(e.mass for e in self.p.eq); r = len(self.p.eq)
            for c, v in enumerate(["TOPLAM", f"{M:.3f}", "", f"{sum(e.mass*e.x for e in self.p.eq):.4f}", "", f"{sum(e.mass*e.y for e in self.p.eq):.4f}", "", f"{sum(e.mass*e.z for e in self.p.eq):.4f}"]):
                self.eq.setItem(r, c, QTableWidgetItem(v))
        w = self.p.extras.get("w_design"); mt = self.p.extras.get("w_mtow"); extra = ""
        if "mass" in self.p.analysis() and w: extra = f"<br>Ekipman toplam kütlesi / tasarım kütlesi = {self.p.analysis()['mass']:.3f} / {w:.3f} kg" + (" ⚠ MTOW aşılıyor" if mt and self.p.analysis()['mass'] > mt else "")
        self.note.setText("<i>" + report.DISCLAIMER[0] + "</i>" + extra)


class ReportTab(Tab):
    def __init__(self, p):
        super().__init__(p); lay = QVBoxLayout(self); row = QHBoxLayout()
        for txt, fn in (("PDF Dışa Aktar", self.pdf), ("Excel Dışa Aktar", self.xlsx), ("Projeyi Kaydet (JSON)", self.save), ("Proje Aç (JSON)", self.load)):
            b = QPushButton(txt); b.clicked.connect(fn); row.addWidget(b)
        lay.addLayout(row); self.t = QTextEdit(); self.t.setReadOnly(True); self.t.setStyleSheet("font-family:monospace"); lay.addWidget(self.t)
        self.status = QLabel(); lay.addWidget(self.status); self.on_loaded = lambda: None

    def refresh(self): self.t.setPlainText(report.text_preview(self.p))

    def _do(self, fn, path):
        try: fn(path, self.p); self.status.setText(f"✔ Kaydedildi: {path}")
        except Exception as ex: self.status.setText(f"<span style='color:#c00'>Hata: {ex}</span>")

    def pdf(self):
        path, _ = QFileDialog.getSaveFileName(self, "PDF", "rapor.pdf", "PDF (*.pdf)")
        if path: self._do(report.export_pdf, path)

    def xlsx(self):
        path, _ = QFileDialog.getSaveFileName(self, "Excel", "rapor.xlsx", "Excel (*.xlsx)")
        if path: self._do(report.export_excel, path)

    def save(self):
        path, _ = QFileDialog.getSaveFileName(self, "Proje", "proje.json", "JSON (*.json)")
        if not path: return False
        try: self.p.save(path); self.status.setText(f"✔ Kaydedildi: {path}"); return True
        except Exception as ex: self.status.setText(f"<span style='color:#b00020'>Kaydedilemedi: {ex}</span>"); return False

    def load(self):
        path, _ = QFileDialog.getOpenFileName(self, "Proje", "", "JSON (*.json)")
        if not path: return
        try: self.p.load(path); self.on_loaded(); self.status.setText(f"✔ Yüklendi: {path}")
        except Exception as ex: self.status.setText(f"<span style='color:#b00020'>Proje yüklenemedi: {ex}</span>")


class ViewsTab(Tab):
    """Kullanıcının uçağı: ölçekli önden/yandan/üstten görünüş, eksenler, ekipman numaraları, CG/NP, ölçüler."""
    def __init__(self, p):
        super().__init__(p); lay = QVBoxLayout(self); row = QHBoxLayout(); self.canvas = ThreeViewCanvas(p); self.checks = {}
        for key, txt in (("show_eq", "Ekipmanları göster"), ("show_nums", "Numaraları göster"), ("show_cgnp", "CG / Neutral Point"), ("show_dims", "Ölçü çizgileri")):
            c = QCheckBox(txt); c.setChecked(True); c.toggled.connect(lambda on, k=key: self._set(k, on)); row.addWidget(c); self.checks[key] = c
        rb = QPushButton("Numaraları otomatik yerleştir"); rb.clicked.connect(lambda: self.canvas.reset_badges()); row.addWidget(rb)
        row.addStretch(); lay.addLayout(row); hint = QLabel("<i>Numara rozetlerini fareyle sürükleyebilirsiniz; çizgi hangi ekipmana ait olduğunu gösterir. Eksenler: X burundan kuyruğa (+), Y sağ kanada (+), Z yukarı (+). Önden bakışta sağ kanat resmin SOL tarafındadır. Ölçüler mm.</i>"); hint.setWordWrap(True); lay.addWidget(hint)
        lay.addWidget(NavigationToolbar2QT(self.canvas, self)); lay.addWidget(self.canvas, 1)

    def _set(self, k, on): self.canvas.opts[k] = on; self.canvas.redraw()
    def refresh(self): self.canvas.redraw()
