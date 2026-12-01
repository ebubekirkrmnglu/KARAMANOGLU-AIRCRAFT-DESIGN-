"""Özel Qt bileşenleri: sayı alanı, su terazisi göstergesi, sürüklenebilir denge tuvali."""
from __future__ import annotations
from PyQt6.QtCore import Qt, QRectF, QPointF, pyqtSignal
from PyQt6.QtGui import QPainter, QColor, QPen, QBrush, QFont, QPainterPath
from PyQt6.QtWidgets import QWidget, QLineEdit, QLabel, QTextBrowser
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from core import ValidationError
from analysis import COLOR_HEX, gauge_long, gauge_lat
import plots, diagrams, help_data


class NumField(QLineEdit):
    """Boş = 'veri yok' (None). Sessiz varsayılan yoktur. Odak alınca yardım sinyali verir."""
    focused = pyqtSignal()

    def __init__(self, placeholder="—"):
        super().__init__(); self.setPlaceholderText(placeholder)

    def focusInEvent(self, e):
        super().focusInEvent(e); self.focused.emit()

    def value(self):
        t = self.text().strip().replace(",", ".")
        if not t: return None
        try: return float(t)
        except ValueError: raise ValidationError(f"Geçersiz sayı: '{self.text()}'")

    def setValue(self, v, nd=6):
        self.setText("" if v is None else f"{v:.{nd}g}")


class LevelGauge(QWidget):
    """Su terazisi görünümlü gösterge; bölgeler hesaplanan sınırlardan gelir."""
    def __init__(self, kind: str):
        super().__init__(); self.kind, self.g = kind, None; self.setMinimumHeight(170)

    def refresh(self, an):
        self.g = (gauge_long if self.kind == "long" else gauge_lat)(an); self.update()

    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height(); p.fillRect(self.rect(), QColor("#fbfcfe"))
        g = self.g
        p.setPen(QColor("#1f3b66")); f = QFont(); f.setBold(True); f.setPointSize(10); p.setFont(f)
        title = g["title"] if g else ("Boylamsal Denge (Longitudinal)" if self.kind == "long" else "Yanal Denge (Lateral)")
        p.drawText(QRectF(10, 4, w - 20, 22), Qt.AlignmentFlag.AlignLeft, title)
        if not g:
            f.setBold(False); p.setFont(f); p.setPen(QColor("#888"))
            p.drawText(QRectF(0, 0, w, h), Qt.AlignmentFlag.AlignCenter, "Gösterge için veri eksik\n(Aşama 1-2 ve ekipman listesi)"); return
        tube = QRectF(24, 54, w - 48, 40); path = QPainterPath(); path.addRoundedRect(tube, 20, 20)
        p.save(); p.setClipPath(path)
        span = g["hi"] - g["lo"]; X = lambda v: tube.left() + (v - g["lo"]) / span * tube.width()
        for a, b, c in g["zones"]: p.fillRect(QRectF(X(a), tube.top(), X(b) - X(a) + 1, tube.height()), QColor(COLOR_HEX[c]))
        p.restore(); p.setPen(QPen(QColor("#333"), 2)); p.setBrush(Qt.BrushStyle.NoBrush); p.drawPath(path)
        f.setBold(False); f.setPointSize(8); p.setFont(f)
        for pos, name in g["marks"]:
            x = X(pos); p.setPen(QPen(QColor("#000"), 1.5, Qt.PenStyle.DashLine)); p.drawLine(QPointF(x, tube.top() - 6), QPointF(x, tube.bottom() + 6))
            p.setPen(QColor("#000")); p.drawText(QRectF(x - 40, tube.top() - 22, 80, 14), Qt.AlignmentFlag.AlignCenter, name)
        v = min(max(g["value"], g["lo"]), g["hi"]); cx, r = X(v), 17
        p.setPen(QPen(QColor("#222"), 2.5)); p.setBrush(QBrush(QColor(255, 255, 255, 215))); p.drawEllipse(QPointF(cx, tube.center().y()), r, r)
        p.setBrush(QBrush(QColor(COLOR_HEX[g["color"]]))); p.drawEllipse(QPointF(cx, tube.center().y()), 6, 6)
        p.setPen(QColor("#444")); p.drawText(QRectF(24, tube.bottom() + 6, w / 2, 14), Qt.AlignmentFlag.AlignLeft, g["left"])
        p.drawText(QRectF(w / 2, tube.bottom() + 6, w / 2 - 24, 14), Qt.AlignmentFlag.AlignRight, g["right"])
        f.setBold(True); f.setPointSize(11); p.setFont(f); p.setPen(QColor(COLOR_HEX[g["color"]]).darker(130))
        p.drawText(QRectF(w - 220, 4, 210, 22), Qt.AlignmentFlag.AlignRight, g["label"])
        f.setBold(False); f.setPointSize(8); p.setFont(f); p.setPen(QColor("#222"))
        for i, line in enumerate(g["lines"]): p.drawText(QRectF(24, tube.bottom() + 24 + i * 14, w - 48, 14), Qt.AlignmentFlag.AlignLeft, line)


