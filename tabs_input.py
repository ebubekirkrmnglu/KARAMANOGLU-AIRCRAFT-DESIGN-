"""Giriş sekmeleri: Aircraft Configuration, Aerodynamic Parameters, Weight & Balance."""
from __future__ import annotations
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtWidgets import (QWidget, QHBoxLayout, QVBoxLayout, QFormLayout, QGroupBox, QLineEdit, QComboBox, QPushButton,
                             QTextEdit, QLabel, QTableWidget, QTableWidgetItem, QHeaderView, QScrollArea)
from core import Aircraft, Aero, Limits, Equipment, ValidationError, to_nose_x, MissingDataError
from widgets import NumField, ClickLabel, ReferenceCanvas, ThreeViewCanvas
import re, diagrams
from core import planform_metrics, classify_planform
import derive
from PyQt6.QtWidgets import QTextBrowser, QInputDialog, QSplitter, QCheckBox, QGridLayout, QSizePolicy
import help_data
import math
from core import mac_panel, mac_trapezoid, cl_alpha_helmbold, downwash_gradient, DEFAULT_SM, DEFAULT_Y_FRAC

LEN = {"mm": 1e-3, "cm": 1e-2, "m": 1.0}
AREA = {"m²": 1.0, "dm²": 1e-2, "cm²": 1e-4}


class Tab(QWidget):
    def __init__(self, p):
        super().__init__(); self.p, self._dirty = p, True; p.subscribe(self.mark)

    def mark(self):
        if self.isVisible(): self.refresh()
        else: self._dirty = True

    def showEvent(self, e):
        if self._dirty: self.refresh(); self._dirty = False
        super().showEvent(e)

    def refresh(self): pass
    def load_from_project(self): pass


def _scroll(w):
    s = QScrollArea(); s.setWidgetResizable(True); s.setWidget(w); s.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff); return s


def _mkform():
    f = QFormLayout(); f.setVerticalSpacing(11); f.setHorizontalSpacing(16); f.setContentsMargins(10, 8, 10, 8)
    f.setLabelAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter); f.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow); return f


def _note(t):
    """Kısa açıklama satırı: kırılır, yüksekliği içeriğe göre sabitlenir (form içinde kaymaz)."""
    import math
    plain = re.sub(r"<br\s*/?>", "\n", t); plain = re.sub(r"<[^>]+>", "", plain)
    lines = sum(max(1, math.ceil(len(x) / 52)) for x in plain.split("\n"))
    l = QLabel(t); l.setWordWrap(True); l.setMinimumWidth(10); l.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft); l.setFixedHeight(19 * lines + 6); return l


def _section(text):
    l = QLabel(f"<b style='color:#1f3b66;font-size:14px'>▌{text}</b>"); l.setContentsMargins(0, 10, 0, 2); return l


class _HelpTab(Tab):
    """Sol: terim formu (tıklanabilir kısa etiketler).  Sağ: çizim + açıklama paneli."""
    MODE = "geom"

    def _canvas_help(self):
        self.canvas = ReferenceCanvas(self.MODE); self.help = QTextBrowser(); self.help.setOpenExternalLinks(True); self.cur_key = None
        self.help.setHtml("<h3>Terimlere tıklayın</h3><p>Soldaki herhangi bir terime tıklayın (veya kutusuna girin): çizimde neyi ifade ettiği <b style='color:#d62728'>kırmızı</b> ile gösterilir; altta ne olduğu ve kendi uçağınız için nasıl bulacağınız yazılır. Üzerine gelince kısa ipucu çıkar.</p>")
        sp = QSplitter(Qt.Orientation.Vertical); sp.addWidget(self.canvas); sp.addWidget(self.help); sp.setSizes([560, 220]); return sp

    def show_help(self, key, extra=""):
        self.cur_key = key; self._draw(key); self.help.setHtml(help_data.html(key) + extra)

    def _draw(self, key): self.canvas.show_key(key)

    def _row(self, form, key, widget, label=None, fkey=None):
        lab = ClickLabel(key, label); lab.clicked.connect(self.show_help); widget.setToolTip(help_data.tooltip(key))
        if hasattr(widget, "focused"): widget.focused.connect(lambda k=key: self.show_help(k))
        form.addRow(lab, widget)