class BalanceCanvas(FigureCanvasQTAgg):
    """mode='side': yatay eksen X, sürükle → X.  mode='top': yatay eksen Y, sürükle → Y."""
    selected = pyqtSignal(int)
    message = pyqtSignal(str)

    def __init__(self, project, mode: str):
        self.fig = Figure(figsize=(8, 4.2), dpi=100); super().__init__(self.fig)
        self.p, self.mode, self.ax, self.sel, self.drag, self.zoom = project, mode, self.fig.add_subplot(111), None, None, False
        self.fig.subplots_adjust(left=0.07, right=0.98, top=0.93, bottom=0.20)
        self.mpl_connect("button_press_event", self._press); self.mpl_connect("motion_notify_event", self._move)
        self.mpl_connect("button_release_event", self._release)

    def redraw(self):
        an = self.p.analysis(); fn = plots.draw_side if self.mode == "side" else plots.draw_top
        fn(self.ax, self.p.ac, self.p.aero, self.p.eq, an, self.p.extras, self.sel, *([self.zoom] if self.mode == 'top' else []))
        if "cg" in an and self.p.ac is not None:
            t = f"Kütle {an['mass']:.3f} kg"
            t += f"\nX_CG {an['cg'][0]:.4f} m" if self.mode == "side" else f"\nY_CG {an['cg'][1]:.5f} m"
            if self.mode == "side" and "sm" in an: t += f"\nSM %{an['sm']['sm_percent']:.1f}"
            self.ax.text(0.01, 0.99, t, transform=self.ax.transAxes, va="top", fontsize=8,
                         bbox=dict(boxstyle="round", fc="white", alpha=0.85, ec="#999"))
        self.draw_idle()

    def _hit(self, ev):
        """Çakışan ekipmandan en küçük alanlı olanı seçer (büyük yapı kalemi küçükleri gizlemez)."""
        hits = []
        for i, e in enumerate(self.p.eq):
            if self.mode == "side": x0, z0, w, h = plots.side_rect(e); ok = x0 <= ev.xdata <= x0 + w and z0 <= ev.ydata <= z0 + h
            else: y0, x0, w, h = plots.top_rect(e); ok = y0 <= ev.xdata <= y0 + w and x0 <= ev.ydata <= x0 + h
            if ok: hits.append((w * h, i))
        return min(hits)[1] if hits else None

    def _press(self, ev):
        if ev.inaxes is not self.ax or ev.button != 1 or ev.xdata is None: return
        if getattr(self, 'toolbar', None) is not None and self.toolbar.mode: return   # yakınlaştırma/kaydırma aktifken sürükleme kapalı
        i = self._hit(ev)
        if i is None: return
        self.sel = i; self.selected.emit(i); e = self.p.eq[i]
        if e.fixed: self.message.emit(f"'{e.name}' kullanıcı tarafından SABİT tanımlı — taşınamaz."); self.redraw(); return
        self.drag = (i, ev.xdata - (e.x if self.mode == "side" else e.y))

    def _move(self, ev):
        if self.drag is None or ev.xdata is None: return
        i, off = self.drag; e = self.p.eq[i]; v = ev.xdata - off
        if self.mode == "side":
            lo, hi = e.x_range or (0.0, self.p.ac.fuselage_length); self.p.update_equipment(i, x=min(max(v, lo), hi))
        else:
            lo, hi = e.y_range or (-self.p.ac.span / 2, self.p.ac.span / 2); self.p.update_equipment(i, y=min(max(v, lo), hi))

    def _release(self, ev): self.drag = None


class ClickLabel(QLabel):
    """Tıklanınca ilgili terimin açıklamasını ve resmini gösterir; üstüne gelince ipucu çıkar. (Kırılmaz, kısa etiket.)"""
    clicked = pyqtSignal(str)

    def __init__(self, key: str, text: str | None = None):
        super().__init__(text if text is not None else help_data.label(key)); self.key = key
        self.setCursor(Qt.CursorShape.PointingHandCursor); self.setToolTip(help_data.tooltip(key)); self.setMinimumHeight(26)
        self.setStyleSheet("QLabel{color:#1f3b66;border-bottom:1px dotted #1f3b66;padding:2px 0px;}QLabel:hover{color:#d62728;border-bottom:1px solid #d62728;}")

    def mousePressEvent(self, e): self.clicked.emit(self.key)