class ConfigTab(_HelpTab):
    FUS_TYPES = [("fusi", "Fusiform / damla gövde (burun ve kuyruğa daralan)"), ("cyl", "Silindirik gövde (boru / çubuk)"), ("box", "Kutu gövde (dikdörtgen kesit)"), ("boom", "Pod + kuyruk borusu")]
    FUS_VIS = {"cyl": ["fus_d", "nose_length", "tail_cone", "tail_h"], "box": ["fuselage_height", "fuselage_width"],
               "fusi": ["fuselage_height", "fuselage_width", "nose_length", "tail_cone", "tail_h", "tail_w"], "boom": ["pod_len", "fuselage_height", "fuselage_width", "boom_d"]}
    FUS_MAP = {"fus_d": "diameter", "fuselage_height": "height", "fuselage_width": "width", "nose_length": "nose", "tail_cone": "tail_cone", "tail_h": "tail_h", "tail_w": "tail_w", "pod_len": "pod_len", "boom_d": "boom_d"}
    RELABEL = {"cyl": {"tail_h": "Kuyruk ucu çapı (ops.)", "nose_length": "Burun yuvarlama uzunluğu (ops.)", "tail_cone": "Kuyruk daralma uzunluğu (ops.)"},
               "boom": {"fuselage_height": "Pod yüksekliği", "fuselage_width": "Pod genişliği"}}
    POS_MODES = [("offset", "Hücum kenarı kayması (offset) + kök mesafesi"), ("te", "Her kesitte T.E. uzaklığı")]
    HT = [("ht_span", "L"), ("ht_c_root", "L"), ("ht_c_tip", "L"), ("ht_root_le", "L"), ("ht_tip_off", "L"), ("ht_z", "L")]
    VT = [("vt_height", "L"), ("vt_c_root", "L"), ("vt_c_tip", "L"), ("vt_root_le", "L"), ("vt_tip_off", "L"), ("fin_y", "L")]
    VV = [("v_panel", "L"), ("v_c_root", "L"), ("v_c_tip", "L"), ("v_root_le", "L"), ("v_tip_off", "L"), ("v_gamma", "N"), ("v_z", "L")]
    TAIL_VIS = {"conv": ["ht_span", "ht_c_root", "ht_c_tip", "ht_root_le", "ht_tip_off", "ht_z", "vt_height", "vt_c_root", "vt_c_tip", "vt_root_le", "vt_tip_off"],
                "t": ["ht_span", "ht_c_root", "ht_c_tip", "ht_root_le", "ht_tip_off", "vt_height", "vt_c_root", "vt_c_tip", "vt_root_le", "vt_tip_off"],
                "h": ["ht_span", "ht_c_root", "ht_c_tip", "ht_root_le", "ht_tip_off", "ht_z", "vt_height", "vt_c_root", "vt_c_tip", "vt_root_le", "vt_tip_off", "fin_y"],
                "v": [k for k, _ in VV], "a": [k for k, _ in VV]}
    FLT = [("v_design", "N"), ("v_min", "N"), ("v_max", "N"), ("w_design", "N"), ("w_mtow", "N")]
    GEN_ = [("name", "T"), ("config", "T"), ("flight_config", "T")]
    RES = [("wing_area", "Kanat alanı S"), ("mac", "MAC"), ("mac_le_x", "MAC hücum kenarı X"), ("y_mac", "MAC'ın Y konumu"), ("ar", "Narinlik AR"), ("taper", "Taper λ"),
           ("sweep", "Ok açısı Λ"), ("ht_area", "Etkin yatay kuyruk S_H"), ("vt_area", "Etkin dikey kuyruk S_V"), ("tail_arm", "Kuyruk kolu l_t"), ("tail_vh", "V_H"), ("tail_vv", "V_V")]

    def __init__(self, p):
        super().__init__(p); self.f, self.kind, self.hkey, self._n, self._guide = {}, {}, {}, 1, None
        self._timer = QTimer(self); self._timer.setSingleShot(True); self._timer.setInterval(250); self._timer.timeout.connect(self.refresh_preview)
        lay = QHBoxLayout(self); form = _mkform(); self._form = form; box = QWidget(); box.setLayout(form)
        self.unit = QComboBox(); self.unit.addItems(LEN); self.unit.setCurrentText("mm"); self._u = "mm"; self.unit.currentTextChanged.connect(self._unit_changed)
        form.addRow("Uzunluk birimi", self.unit)
        form.addRow(_note("<i>Yalnızca ölçüleri girin; MAC, alan, taper, ok açısı, kanat tipi, kuyruk alanları ve kuyruk kolunu uygulama hesaplar.<br>Tüm X ölçüleri burun ucundan (X=0) arkaya doğrudur. Bir terime tıklayın: çizimde gösterilir.</i>"))
        form.addRow(_section("Genel"))
        for k, t in self.GEN_: self._add(form, k, t, k)
        form.addRow(_section("Gövde (Fuselage)"))
        self.fus_cb = self._combo(form, "fus_type", self.FUS_TYPES, self._fus_changed)
        form.addRow(_note("<i>Hesaplar gövde şeklinden bağımsızdır (gövde etkisi ihmal); gövde ölçüleri yalnız çizim içindir. Kanadın yeri aşağıda 'Burun ucu → kök hücum kenarı' ile verilir.</i>"))
        self._add(form, "fuselage_length", "L", "fuselage_length")
        for k in ("fus_d", "fuselage_height", "fuselage_width", "nose_length", "tail_cone", "tail_h", "tail_w", "pod_len", "boom_d"): self._add(form, k, "L", k)
        form.addRow(_section("Kanat (Wing)"))
        self._add(form, "span", "L", "span", hk="span")
        self.pos_cb = self._combo(form, "pos_mode", self.POS_MODES, self._pos_changed)
        self._add(form, "wing_le_x", "L", "wing_le_x")
        self.cnt = QComboBox(); self.cnt.addItems([str(i) for i in range(1, 7)]); self.cnt.currentIndexChanged.connect(lambda: self.set_airfoil_count(int(self.cnt.currentText())))
        self.cnt.setToolTip(help_data.tooltip("af_count")); self._row(form, "af_count", self.cnt); form.addRow(_note("<i>Sayıyı seçince altta 'Airfoil 1, 2, 3…' başlıkları açılır.</i>"))
        self.af_box = QWidget(); self.af_lay = QVBoxLayout(self.af_box); self.af_lay.setContentsMargins(0, 0, 0, 0); form.addRow(self.af_box)
        form.addRow(_section("Kuyruk (Tail)"))
        self.tail_cb = self._combo(form, "tail_type", [(k, v) for k, v in derive.TAIL_TYPES.items()], self._tail_changed)
        self._h_ht = _section("Yatay kuyruk (Horizontal)"); form.addRow(self._h_ht)
        for k, t in self.HT: self._add(form, k, t, k)
        self._h_vt = _section("Dikey kuyruk (Vertical)"); form.addRow(self._h_vt)
        for k, t in self.VT: self._add(form, k, t, k)
        self._h_v = _section("V / A kuyruk – her bir panel"); form.addRow(self._h_v)
        for k, t in self.VV: self._add(form, k, t, k)
        form.addRow(_section("Kuyruk tasarım rehberi (otomatik)"))
        self.cat_cb = self._combo(form, "tail_cat", [(k, v[0]) for k, v in derive.CATEGORIES.items()], lambda: self._timer.start())
        self.guide = QTextBrowser(); self.guide.setMinimumHeight(250); form.addRow(self.guide)
        bi = QPushButton("Önerilen kuyruk ölçülerini forma yaz"); bi.setToolTip("Rehberin hesapladığı ideal açıklık/kord/Γ değerlerini ilgili kutulara yazar (siz değiştirebilirsiniz)."); bi.clicked.connect(self.apply_ideal_tail); form.addRow(bi)
        form.addRow(_section("Uçuş (Flight)"))
        for k, t in self.FLT: self._add(form, k, t, k)
        ok = QPushButton("Aşama 1'i Uygula ve Doğrula (Apply)"); ok.setMinimumHeight(34); ok.clicked.connect(self.apply); form.addRow(ok)
        self.summary = QTextEdit(); self.summary.setReadOnly(True); self.summary.setMinimumHeight(170); form.addRow(self.summary)
        sc = _scroll(box); sc.setMinimumWidth(560); lay.addWidget(sc, 2)
        right = QWidget(); rl = QVBoxLayout(right); rl.setContentsMargins(0, 0, 0, 0)
        self.wtype = ClickLabel("wing_type", "Kanat tipi: —"); self.wtype.clicked.connect(self.show_help); self.wtype.setStyleSheet("QLabel{font-size:14px;font-weight:bold;color:#1f3b66;padding:4px}"); self.wtype.setWordWrap(True)
        rl.addWidget(self.wtype); grid = QGridLayout(); self.res = {}
        for i, (k, t) in enumerate(self.RES):
            l = ClickLabel(k, f"{t}: —"); l.clicked.connect(self.show_help); self.res[k] = (l, t); grid.addWidget(l, i // 3, i % 3)
        rl.addLayout(grid); rl.addWidget(self._canvas_help(), 1); lay.addWidget(right, 3)
        self._fus_changed(); self._tail_changed(); self._pos_changed(rebuild=False); self.set_airfoil_count(1); self.refresh_preview()

    # ---------------------------------------------------------------- alan oluşturma
    def _combo(self, form, key, items, slot):
        cb = QComboBox()
        for k, t in items: cb.addItem(t, k)
        cb.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon); cb.setMinimumContentsLength(14); cb.setToolTip(help_data.tooltip(key))
        cb.currentIndexChanged.connect(lambda _=None: slot()); self._row(form, key, cb); return cb

    def _add(self, form, key, kind, fkey, label=None, hk=None):
        w = NumField(); self.f[key] = w; self.kind[key] = kind; self.hkey[key] = hk or key; w.textChanged.connect(lambda _=None: self._timer.start())
        self._row(form, hk or key, w, label); return w

    def fus_key(self): return self.fus_cb.currentData()
    def pos_key(self): return self.pos_cb.currentData()
    def tail_key(self): return self.tail_cb.currentData()
    def af_n(self): return self._n

    def _show(self, key, on):
        self._form.setRowVisible(self.f[key], on)

    def _fus_changed(self):
        t = self.fus_key(); vis = set(self.FUS_VIS[t])
        for k in self.FUS_MAP:
            self._show(k, k in vis); lab = self._form.labelForField(self.f[k])
            if lab is not None: lab.setText(self.RELABEL.get(t, {}).get(k, help_data.label(self.hkey[k]))); lab.setToolTip(help_data.tooltip(k, t))
            self.f[k].setToolTip(help_data.tooltip(k, t))
        self.refresh_preview()

    def show_help(self, key, extra=""):
        v = self.fus_key() if key in self.FUS_MAP else None         # gövde tipine özel açıklama (ör. silindirde 'burun yuvarlama')
        self.cur_key = key; self._draw(key); self.help.setHtml(help_data.html(key, v) + extra)

    def _tail_changed(self):
        t = self.tail_key(); vis = set(self.TAIL_VIS[t])
        for k, _ in self.HT + self.VT + self.VV: self._show(k, k in vis)
        self._form.setRowVisible(self._h_ht, t in ("conv", "t", "h")); self._form.setRowVisible(self._h_vt, t in ("conv", "t", "h")); self._form.setRowVisible(self._h_v, t in ("v", "a"))
        if hasattr(self, "guide"): self.refresh_preview()

    def _pos_changed(self, rebuild=True):
        self._show("wing_le_x", self.pos_key() == "offset")
        if rebuild and hasattr(self, "af_lay"): self.set_pos_mode(self.pos_key(), _from_combo=True)

    def set_fus_type(self, key): self.fus_cb.setCurrentIndex(self.fus_cb.findData(key))
    def set_tail_type(self, key): self.tail_cb.setCurrentIndex(self.tail_cb.findData(key))

    def set_pos_mode(self, mode, _from_combo=False):
        """Konum giriş modunu değiştirir; mevcut değerler (tam ise) yeni moda otomatik çevrilir."""
        prev = getattr(self, "_mode_applied", None)
        if prev == mode and not _from_combo: return
        st = self._read(False, mode=prev)["wing_st"] if prev else None
        if not _from_combo: self.pos_cb.blockSignals(True); self.pos_cb.setCurrentIndex(self.pos_cb.findData(mode)); self.pos_cb.blockSignals(False)
        self._mode_applied = mode; self._show("wing_le_x", mode == "offset"); self.set_airfoil_count(self._n)
        if st: self._fill_wing(st)

    def set_airfoil_count(self, n):
        """Airfoil sayısına göre 'Airfoil 1..n' başlıklarını açar; önceki değerleri korur."""
        self._mode_applied = self.pos_key(); mode = self._mode_applied
        old = {k: w.text() for k, w in self.f.items() if re.fullmatch(r"af\d+_\w+", k)}
        for k in [k for k in self.f if re.fullmatch(r"af\d+_\w+", k)]: del self.f[k]; self.kind.pop(k, None); self.hkey.pop(k, None)
        while self.af_lay.count():
            it = self.af_lay.takeAt(0); w_ = it.widget()
            if w_ is not None: w_.setParent(None); w_.deleteLater()
        self._n = n
        if self.cnt.currentText() != str(n): self.cnt.blockSignals(True); self.cnt.setCurrentText(str(n)); self.cnt.blockSignals(False)
        for k in range(1, n + 1):
            title = f"Airfoil {k}" + (" – tüm kanat boyunca" if n == 1 else " – KÖK (Y=0)" if k == 1 else " – KANAT UCU" if k == n else " – ara kesit")
            gb = QGroupBox(title); fl = _mkform(); gb.setLayout(fl)
            self._add(fl, f"af{k}_name", "T", "", hk=f"af_name:{k}", label="Profil adı (ops.)")
            if 1 < k < n: self._add(fl, f"af{k}_y", "L", "", hk=f"af_y:{k}", label="Y konumu")
            else: fl.addRow(_note("<i>Y konumu: " + ("0 (kök, otomatik)" if k == 1 else "açıklığın yarısı (otomatik)") + "</i>"))
            self._add(fl, f"af{k}_chord", "L", "", hk=f"af_chord:{k}", label="Kord uzunluğu (c)")
            if mode == "te": self._add(fl, f"af{k}_te", "L", "", hk=f"af_te:{k}", label="T.E. uzaklığı")
            elif k > 1: self._add(fl, f"af{k}_off", "L", "", hk=f"af_off:{k}", label="LE kayması (offset)")
            else: fl.addRow(_note("<i>LE kayması: 0 (kök hücum kenarı referanstır)</i>"))
            self.af_lay.addWidget(gb)
        for k, v in old.items():
            if k in self.f and v: self.f[k].setText(v)
        self._timer.start()

    def _fill_wing(self, st):
        u = LEN[self.unit.currentText()]; mode = self.pos_key(); n = self._n; sv = lambda k, v: self.f[k].setValue(v / u) if k in self.f else None
        sv("wing_le_x", st[0][1])
        for k in range(1, n + 1):
            y, le, c = st[min(k - 1, len(st) - 1)] if n > 1 else st[0]
            if 1 < k < n: sv(f"af{k}_y", y)
            sv(f"af{k}_chord", c)
            if mode == "te": sv(f"af{k}_te", le + c)
            elif k > 1: sv(f"af{k}_off", le - st[0][1])

    def _unit_changed(self, new):
        f = LEN[self._u] / LEN[new]
        for k, t in self.kind.items():
            if t == "L":
                try: v = self.f[k].value()
                except ValidationError: continue
                if v is not None: self.f[k].setValue(v * f)
        self._u = new

    def _si(self, k):
        v = self.f[k].value(); return None if v is None else v * (LEN[self.unit.currentText()] if self.kind[k] == "L" else 1.0)

    # ---------------------------------------------------------------- okuma / canlı çizim
    def _read(self, strict=False, mode=None):
        def num(k):
            if k not in self.f: return None
            try: return self._si(k)
            except ValidationError:
                if strict: raise
                return None
        mode = mode or self.pos_key(); n, b = self._n, num("span"); root = num("wing_le_x") if mode == "offset" else 0.0
        st, names, ok = [], [], b is not None and root is not None
        for k in range(1, n + 1):
            c = num(f"af{k}_chord"); y = 0.0 if k == 1 else (b / 2 if (k == n and b is not None) else num(f"af{k}_y")); names.append(self.f[f"af{k}_name"].text().strip() if f"af{k}_name" in self.f else "")
            if mode == "offset": off = 0.0 if k == 1 else num(f"af{k}_off"); le = None if (off is None or root is None) else root + off
            else: te = num(f"af{k}_te"); le = None if (te is None or c is None) else te - c
            if c is None or le is None or y is None: ok = False; continue
            st.append((y, le, c))
        if ok and n == 1: st = [(0.0, st[0][1], st[0][2]), (b / 2, st[0][1], st[0][2])]
        typ = self.fus_key(); vis = self.FUS_VIS[typ]
        d = dict(L=num("fuselage_length"), b=b, names=names, wing_st=st if ok and len(st) >= 2 else None, fus_type=typ, tail_type=self.tail_key(),
                 fus=dict(type=typ, **{nm: (num(k) if k in vis else None) for k, nm in self.FUS_MAP.items()}))
        tt = d["tail_type"]; h = {k: num(k) for k, _ in self.HT}; v = {k: num(k) for k, _ in self.VT}; vv = {k: num(k) for k, _ in self.VV}
        d["ht"] = d["vt"] = d["vtail"] = None; d["fin_y"] = None
        if tt in ("v", "a"):
            if all(vv[k] is not None for k in ("v_panel", "v_c_root", "v_c_tip", "v_root_le", "v_gamma")):
                d["vtail"] = dict(panel=vv["v_panel"], c_root=vv["v_c_root"], c_tip=vv["v_c_tip"], root_le=vv["v_root_le"], tip_off=vv["v_tip_off"] or 0.0, gamma=vv["v_gamma"], z=vv["v_z"] or 0.0)
        else:
            if all(h[k] is not None for k in ("ht_span", "ht_c_root", "ht_c_tip", "ht_root_le")): d["ht"] = dict(span=h["ht_span"], c_root=h["ht_c_root"], c_tip=h["ht_c_tip"], root_le=h["ht_root_le"], tip_off=h["ht_tip_off"] or 0.0, z=(h["ht_z"] or 0.0) if tt != "t" else 0.0)
            if all(v[k] is not None for k in ("vt_height", "vt_c_root", "vt_c_tip", "vt_root_le")): d["vt"] = dict(height=v["vt_height"], c_root=v["vt_c_root"], c_tip=v["vt_c_tip"], root_le=v["vt_root_le"], tip_off=v["vt_tip_off"] or 0.0)
            if tt == "h": d["fin_y"] = v["fin_y"]
        d["tail"] = dict(type=tt, vtail=d["vtail"], fin_y=d["fin_y"])
        return d

    def _ex_tail(self, d): return dict(wing_st=d["wing_st"], tail_type=d["tail_type"], ht=d["ht"], vt=d["vt"], vtail=d["vtail"])

    def _vals(self, d):
        out = {}
        for k, t in self.kind.items():
            if t in ("L", "N") and k in self.f and self.f[k].text().strip():
                try: v = self.f[k].value()
                except ValidationError: continue
                if v is not None: out[self.hkey[k]] = (f"{v:g} {self.unit.currentText()}" if t == "L" else f"{v:g}°")
        return out

    def refresh_preview(self):
        """Girilen değerlere göre uçak çizimini, hesaplanan değerleri ve kuyruk rehberini yeniden üretir."""
        d = self._read(False); vals = self._vals(d)
        g, A = diagrams.build_geometry(d["L"], d["b"], d["fus"], d["wing_st"], d["ht"] and dict(d["ht"]), d["vt"] and dict(d["vt"]), tail=d["tail"])
        m = None
        if d["wing_st"]:
            try: m = planform_metrics(d["wing_st"]); self.wtype.setText("Kanat tipi: " + classify_planform(d["wing_st"]))
            except ValidationError as ex: self.wtype.setText(f"Kanat: {ex}")
        else: self.wtype.setText("Kanat tipi: (kesit değerlerini girince otomatik belirlenir)")
        tm = None
        try: tm = derive.tail_metrics(self._ex_tail(d)) if (d["ht"] or d["vtail"]) else None
        except (ValidationError, KeyError): pass
        guide = None
        if m and tm:
            try:
                acx = Aircraft("t", d["L"] or 1.0, m["span"], m["mac"], m["S"], m["mac_le_x"], tm["S_H"], tm["S_V"]); guide = derive.tail_guide(acx, self._ex_tail(d), self.cat_cb.currentData())
            except (ValidationError, ValueError): guide = None
        self._guide = guide if guide and "error" not in guide else None
        self._guide_html(guide, m, tm)
        sv = lambda t: t
        txt = {"wing_area": (m and f"{m['S']:.4f} m²"), "mac": (m and f"{m['mac']*1e3:.1f} mm"), "mac_le_x": (m and f"{m['mac_le_x']*1e3:.1f} mm"), "y_mac": (m and f"{m['y_mac']*1e3:.1f} mm"),
               "ar": (m and f"{m['AR']:.2f}"), "taper": (m and f"{m['taper']:.3f}"), "sweep": (m and f"LE {m['sweep_le']:.1f}°, c/4 {m['sweep_c4']:.1f}°"),
               "ht_area": (tm and f"{tm['S_H']:.4f} m²"), "vt_area": (tm and f"{tm['S_V']:.4f} m²"),
               "tail_arm": (self._guide and f"{self._guide['lt']:.3f} m ({self._guide['lt_over_mac']:.1f}×MAC)"), "tail_vh": (self._guide and f"{self._guide['VH']:.3f}"), "tail_vv": (self._guide and f"{self._guide['VV']:.3f}")}
        for k, (lab, t) in self.res.items(): lab.setText(f"{t}: {txt[k] or '—'}")
        for k in txt:
            if txt[k]: vals[k] = txt[k]
        self._g, self._assumed, self._vals_cache = g, A, vals
        self.canvas.show_key(self.cur_key, g, vals, A)

    def _guide_html(self, g, m, tm):
        if not m or not tm: self.guide.setHtml("<i>Kanat kesitlerini ve kuyruk ölçülerini girince burada kuyruk kolu, hacim katsayıları, ideal alanlar ve önerilen ölçüler görünür.</i>"); return
        if g is None or "error" in g: self.guide.setHtml(f"<span style='color:#c00'>{(g or {}).get('error', 'Hesaplanamadı.')}</span>"); return
        okc, warn = "<span style='color:#2e7d32'>✔ aralıkta</span>", lambda t: f"<span style='color:#a05a00'>⚠ {t}</span>"
        vh = okc if g["VH_ok"] else warn("MIT aralığının " + ("altında: pitch kontrolü/stabilitesi zayıf olabilir" if g["VH"] < 0.30 else "üstünde: kuyruk gereğinden büyük (ağır, sürtünmeli)"))
        vv = okc if g["VV_ok"] else warn("MIT aralığının " + ("altında: yaw/Dutch roll riski" if g["VV"] < 0.02 else "üstünde: dikey kuyruk büyük"))
        rc = okc if g["SH_rc_ok"] else warn(f"RC pratiğinde S_H ≈ %20–25 S (en çok ~%30); sizinki %{g['SH_frac']*100:.0f}")
        h = [f"<b>Kategori hedefi:</b> {g['cat']} (V_H ≈ {g['VH_t']:.2f}, V_V ≈ {g['VV_t']:.3f})<br>",
             f"<b>Kuyruk kolu l_t</b> = {g['lt']:.3f} m = {g['lt_over_mac']:.2f} × MAC — referans: <b>{g['ref']}</b> → kuyruğun ortalama ¼-kord noktası (MIT 16.01 tanımı)<br>",
             f"<b>V_H</b> = S_H·l_t/(S·MAC) = {g['VH']:.3f} &nbsp;{vh} <small>(önerilen 0.30–0.60)</small><br>",
             f"<b>V_V</b> = S_V·l_v/(S·b) = {g['VV']:.3f} &nbsp;{vv} <small>(önerilen 0.02–0.05)</small><br>",
             f"<b>RC kuralı:</b> S_H = {g['S_H']:.4f} m² = S'nin %{g['SH_frac']*100:.0f}'i &nbsp;{rc}; S_V/S_H = {g['SV_over_SH']:.2f} <small>(tipik 1/3–1/2)</small><br>" if g["SV_over_SH"] else "",
             f"<b>Önerilen alanlar:</b> S_H = {g['SH_i']:.4f} m², S_V = {g['SV_i']:.4f} m² (şimdi {g['S_H']:.4f} / {g['S_V']:.4f} m²)<br>"]
        if g["capped"]: h.append(f"<small>Hacim katsayısı yöntemi S_H = {g['SH_vol']:.4f} m² verirdi; RC üst sınırı %25 S ile sınırlandı. Kuyruk kolunu uzatmak kuyruğu küçültür.</small><br>")
        if g["type"] in ("v", "a"): h.append(f"<b>V/A kuyruk:</b> Γ = {g['tm']['gamma']:.1f}° (ideal Γ = atan√(S_V/S_H) = {g['gamma_i']:.1f}°), toplam alan {g['tm']['S_total']:.4f} m² (ideal {g['S_tot_i']:.4f} m²)<br>")
        i = g["ideal"]; lab = lambda k, v: f"{help_data.label(k)}: <b>{v:.3f}</b> m"
        h.append("<b>Önerilen ölçüler</b> (AR_h≈4, RC'de 4–6; taper≈0.6): " + ", ".join((f"{help_data.label(k)}: <b>{v:.1f}°</b>" if k == "v_gamma" else lab(k, v)) for k, v in i.items()) + "<br>")
        h.append("<small>Kaynaklar: MIT 16.01 (V_H = S_h·ℓ_h/(S·c), V_V = S_v·ℓ_v/(S·b); ℓ = CG → kuyruk ortalama ¼-kord; V_H 0.30–0.60, V_V 0.02–0.05); RC pratiği (RCU forum): yatay yüzey ≈ %20–25 kanat alanı, dikey ≈ yatayın 1/3–1/2'si, yatay kuyruk narinliği 4–6. rcplanes.online sayfasına erişilemedi; o sayfanın verileri bu hesapta YOK.</small>")
        self.guide.setHtml("".join(h))

    def apply_ideal_tail(self):
        if not self._guide: self.summary.setHtml("Önce kanat kesitlerini ve kuyruk ölçülerini girin; rehber hesaplanınca öneriler yazılabilir."); return
        u = LEN[self.unit.currentText()]
        for k, v in self._guide["ideal"].items():
            if k in self.f: self.f[k].setValue(v if k == "v_gamma" else v / u)
        self.refresh_preview(); self.summary.setHtml("✔ Önerilen kuyruk ölçüleri forma yazıldı. İsterseniz değiştirip 'Uygula'ya basın (kuyruk kolu değişebilir; rehber yeniden hesaplanır).")

    def _draw(self, key): self.canvas.show_key(key, getattr(self, "_g", None) if self._has_data() else None, getattr(self, "_vals_cache", None), getattr(self, "_assumed", None))

    def _has_data(self):
        return any(w.text().strip() for k, w in self.f.items() if self.kind.get(k) == "L")

    def refresh(self): self.refresh_preview()

    # ---------------------------------------------------------------- proje <-> form
    def load_from_project(self):
        ac, ex, u = self.p.ac, self.p.extras, LEN[self.unit.currentText()]
        for w in self.f.values(): w.setText("")
        for cb, key, dflt in ((self.fus_cb, ex.get("fus_type"), "fusi"), (self.tail_cb, ex.get("tail_type"), "conv"), (self.pos_cb, ex.get("pos_mode"), "offset")):
            cb.blockSignals(True); cb.setCurrentIndex(max(0, cb.findData(key or dflt))); cb.blockSignals(False)
        self._fus_changed(); self._tail_changed(); self._show("wing_le_x", self.pos_key() == "offset")
        st = ex.get("wing_st"); n = int(ex.get("af_count") or (len(st) if st and len(st) > 2 else 1)) if ac else 1
        self.set_airfoil_count(max(1, min(6, n)))
        sv = lambda k, v: self.f[k].setValue(None if v is None else v / u) if k in self.f else None
        if ac:
            self.f["name"].setText(ac.name or ""); self.f["config"].setText(str(ex.get("config", ""))); self.f["flight_config"].setText(str(ex.get("flight_config", "")))
            sv("fuselage_length", ac.fuselage_length); sv("span", ac.span)
            for k in self.FUS_MAP: sv(k, ex.get(k))
            names = ex.get("airfoil_names") or []
            if st:
                self._fill_wing([tuple(s) for s in st])
                for k in range(1, self._n + 1):
                    if k - 1 < len(names): self.f[f"af{k}_name"].setText(names[k - 1])
            for k, dd, mp in (("ht", ex.get("ht"), (("ht_span", "span"), ("ht_c_root", "c_root"), ("ht_c_tip", "c_tip"), ("ht_root_le", "root_le"), ("ht_tip_off", "tip_off"), ("ht_z", "z"))),
                              ("vt", ex.get("vt"), (("vt_height", "height"), ("vt_c_root", "c_root"), ("vt_c_tip", "c_tip"), ("vt_root_le", "root_le"), ("vt_tip_off", "tip_off"))),
                              ("v", ex.get("vtail"), (("v_panel", "panel"), ("v_c_root", "c_root"), ("v_c_tip", "c_tip"), ("v_root_le", "root_le"), ("v_tip_off", "tip_off"), ("v_z", "z")))):
                if dd:
                    for a, b in mp: sv(a, dd.get(b))
            if ex.get("vtail"): self.f["v_gamma"].setValue(ex["vtail"].get("gamma"))
            sv("fin_y", ex.get("fin_y"))
            for k in ("v_design", "v_min", "v_max", "w_design", "w_mtow"):
                if ex.get(k) is not None: self.f[k].setValue(ex[k])
            self.cat_cb.setCurrentIndex(max(0, self.cat_cb.findData(ex.get("tail_cat") or "mini")))
        self.apply()

    def apply(self):
        msg = []
        try:
            d = self._read(True); tt = d["tail_type"]
            req = ["fuselage_length", "span"] + (["wing_le_x"] if self.pos_key() == "offset" else []) + (["v_panel", "v_c_root", "v_c_tip", "v_root_le", "v_gamma"] if tt in ("v", "a") else ["ht_span", "ht_c_root", "ht_c_tip", "ht_root_le"])
            miss = [help_data.label(self.hkey[k]) for k in req if self.f[k].value() is None]
            if d["wing_st"] is None: miss.append("Kanat airfoil değerleri (her airfoil için kord ve " + ("LE kayması (ara/uç kesitlerde)" if self.pos_key() == "offset" else "T.E. uzaklığı") + "; ara kesitlerde Y konumu)")
            if miss:
                self.p.set_aircraft(None); self.summary.setHtml("<b style='color:#c00'>Eksik zorunlu ölçüler:</b><br>• " + "<br>• ".join(miss)); return
            m = planform_metrics(d["wing_st"]); wt = classify_planform(d["wing_st"]); exd = self._ex_tail(d); tm = derive.tail_metrics(exd)
            if tm is None: raise ValidationError("Kuyruk ölçüleri eksik.")
            name = self.f["name"].text().strip() or "İsimsiz"
            ac = Aircraft(name, d["L"], m["span"], m["mac"], m["S"], m["mac_le_x"], tm["S_H"], tm["S_V"]); ac.validate()
        except (ValidationError, ValueError) as ex:
            self.summary.setHtml(f"<b style='color:#c00'>Fiziksel tutarsızlık / hata:</b> {ex}"); return
        ex = {k: d["fus"][nm] for k, nm in self.FUS_MAP.items() if d["fus"].get(nm) is not None}
        ex.update(wing_st=[list(s) for s in d["wing_st"]], airfoil_names=d["names"], af_count=self._n, pos_mode=self.pos_key(), wing_type=wt, fus_type=d["fus_type"], tail_type=tt,
                  tail_cat=self.cat_cb.currentData(), config=self.f["config"].text().strip(), flight_config=self.f["flight_config"].text().strip())
        for k in ("ht", "vt", "vtail"):
            if d[k]: ex[k] = d[k]
        if d["fin_y"]: ex["fin_y"] = d["fin_y"]
        for k in ("v_design", "v_min", "v_max", "w_design", "w_mtow"):
            v = self.f[k].value()
            if v is not None: ex[k] = v
        self.p.set_aircraft(ac, ex)
        ok = lambda s: msg.append("✔ " + s); warn = lambda s: msg.append("<span style='color:#b36b00'>⚠ " + s + "</span>")
        ok(f"<b>{wt}</b>"); ok(f"Gövde ({dict(self.FUS_TYPES)[d['fus_type']]}) {ac.fuselage_length*1e3:.1f} mm, açıklık {ac.span*1e3:.1f} mm; hesaplanan: S = {m['S']:.4f} m², MAC = {m['mac']*1e3:.1f} mm, MAC LE X = {m['mac_le_x']*1e3:.1f} mm, AR = {m['AR']:.2f}, λ = {m['taper']:.3f}")
        ok(f"Kuyruk ({derive.TAIL_TYPES[tt]}): etkin S_H = {tm['S_H']:.4f} m², S_V = {tm['S_V']:.4f} m², kuyruk AC X = {tm['ac_x']*1e3:.1f} mm, AR_kuyruk = {tm['AR_h']:.2f}")
        te_max = max(le + c for _, le, c in d["wing_st"])
        if te_max > ac.fuselage_length: warn("Kanat firar kenarı gövde uzunluğunu aşıyor (uçan kanat değilse kontrol edin)")
        if tm["ac_x"] > ac.fuselage_length * 1.1: warn("Kuyruk gövde uzunluğunun dışında görünüyor (gövde uzunluğunu kuyruk ucuna kadar ölçtünüz mü?)")
        if all(self.f[k].value() is not None for k in ("v_min", "v_design", "v_max")): (ok if self.f["v_min"].value() < self.f["v_design"].value() < self.f["v_max"].value() else warn)("Hız sırası: V_min < V_tasarım < V_maks")
        if self.f["w_design"].value() is not None and self.f["w_mtow"].value() is not None: (ok if self.f["w_design"].value() <= self.f["w_mtow"].value() else warn)("Tasarım kütlesi ≤ maks. kalkış kütlesi")
        if self.f["w_design"].value() is not None: ok(f"Kanat yüklemesi = {self.f['w_design'].value()/ac.wing_area:.2f} kg/m²")
        g = derive.tail_guide(ac, self.p.extras, self.cat_cb.currentData())
        if g and "error" not in g: ok(f"Kuyruk kolu l_t = {g['lt']:.3f} m ({g['lt_over_mac']:.2f}×MAC), V_H = {g['VH']:.3f}, V_V = {g['VV']:.3f} — ayrıntı ve ideal ölçüler 'Kuyruk tasarım rehberi'nde")
        elif g: warn(g["error"])
        self.summary.setHtml("<br>".join(msg) + "<br><br><b>Sonraki aşama:</b> Aerodinamik Parametreler (aerodinamik değerler otomatik hesaplandı)")


class AeroTab(_HelpTab):
    MODE = "aero"
    AUTO = ("a_w", "a_t", "x_ac_w", "x_ac_t", "deps_dalpha", "alpha0", "alpha_design")
    KINDS = dict(a_w="N", a_t="N", x_ac_w="L", x_ac_t="L", deps_dalpha="N", eta_t="N", fuselage_np_shift="L", alpha0="X", alpha_design="X")
    SPEC = [(k, help_data.label(k), t) for k, t in KINDS.items()]
    LIM = [(k, help_data.label(k), t) for k, t in (("sm_allow_min", "N"), ("sm_allow_max", "N"), ("sm_target_min", "N"), ("sm_target_max", "N"), ("y_allow", "L"), ("y_target", "L"))]
    ORDER = ["eta_t", "fuselage_np_shift", "a_w", "a_t", "x_ac_w", "x_ac_t", "deps_dalpha", "alpha0", "alpha_design"]

    def __init__(self, p):
        super().__init__(p); self.f, self.cb = {}, {}; lay = QHBoxLayout(self); form = _mkform(); box = QWidget(); box.setLayout(form)
        self.unit = QComboBox(); self.unit.addItems(LEN); self.unit.setCurrentText("mm"); form.addRow("Uzunluk birimi", self.unit)
        form.addRow(_section("Aerodinamik değerler"))
        form.addRow(_note("<i>'Otomatik' işaretliler Aşama 1 geometrisinden hesaplanır. Kendi verinizi (XFLR5, tünel…) kullanmak için kutuyu kaldırıp değeri yazın. Eksik veri sessizce varsayılmaz.</i>"))
        for k in self.ORDER:
            fld = NumField(); self.f[k] = fld; wrap = QWidget(); hl = QHBoxLayout(wrap); hl.setContentsMargins(0, 0, 0, 0); hl.addWidget(fld, 1)
            if k in self.AUTO:
                c = QCheckBox("Otomatik"); c.setChecked(True); c.toggled.connect(lambda on, kk=k: self._toggle(kk, on)); self.cb[k] = c; hl.addWidget(c); self._toggle(k, True)
            self._row(form, k, wrap if k in self.AUTO else fld); fld.setToolTip(help_data.tooltip(k)); fld.focused.connect(lambda kk=k: self.show_help(kk))
            if k not in self.AUTO: pass
        self.f["eta_t"].setValue(0.9)
        form.addRow(_section("Denge sınırları (literatür varsayılanlı, değiştirilebilir)"))
        for k, lab, _ in self.LIM: self.f[k] = NumField(); self._row(form, k, self.f[k])
        bd = QPushButton("Literatür varsayılanlarını yükle"); bd.clicked.connect(self.load_defaults); form.addRow(bd)
        ok = QPushButton("Aşama 2'yi Uygula ve Doğrula (Apply)"); ok.setMinimumHeight(34); ok.clicked.connect(self.apply); form.addRow(ok)
        self.summary = QTextEdit(); self.summary.setReadOnly(True); self.summary.setMinimumHeight(150); form.addRow(self.summary)
        sc = _scroll(box); sc.setMinimumWidth(520); lay.addWidget(sc, 2); lay.addWidget(self._canvas_help(), 3)
        for k, v in DEFAULT_SM.items(): self.f[k].setValue(v)

    def _toggle(self, k, on):
        f = self.f[k]; f.setReadOnly(on); f.setStyleSheet("background:#eef1f5;color:#333;" if on else "")
        if on: self.refresh()

    def _u(self): return LEN[self.unit.currentText()]
    def _g(self):
        return diagrams.geometry_from(self.p.ac, self.p.extras)[0] if self.p.ac and self.p.extras.get("wing_st") else None
    def _draw(self, key): self.canvas.show_key(key, self._g())

    def _src(self, k):
        i = self.p.aero_info; a = self.p.aero; ex = self.p.extras
        try:
            wm = derive.wing_metrics(ex); h = derive.tail_metrics(ex)
        except Exception: wm = h = None
        if k == "a_w" and wm: return f"Helmbold: CLα = 2π·AR/(2+√(4+AR²(1+tan²Λ)/κ²)); AR = {wm['AR']:.2f}, Λ(c/4) = {wm['sweep_c4']:.1f}°, κ = 1 (ince profil kabulü)."
        if k == "a_t" and h: return f"Helmbold (kuyruk, {derive.TAIL_TYPES[h['type']]}): AR_kuyruk = {h['AR_h']:.2f}, Λ(c/4) = {h['sweep_h']:.1f}°."
        if k == "x_ac_w" and self.p.ac: return f"x_ac,w = MAC hücum kenarı X + 0.25·MAC = {self.p.ac.mac_le_x*1e3:.1f} + 0.25·{self.p.ac.mac*1e3:.1f} mm."
        if k == "x_ac_t" and h: return f"Kuyruk MAC hücum kenarı X + 0.25·MAC_kuyruk = {h['ac_x']*1e3:.1f} mm."
        if k == "deps_dalpha" and wm: return f"dε/dα ≈ 2·CLα,w/(π·AR_w) = 2·{a.a_w or 0:.2f}/(π·{wm['AR']:.2f})."
        if k in ("alpha0", "alpha_design"): return i.get(k, "")
        return ""

    def show_help(self, key, extra=""):
        note = ""
        if key in self.AUTO:
            s = self._src(key); st = self.p.aero_info.get(key, "")
            note = f"<p style='background:#eef4ff;padding:6px'><b>Bu uygulamada:</b> {'otomatik hesaplanır. ' if self.cb[key].isChecked() else 'elle girilir. '}{s} <i>({st})</i></p>"
        super().show_help(key, note + (help_data.SM_LITERATURE if key.startswith("sm_") else ""))

    def load_defaults(self):
        for k, v in DEFAULT_SM.items(): self.f[k].setValue(v)
        if self.p.ac:
            for k, fr in DEFAULT_Y_FRAC.items(): self.f[k].setValue(fr * self.p.ac.span / self._u())
        self.summary.setHtml("Literatür varsayılanları yüklendi (SM: izinli %5–20, hedef %10–15; yanal: ±%0.25 / ±%1 açıklık). Değiştirip 'Uygula'ya basın.")

    def refresh(self):
        a, ex, u = self.p.aero, self.p.extras, self._u()
        vals = dict(a_w=a.a_w, a_t=a.a_t, x_ac_w=a.x_ac_w, x_ac_t=a.x_ac_t, deps_dalpha=a.deps_dalpha, alpha0=ex.get("alpha0"), alpha_design=ex.get("alpha_design"))
        for k, v in vals.items():
            if k in self.cb and self.cb[k].isChecked():
                t = self.KINDS[k]; self.f[k].setValue(None if v is None else (v / u if t == "L" else v), 5)
                self.f[k].setPlaceholderText("hesaplanamadı (veri eksik)")
        if self.p.ac and all(self.f[k].text().strip() == "" for k in ("y_allow", "y_target")):
            for k, fr in DEFAULT_Y_FRAC.items(): self.f[k].setValue(fr * self.p.ac.span / u)

    def load_from_project(self):
        l, u, m = self.p.lim, self._u(), self.p.aero_manual
        for k, _, t in self.SPEC:
            if k in self.cb: self.cb[k].setChecked(self.p.aero_auto.get(k, True))
            if k in ("eta_t", "fuselage_np_shift") or (k in self.cb and not self.cb[k].isChecked()):
                v = m.get(k); self.f[k].setValue(None if v is None else (v / u if t == "L" else v))
        if self.p.aero_manual.get("eta_t") is None and "eta_t" not in m: self.f["eta_t"].setValue(0.9)
        for k, _, t in self.LIM:
            v = getattr(l, k) if l else None; self.f[k].setValue(None if v is None else v / u if t == "L" else v)
        self.refresh(); self.apply()

    def apply(self):
        u, msg = self._u(), []
        try:
            auto = {k: self.cb[k].isChecked() for k in self.cb}; manual = {}
            for k, _, t in self.SPEC:
                if k in ("eta_t", "fuselage_np_shift") or not auto.get(k, False):
                    v = self.f[k].value(); manual[k] = None if v is None else (v * u if t == "L" else v)
            lv = {k: self.f[k].value() for k, _, _ in self.LIM}
            for k, _, t in self.LIM:
                if t == "L" and lv[k] is not None: lv[k] *= u
            lim = Limits(*[lv[k] for k, _, _ in self.LIM]) if all(v is not None for v in lv.values()) else None
            if lim: lim.validate()
            for k in ("a_w", "a_t"):
                if manual.get(k) is not None and manual[k] <= 0: raise ValidationError("CLα değerleri pozitif olmalı.")
            if manual.get("eta_t") is not None and not 0 < manual["eta_t"] <= 1.2: raise ValidationError("η_t (0, 1.2] aralığında olmalı.")
        except (ValidationError, ValueError) as ex:
            self.summary.setHtml(f"<b style='color:#c00'>Hata:</b> {ex}"); return
        self.p.set_aero_inputs(manual, auto, lim); self.refresh()
        a = self.p.aero; miss = [help_data.label(k) for k in ("a_w", "a_t", "x_ac_w", "x_ac_t", "eta_t", "deps_dalpha") if getattr(a, k) is None]
        if miss: msg.append("<b style='color:#c00'>Eksik aerodinamik veri (NP kesin hesaplanmaz):</b><br>• " + "<br>• ".join(miss) + ("<br><i>Önce Aşama 1'i uygulayın; otomatik değerler oradan gelir.</i>" if not self.p.ac else ""))
        else: msg.append("✔ NP için gerekli aerodinamik veriler tam (" + ", ".join(f"{help_data.label(k)}: {self.p.aero_info.get(k)}" for k in ("a_w", "a_t", "x_ac_w", "x_ac_t", "deps_dalpha")) + ")")
        if a.fuselage_np_shift is None: msg.append("<span style='color:#b36b00'>⚠ Gövde katkısı girilmedi → NP'ye eklenmeyecek (varsayım olarak raporlanır). Bu durumda hedef SM'yi yüksek tutmak güvenlidir.</span>")
        msg.append("✔ Denge sınırları tanımlı" if lim else "<span style='color:#b36b00'>⚠ SM/yanal sınırlar eksik → bölge değerlendirmesi yapılamaz</span>")
        self.summary.setHtml("<br>".join(msg) + "<br><br><b>Sonraki aşama:</b> Ağırlık ve Denge (ekipman)")