class ReferenceCanvas(FigureCanvasQTAgg):
    """Uçak üç görünüşü (mode='geom') veya aerodinamik kavram çizimi (mode='aero'); g verilirse girilen değerlere göre CANLI çizilir.
    Kırmızı etiket kutuları fare ile sürüklenebilir (çerçeve dışına çıkmaz); yerleri sonraki çizimlerde hatırlanır."""
    def __init__(self, mode="geom"):
        self.fig = Figure(figsize=(8.5, 6.4), dpi=100); super().__init__(self.fig); self.mode = mode; self._offs, self._drag, self._key = {}, None, None
        self.mpl_connect("button_press_event", self._press); self.mpl_connect("motion_notify_event", self._move); self.mpl_connect("button_release_event", self._release); self.show_key(None)

    def show_key(self, key, g=None, vals=None, assumed=None):
        self._key = key
        if self.mode == "geom": diagrams.draw_reference(self.fig, key, g, vals, assumed)
        else: diagrams.draw_aero_reference(self.fig, key, g)
        for t in self.movables():
            o = self._offs.get((key, t.get_text()))
            if o is not None: t.xyann = o
        self.draw_idle()

    def movables(self): return [t for ax in self.fig.axes for t in ax.texts if getattr(t, "_movable", False)]

    def _bbox(self, t):
        """Yalnız kutunun (metin + dolgu) ekran sınırı; Annotation.get_window_extent ok çizgisini de kattığı için Text sürümü kullanılır."""
        from matplotlib.text import Text
        bb = Text.get_window_extent(t, self.get_renderer()); return bb.expanded(1.0, 1.0).padded(4)

    def _press(self, ev):
        if ev.button != 1 or ev.x is None: return
        for t in reversed(self.movables()):
            bb = self._bbox(t)
            if bb.x0 <= ev.x <= bb.x1 and bb.y0 <= ev.y <= bb.y1:
                self._drag = (t, ev.x, ev.y, tuple(t.xyann), bb); self.setCursor(Qt.CursorShape.ClosedHandCursor); return

    def _move(self, ev):
        if ev.x is None: return
        if self._drag is None:
            over = any((lambda bb: bb.x0 <= ev.x <= bb.x1 and bb.y0 <= ev.y <= bb.y1)(self._bbox(t)) for t in self.movables())
            self.setCursor(Qt.CursorShape.OpenHandCursor if over else Qt.CursorShape.ArrowCursor); return
        t, x0, y0, xy0, bb = self._drag; fb = self.fig.bbox
        dx = min(max(ev.x - x0, fb.x0 - bb.x0), fb.x1 - bb.x1); dy = min(max(ev.y - y0, fb.y0 - bb.y0), fb.y1 - bb.y1)      # kutu çerçevenin dışına çıkamaz
        k = 72.0 / self.fig.dpi; t.xyann = (xy0[0] + dx * k, xy0[1] + dy * k); self.draw_idle()

    def _release(self, ev):
        if self._drag is not None:
            t = self._drag[0]; self._offs[(self._key, t.get_text())] = tuple(t.xyann); self._drag = None; self.setCursor(Qt.CursorShape.ArrowCursor)


class ThreeViewCanvas(FigureCanvasQTAgg):
    """Üç görünüş. Numara rozetleri fareyle sürüklenebilir (eksen çerçevesinin dışına çıkmaz) ve ekipmana çizgiyle bağlıdır."""
    def __init__(self, project, compact=False):
        self.fig = Figure(figsize=(13, 8.5) if not compact else (5, 8), dpi=100); super().__init__(self.fig); self.p = project
        self.opts = dict(show_eq=True, show_nums=True, show_cgnp=True, show_dims=True, compact=compact)
        self._off, self._anns, self._drag, self._sig = {}, [], None, None
        self.mpl_connect("button_press_event", self._press); self.mpl_connect("motion_notify_event", self._move); self.mpl_connect("button_release_event", self._release)

    def redraw(self):
        sig = tuple((e.name, e.kind) for e in self.p.eq)
        if sig != self._sig: self._off.clear(); self._sig = sig               # ekipman listesi değişince eski kaydırmalar geçersiz
        self._anns = []; self._drag = None
        diagrams.draw_three_view(self.fig, self.p.ac, self.p.aero, self.p.eq, self.p.analysis(), self.p.extras, badge_off=self._off, badges_out=self._anns, **self.opts); self.draw_idle()

    def reset_badges(self): self._off.clear(); self.redraw()

    def _hit(self, ev):
        from matplotlib.text import Text
        for a in reversed(self._anns):
            if Text.contains(a, ev)[0]: return a
        return None

    def _press(self, ev):
        if ev.button != 1 or ev.x is None: return
        a = self._hit(ev)
        if a is not None: self._drag = a; self.setCursor(Qt.CursorShape.ClosedHandCursor)

    def _move(self, ev):
        if ev.x is None: return
        if self._drag is None: self.setCursor(Qt.CursorShape.OpenHandCursor if self._hit(ev) else Qt.CursorShape.ArrowCursor); return
        a = self._drag; ax = a._ax; x, y = ax.transData.inverted().transform((ev.x, ev.y)); xl, yl, d = ax.get_xlim(), ax.get_ylim(), a._d
        x = min(max(x, xl[0] + d / 2), xl[1] - d / 2); y = min(max(y, min(yl) + d / 2), max(yl) - d / 2)         # rozet eksen çerçevesinin dışına çıkamaz
        a.xyann = (x, y); self._off[a._num] = (x - a._c[0], y - a._c[1]); self.draw_idle()

    def _release(self, ev):
        if self._drag is not None: self._drag = None; self.setCursor(Qt.CursorShape.ArrowCursor)