class WBTab(Tab):
    COLS = [("Ad", "name"), ("Tür", "kind"), ("Kütle (kg)", "mass"), ("X (mm)", "x"), ("Y (mm)", "y"), ("Z (mm)", "z"),
            ("Uzunluk (mm)", "length"), ("Genişlik (mm)", "width"), ("Yükseklik (mm)", "height"), ("Sabit", "fixed"),
            ("X min", "xmin"), ("X maks", "xmax"), ("Y min", "ymin"), ("Y maks", "ymax")]
    MM = {"x", "y", "z", "length", "width", "height", "xmin", "xmax", "ymin", "ymax"}
    PRESETS = [("Batarya", "batarya", 0.5), ("Elektrik motoru", "motor", 0.3), ("ESC", "esc", 0.05), ("Uçuş kontrol kartı", "uçuş kontrol", 0.05), ("Yardımcı bilgisayar", "yardımcı bilgisayar", 0.15),
               ("GPS", "gps", 0.03), ("Kamera", "kamera", 0.2), ("Telemetri modülü", "telemetri", 0.04), ("Alıcı", "alıcı", 0.02),
               ("Servolar", "servo", 0.1), ("Yakıt tankı", "yakıt", 0.5), ("Faydalı yük", "faydalı yük", 0.5), ("Diğer elektronik", "diğer", 0.05),
               ("İniş takımı 1 (ön/burun)", "iniş takımı", 0.15), ("İniş takımı 2 (ana)", "iniş takımı", 0.30), ("Boru (Boru 1, 2, 3…)", "boru", 0.05)]
    HDR = {"mass": "eq_mass", "x": "eq_x", "y": "eq_y", "z": "eq_z", "length": "eq_dim", "width": "eq_dim", "height": "eq_dim", "fixed": "eq_fixed",
           "xmin": "eq_range", "xmax": "eq_range", "ymin": "eq_range", "ymax": "eq_range"}

    def __init__(self, p):
        super().__init__(p); self._loading = False; left = QWidget(); lay = QVBoxLayout(left)
        outer = QHBoxLayout(self); sp = QSplitter(Qt.Orientation.Horizontal); sp.addWidget(left); self.preview = ThreeViewCanvas(p, compact=True); self.preview.setMinimumWidth(470); self.preview.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Ignored); sp.addWidget(self.preview); sp.setStretchFactor(0, 3); sp.setStretchFactor(1, 2); sp.setSizes([700, 560]); outer.addWidget(sp)
        top = QHBoxLayout(); self.preset = QComboBox(); self.preset.addItems([n for n, _, _ in self.PRESETS]); self.preset.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon); self.preset.setMinimumContentsLength(12)
        add = QPushButton("Ekle"); add.clicked.connect(self.add); rm = QPushButton("Sil"); rm.clicked.connect(self.remove)
        cb = QPushButton("Koordinat rehberi"); cb.clicked.connect(self.coord_dialog)
        for i, (_, k, _) in enumerate(self.PRESETS):          # boru ve iniş takımı açıklamaları listedeki satırların ipucu olur
            if k in ("boru", "iniş takımı"): self.preset.setItemData(i, help_data.tooltip("eq_tube" if k == "boru" else "eq_gear"), Qt.ItemDataRole.ToolTipRole)
        topg = QGridLayout(); topg.addWidget(QLabel("Ekipman türü:"), 0, 0); topg.addWidget(self.preset, 0, 1, 1, 2); topg.addWidget(add, 0, 3); topg.addWidget(rm, 0, 4)
        topg.addWidget(cb, 1, 0, 1, 5); topg.setColumnStretch(5, 1); top = topg
        lay.addLayout(top)
        self.table = QTableWidget(0, len(self.COLS)); self.table.setHorizontalHeaderLabels([c for c, _ in self.COLS])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents); self.table.itemChanged.connect(self._changed)
        for c, (_, key) in enumerate(self.COLS):
            if key in self.HDR: self.table.horizontalHeaderItem(c).setToolTip(help_data.tooltip(self.HDR[key]))
        self.table.horizontalHeader().sectionClicked.connect(self._hdr_help)
        lay.addWidget(self.table, 3); self.help = QTextBrowser(); self.help.setMaximumHeight(120)
        self.help.setHtml("<b>Sütun başlığına tıklayın</b>: ne istendiğini ve nasıl ölçüleceğini gösterir. Koordinatlar her zaman ekipmanın <b>kütle merkezi</b>nin koordinatıdır (X burundan, Y simetri düzleminden, Z gövde referans düzleminden).")
        lay.addWidget(self.help)
        conv = QGridLayout(); self.cv, self.cu, self.cr, self.cd = NumField("değer"), QComboBox(), QComboBox(), NumField("datum X (mm)")
        self.cu.addItems(LEN); self.cr.addItems(["nose (burun ucundan)", "tail (kuyruk ucundan öne)", "wing_le (MAC hücum kenarından arkaya)", "datum (burun koord. bilinen)"])
        for c_ in (self.cu, self.cr): c_.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon); c_.setMinimumContentsLength(8)
        self.cr_out = QLabel("→ burun referanslı X: —"); btn = QPushButton("Hesapla / seçili satıra uygula"); btn.clicked.connect(self.convert)
        conv.addWidget(QLabel("<b>Referans dönüştürücü:</b>"), 0, 0); conv.addWidget(self.cv, 0, 1); conv.addWidget(self.cu, 0, 2); conv.addWidget(self.cr, 0, 3)
        conv.addWidget(self.cd, 1, 1); conv.addWidget(btn, 1, 2, 1, 2); conv.addWidget(self.cr_out, 1, 0); conv.setColumnStretch(3, 1)
        lay.addLayout(conv); self.foot = QLabel(); self.status = QLabel("Koordinatlar ekipman kütle merkezine aittir; X burundan, Y simetri düzleminden (+ sağ), Z gövde referans düzleminden.")
        self.status.setWordWrap(True); self.foot.setWordWrap(True); lay.addWidget(self.foot); lay.addWidget(self.status)

    def _L(self): return self.p.ac.fuselage_length if self.p.ac else 0.6

    def add(self):
        n, k, m = self.PRESETS[self.preset.currentIndex()]
        if k == "boru": return self.add_tube()
        if k == "iniş takımı":
            n = "İniş takımı 1" if "1" in n else "İniş takımı 2"
            return self.p.add_equipment(Equipment(n, m, self._L() * (0.25 if "1" in n else 0.45), 0, -0.05, 0.03, 0.04, 0.10, k))
        self.p.add_equipment(Equipment(n, m, self._L() / 2, 0, 0, 0.05, 0.04, 0.03, k))

    def add_gear(self):
        names = {e.name for e in self.p.eq}
        for n, fr, m in (("İniş takımı 1", 0.25, 0.15), ("İniş takımı 2", 0.45, 0.30)):
            if n not in names: self.p.add_equipment(Equipment(n, m, self._L() * fr, 0, -0.05, 0.03, 0.04, 0.10, "iniş takımı"))

    def add_tube(self):
        import re
        nums = [int(m.group(1)) for e in self.p.eq if (m := re.fullmatch(r"Boru (\d+)", e.name))]
        return self.p.add_equipment(Equipment(f"Boru {max(nums, default=0) + 1}", 0.05, self._L() / 2, 0, 0, 0.40, 0.02, 0.02, "boru"))

    def _hdr_help(self, c):
        key = self.HDR.get(self.COLS[c][1])
        if key: self.help.setHtml(help_data.html(key) + (help_data.html("eq_tube") if key == "eq_dim" else ""))

    def coord_dialog(self):
        from PyQt6.QtWidgets import QDialog
        d = QDialog(self); d.setWindowTitle("Ekipman koordinatları nasıl ölçülür?"); l = QVBoxLayout(d)
        c = ReferenceCanvas("geom"); c.show_key("eq_xyz"); l.addWidget(c); b = QTextBrowser(); b.setMaximumHeight(110); b.setHtml(help_data.html("eq_x") + help_data.html("eq_y") + help_data.html("eq_z")); l.addWidget(b)
        d.resize(980, 860); d.show(); self._dlg = d; return d

    def remove(self):
        r = self.table.currentRow()
        if r >= 0: self.p.remove_equipment(r)

    def convert(self):
        try:
            v = self.cv.value()
            if v is None: raise ValidationError("Değer girin.")
            d = self.cd.value(); ref = self.cr.currentText().split()[0]
            ac = self.p.ac; x = to_nose_x(v * LEN[self.cu.currentText()], ref, fuselage_length_m=ac.fuselage_length if ac else None,
                                          wing_le_x_m=ac.mac_le_x if ac else None, datum_x_m=None if d is None else d * 1e-3)
        except (ValidationError, MissingDataError) as ex:
            self.cr_out.setText(f"Hata: {ex}"); return
        self.cr_out.setText(f"→ burun referanslı X: {x*1e3:.2f} mm")
        r = self.table.currentRow()
        if r >= 0: self.p.update_equipment(r, x=x)

    def _changed(self, item):
        if self._loading: return
        r, key = item.row(), self.COLS[item.column()][1]
        try:
            if key in ("name", "kind"): self.p.update_equipment(r, **{key: item.text().strip() or "—"})
            elif key == "fixed": self.p.update_equipment(r, fixed=item.checkState() == Qt.CheckState.Checked)
            else:
                t = item.text().strip().replace(",", ".")
                v = float(t) if t else None
                if key in ("xmin", "xmax", "ymin", "ymax"):
                    ax = key[0]; row = {c: self.table.item(r, i).text().strip() for i, (_, c) in enumerate(self.COLS)}
                    lo, hi = row[ax + "min"].replace(",", "."), row[ax + "max"].replace(",", ".")
                    rng = (float(lo) * 1e-3, float(hi) * 1e-3) if lo and hi else None
                    if rng and rng[0] > rng[1]: raise ValidationError("min ≤ maks olmalı.")
                    self.p.update_equipment(r, **{ax + "_range": rng})
                elif v is None: raise ValidationError("Boş bırakılamaz.")
                else: self.p.update_equipment(r, **{key: v * (1e-3 if key in self.MM else 1.0)})
            self.status.setText("✔ Güncellendi; CG ve denge yeniden hesaplandı.")
        except (ValidationError, ValueError) as ex:
            self.status.setText(f"<span style='color:#c00'>Reddedildi: {ex}</span>"); self.refresh()

    def refresh(self):
        self._loading = True; t = self.table
        if t.rowCount() != len(self.p.eq): t.setRowCount(len(self.p.eq))
        for r, e in enumerate(self.p.eq):
            rng = {"xmin": e.x_range[0] if e.x_range else None, "xmax": e.x_range[1] if e.x_range else None,
                   "ymin": e.y_range[0] if e.y_range else None, "ymax": e.y_range[1] if e.y_range else None}
            for c, (_, key) in enumerate(self.COLS):
                v = rng[key] if key in rng else getattr(e, key)
                if key == "fixed": txt = ""
                elif v is None: txt = ""
                elif key in self.MM: txt = f"{v*1e3:.2f}"
                elif key == "mass": txt = f"{v:.4g}"
                else: txt = str(v)
                it = t.item(r, c)
                if it is None:
                    it = QTableWidgetItem(); t.setItem(r, c, it)
                    if key == "fixed": it.setFlags(it.flags() | Qt.ItemFlag.ItemIsUserCheckable)
                if key == "fixed": it.setCheckState(Qt.CheckState.Checked if e.fixed else Qt.CheckState.Unchecked)
                else: it.setText(txt)
        an = self.p.analysis()
        if "mass" in an:
            self.foot.setText(f"<b>Toplam kütle:</b> {an['mass']:.3f} kg   <b>Ağırlık:</b> {an['weight']:.2f} N   "
                              f"<b>CG:</b> X = {an['cg'][0]*1e3:.1f} mm, Y = {an['cg'][1]*1e3:.2f} mm, Z = {an['cg'][2]*1e3:.1f} mm")
        else: self.foot.setText("Ekipman ekleyin.")
        self._loading = False; self.preview.redraw()
