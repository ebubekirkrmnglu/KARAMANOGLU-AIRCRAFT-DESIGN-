"""Referans çizimler (genel/kullanıcı uçağı, terim vurgulu) ve ölçekli üç görünüş. Saf matplotlib. Tüm çizimler geometri sözlüğü g'den üretilir."""
from __future__ import annotations
import numpy as np
from matplotlib.patches import Polygon, Rectangle, Ellipse, Circle
from matplotlib.ticker import FuncFormatter, MultipleLocator
from matplotlib.text import Annotation
from core import planform_metrics
from derive import ht_metrics, vt_metrics
from analysis import COLOR_HEX
import plots

HL = "#d62728"                       # vurgu rengi
EC, FC, WING_FC, TAIL_FC = "#34445a", "#e9eef5", "#b9cde6", "#a9c3de"


# ------------------------------------------------------------------ geometri modeli
def finalize(g):
    """Türetilen büyüklükleri ekler (kanat metrikleri, kuyruk metrikleri)."""
    m = planform_metrics(g["wing"]); g["m"], g["b"] = m, m["span"]
    g["htm"] = ht_metrics(dict(g["ht"], root_le=g["ht"]["le"])); g["vtm"] = vt_metrics(dict(g["vt"], root_le=g["vt"]["le"], height=abs(g["vt"]["h"])))
    return g


def make_gen():
    return finalize(dict(L=10.0, fus_type="fusi", fus_h=1.3, fus_w=1.1, nose=1.8, tail_cone=4.2, tail_h=.32, tail_w=.28, pod_len=0.0, boom_d=0.0,
                         wing=[(0.0, 3.2, 2.0), (6.0, 4.0, 1.2)], tail_type="conv", fin_y=0.0, vtail=None, ht=dict(le=8.1, c_root=1.3, c_tip=.9, span=4.4, tip_off=.35, z=.35),
                         vt=dict(le=7.9, c_root=1.9, c_tip=.95, h=1.9, tip_off=.9)))


GEN = make_gen()


def build_geometry(L=None, b=None, fus=None, wing_st=None, ht=None, vt=None, mac_le_hint=None, area_hint=None, tail=None):
    """Eksik değerleri genel oranlarla doldurarak çizim geometrisi üretir. -> (g, 'tahmin edilenler' listesi).
    fus: type(cyl|box|fusi|boom), height, width, diameter, nose, tail_cone, tail_h, tail_w, pod_len, boom_d.   tail: type, vtail, fin_y."""
    A, fus, tail = [], fus or {}, tail or {}
    if not L and not b and not wing_st: return make_gen(), ["tüm ölçüler (genel uçak)"]
    if not L: L = (b or 2.0) * .6; A.append("gövde uzunluğu")
    if not b: b = (2 * wing_st[-1][0]) if wing_st else 1.7 * L
    typ = fus.get("type") or "fusi"; g = dict(L=L, fus_type=typ, pod_len=0.0, boom_d=0.0)
    D = fus.get("diameter") or fus.get("height") or fus.get("width")
    if typ == "cyl":
        if not D: A.append("gövde çapı")
        D = D or .1 * L; g.update(fus_h=D, fus_w=D, nose=fus.get("nose") or 0.0, tail_cone=fus.get("tail_cone") or 0.0); g["tail_h"] = g["tail_w"] = fus.get("tail_h") or (D if not g["tail_cone"] else .3 * D)
    elif typ == "box":
        if not fus.get("height"): A.append("gövde yüksekliği")
        if not fus.get("width"): A.append("gövde genişliği")
        g.update(fus_h=fus.get("height") or .12 * L, fus_w=fus.get("width") or .1 * L, nose=0.0, tail_cone=0.0); g["tail_h"], g["tail_w"] = g["fus_h"], g["fus_w"]
    elif typ == "boom":
        pod = fus.get("pod_len") or .3 * L
        if not fus.get("pod_len"): A.append("pod uzunluğu")
        if not fus.get("boom_d"): A.append("boru çapı")
        g.update(pod_len=pod, fus_h=fus.get("height") or .45 * pod, fus_w=fus.get("width") or .4 * pod, boom_d=fus.get("boom_d") or .02 * L, nose=.25 * pod, tail_cone=.35 * pod); g["tail_h"], g["tail_w"] = g["boom_d"], g["boom_d"]
    else:
        for k, key, fr, nm in (("fus_h", "height", .12, "gövde yüksekliği"), ("fus_w", "width", .08, "gövde genişliği"), ("nose", "nose", .15, "burun uzunluğu"), ("tail_cone", "tail_cone", .35, "arka konik bölüm")):
            g[k] = fus.get(key) or fr * L
            if not fus.get(key): A.append(nm)
        g["tail_h"], g["tail_w"] = fus.get("tail_h") or .2 * g["fus_h"], fus.get("tail_w") or .2 * g["fus_w"]
    if wing_st and len(wing_st) >= 2: g["wing"] = [tuple(s) for s in wing_st]
    else:
        c = (area_hint / b) if area_hint else .13 * b; le = mac_le_hint if mac_le_hint is not None else .35 * L
        g["wing"] = [(0.0, le, c), (b / 2, le, c)]; A.append("kanat kesitleri (dikdörtgen kabul)")
    tt = tail.get("type") or "conv"; v = tail.get("vtail"); g["tail_type"], g["vtail"], g["fin_y"] = tt, None, tail.get("fin_y") or 0.0
    if tt in ("v", "a") and v:
        gam = np.radians(v["gamma"]); sgn = 1 if tt == "v" else -1; z0 = v.get("z") or 0.0
        g["vtail"] = dict(panel=v["panel"], gamma=v["gamma"], sign=sgn, z0=z0)
        g["ht"] = dict(le=v["root_le"], c_root=v["c_root"], c_tip=v["c_tip"], span=2 * v["panel"] * np.cos(gam), tip_off=v.get("tip_off") or 0.0, z=z0)
        g["vt"] = dict(le=v["root_le"], c_root=v["c_root"], c_tip=v["c_tip"], h=sgn * v["panel"] * np.sin(gam), tip_off=v.get("tip_off") or 0.0, z0=z0)
    else:
        if tt in ("v", "a"): g["tail_type"] = "conv"; A.append("V/A kuyruk")
        if ht: g["ht"] = dict(le=ht["root_le"], c_root=ht["c_root"], c_tip=ht["c_tip"], span=ht["span"], tip_off=ht.get("tip_off") or 0.0, z=ht.get("z") or 0.0)
        else:
            hs = .3 * b; g["ht"] = dict(le=.82 * L, c_root=.16 * hs, c_tip=.16 * hs, span=hs, tip_off=0.0, z=.25 * g["fus_h"]); A.append("yatay kuyruk")
        if vt: g["vt"] = dict(le=vt["root_le"], c_root=vt["c_root"], c_tip=vt["c_tip"], h=vt["height"], tip_off=vt.get("tip_off") or 0.0)
        else: g["vt"] = dict(le=.8 * L, c_root=.17 * L, c_tip=.1 * L, h=.15 * L, tip_off=.05 * L); A.append("dikey kuyruk")
        if g["tail_type"] == "t": g["ht"]["z"] = vt_base(g) + g["vt"]["h"]
        if g["tail_type"] == "h": g["vt"]["z0"] = g["ht"]["z"]
    return finalize(g), A


def geometry_from(ac, ex):
    """Uygulanmış projeden çizim geometrisi."""
    fus = dict(type=ex.get("fus_type"), height=ex.get("fuselage_height"), width=ex.get("fuselage_width"), diameter=ex.get("fus_d"), nose=ex.get("nose_length"), tail_cone=ex.get("tail_cone"),
               tail_h=ex.get("tail_h"), tail_w=ex.get("tail_w"), pod_len=ex.get("pod_len"), boom_d=ex.get("boom_d"))
    return build_geometry(ac.fuselage_length, ac.span, fus, ex.get("wing_st"), ex.get("ht"), ex.get("vt"), ac.mac_le_x, ac.wing_area,
                          dict(type=ex.get("tail_type"), vtail=ex.get("vtail"), fin_y=ex.get("fin_y")))


def _line(L, n, tc, h, th):
    n = min(n, .6 * L); tc = min(tc, L - n - .02 * L)
    pts = [(n * (1 - np.cos(p)), h / 2 * np.sin(p)) for p in np.linspace(0, np.pi / 2, 9)] if n > 1e-9 else [(0.0, h / 2)]
    if L - tc > pts[-1][0] + 1e-9: pts.append((L - tc, h / 2))
    pts.append((L, th / 2)); return pts


def _outline(g, hk, tk):
    L, h, th = g["L"], g[hk], g[tk]
    if g.get("fus_type") == "boom":
        pod = g["pod_len"]; pts = _line(pod, .25 * pod, .35 * pod, h, g["boom_d"]); pts.append((L, g["boom_d"] / 2)); return pts
    return _line(L, g["nose"], g["tail_cone"], h, th)


def _poly(top): return top + [(x, -z) for x, z in reversed(top)]
def fus_side(g): return _poly(_outline(g, "fus_h", "tail_h"))
def fus_top(g): return _poly(_outline(g, "fus_w", "tail_w"))


def fus_top_z(g, x):
    top = _outline(g, "fus_h", "tail_h"); return float(np.interp(x, [p[0] for p in top], [p[1] for p in top]))


def lens(x0, x1, z, t, n=18):
    s = np.linspace(0, 1, n); th = t / 2 * np.sqrt(s) * (1 - s) / 0.385
    return [(x0 + (x1 - x0) * a, z + b) for a, b in zip(s, th)] + [(x0 + (x1 - x0) * a, z - b) for a, b in zip(s[::-1], th[::-1])]


def planform_poly(st):
    right = [(le, y) for y, le, c in st] + [(le + c, y) for y, le, c in st][::-1]
    return right + [(x, -y) for x, y in right][::-1]


def tail_st(d): return [(0.0, d["le"], d["c_root"]), (d["span"] / 2, d["le"] + d["tip_off"], d["c_tip"])]


def vt_base(g): return g["vt"].get("z0", fus_top_z(g, g["vt"]["le"]) - .03 * g["fus_h"])


def vt_poly(g):
    d, zb = g["vt"], vt_base(g)
    return [(d["le"], zb), (d["le"] + d["tip_off"], zb + d["h"]), (d["le"] + d["tip_off"] + d["c_tip"], zb + d["h"]), (d["le"] + d["c_root"], zb)]


def _arrow(ax, p0, p1, color=HL, style="<->", lw=2.0, z=9):
    ax.annotate("", xy=p1, xytext=p0, arrowprops=dict(arrowstyle=style, color=color, lw=lw, shrinkA=0, shrinkB=0), zorder=z)


def _wrap(s, width=26):
    import textwrap
    return "\n".join(("\n".join(textwrap.wrap(p, width)) if len(p) > width else p) for p in s.split("\n"))


def _mk(ax, x, y, s, dx, dy, ha, va, color, fs):
    s = _wrap(s); fs = fs if len(s) < 40 else fs - 1
    t = ax.annotate(s, xy=(x, y), xytext=(dx, dy), textcoords="offset points", ha=ha, va=va, color=color, fontsize=fs, fontweight="bold", zorder=10,
                    bbox=dict(boxstyle="round,pad=0.2", fc="white", ec=color, lw=.8, alpha=.95), annotation_clip=False,
                    arrowprops=dict(arrowstyle="-", color=color, lw=.8, shrinkA=0, shrinkB=0, alpha=.7))
    t._movable = True; return t


def _label(ax, x, y, s, color=HL, fs=8.5, ha="center", va="center", bg="white"):
    return _mk(ax, x, y, s, 0, 0, ha, va, color, fs)


def _label_off(ax, x, y, s, dx, dy, ha, va, color=HL, fs=8.5):
    return _mk(ax, x, y, s, dx, dy, ha, va, color, fs)


def triad(ax, kind="side"):
    """Eksen oku: side→(+X,+Z), top→(+X,+Y), front→(+Y sola, +Z)."""
    kw = dict(xycoords="axes fraction", textcoords="axes fraction", zorder=11)
    ap = dict(arrowstyle="-|>", lw=2, color="k")
    if kind == "front":
        ox, oy = 0.50, 0.09
        ax.annotate("", xy=(ox - .15, oy), xytext=(ox, oy), arrowprops=ap, **kw); ax.text(ox - .01, oy + .05, "+Y (sağ kanat)", transform=ax.transAxes, va="bottom", ha="right", fontsize=8, fontweight="bold")
        ax.annotate("", xy=(ox, oy + .22), xytext=(ox, oy), arrowprops=ap, **kw); ax.text(ox, oy + .24, "+Z", transform=ax.transAxes, ha="center", fontsize=9, fontweight="bold")
    else:
        ox, oy = 0.80, 0.07
        ax.annotate("", xy=(ox + .12, oy), xytext=(ox, oy), arrowprops=ap, **kw); ax.text(ox + .125, oy, "+X", transform=ax.transAxes, va="center", fontsize=9, fontweight="bold")
        ax.annotate("", xy=(ox, oy + .26), xytext=(ox, oy), arrowprops=ap, **kw); ax.text(ox, oy + .28, "+Z" if kind == "side" else "+Y", transform=ax.transAxes, ha="center", fontsize=9, fontweight="bold")


class R:
    def __init__(self, axs): self.a = axs

    def xdim(self, v, x0, x1, yd, f0, f1, label, lx=None):
        a = self.a[v]
        for x, fy in ((x0, f0), (x1, f1)): a.plot([x, x], [fy, yd], color=HL, lw=.9, ls=":", zorder=8)
        _arrow(a, (x0, yd), (x1, yd)); _label_off(a, (x0 + x1) / 2 if lx is None else lx, yd, label, 0, 8, "center", "bottom")

    def ydim(self, v, y0, y1, xd, f0, f1, label, ly=None):
        a = self.a[v]
        for y, fx in ((y0, f0), (y1, f1)): a.plot([fx, xd], [y, y], color=HL, lw=.9, ls=":", zorder=8)
        _arrow(a, (xd, y0), (xd, y1)); _label_off(a, xd, (y0 + y1) / 2 if ly is None else ly, label, 8, 0, "left", "center")

    def poly(self, v, pts, label, lx, ly):
        a = self.a[v]; a.add_patch(Polygon(pts, fc=HL, ec=HL, alpha=.35, lw=2, zorder=7)); _label(a, lx, ly, label)

    def seg(self, v, p0, p1, label, lx, ly):
        a = self.a[v]; a.plot([p0[0], p1[0]], [p0[1], p1[1]], color=HL, lw=4, zorder=8, solid_capstyle="butt"); _label(a, lx, ly, label)

    def vline(self, v, x, y0, y1, label=None, ly=None):
        a = self.a[v]; a.plot([x, x], [y0, y1], color=HL, lw=2, ls="--", zorder=8)
        if label: _label(a, x, ly if ly is not None else y1, label)

    def pt(self, v, x, y, label, dx=0, dy=0, color=HL, marker="o"):
        a = self.a[v]; a.plot([x], [y], marker, color=color, ms=9, mec="k", zorder=11); _label(a, x + dx, y + dy, label, color=color)


def draw_gear_generic(axs, g):
    s, f = axs["side"], axs["front"]
    for x in (1.3, 4.6):
        s.plot([x, x], [-.6, -1.55], color="#555", lw=3, zorder=3); s.add_patch(Circle((x, -1.55), .3, fc="#444", ec="k", zorder=3))
    s.text(1.3, -2.15, "İniş takımı 1\n(ön)", ha="center", fontsize=7); s.text(4.6, -2.15, "İniş takımı 2\n(ana)", ha="center", fontsize=7)
    f.plot([0, 0], [-.6, -1.55], color="#555", lw=3); f.add_patch(Rectangle((-.12, -1.85), .24, .6, fc="#444", ec="k"))
    for y in (-1.6, 1.6):
        f.plot([y * .4, y], [-.5, -1.55], color="#555", lw=3); f.add_patch(Rectangle((y - .12, -1.85), .24, .6, fc="#444", ec="k"))


def base_views(axs, g, gear=False, titles=True):
    L, b, h = g["L"], g["b"], g["fus_h"]; s, t, f = axs["side"], axs["top"], axs["front"]
    w0, ht, vt = g["wing"][0], g["ht"], g["vt"]; zb = vt_base(g); tt = g.get("tail_type", "conv"); vtl = g.get("vtail")
    s.add_patch(Polygon(fus_side(g), fc=FC, ec=EC, lw=1.6, zorder=2))
    s.add_patch(Polygon(lens(w0[1], w0[1] + w0[2], 0, .12 * w0[2]), fc=WING_FC, ec=EC, zorder=3))
    s.add_patch(Polygon(vt_poly(g), fc=TAIL_FC, ec=EC, zorder=1))
    if not vtl: s.add_patch(Polygon(lens(ht["le"], ht["le"] + ht["c_root"], ht["z"], .12 * ht["c_root"]), fc=TAIL_FC, ec=EC, zorder=3))
    t.add_patch(Polygon(fus_top(g), fc=FC, ec=EC, lw=1.6, zorder=2))
    t.add_patch(Polygon(planform_poly(g["wing"]), fc=WING_FC, ec=EC, alpha=.85, zorder=1))
    t.add_patch(Polygon(planform_poly(tail_st(ht)), fc=TAIL_FC, ec=EC, alpha=.9, zorder=1))
    if tt == "h" and g["fin_y"]:
        for sg in (-1, 1): t.add_patch(Rectangle((vt["le"], sg * g["fin_y"] - .01 * L), vt["c_root"], .02 * L, fc=TAIL_FC, ec=EC, zorder=2))
    t.axhline(0, color="#777", lw=.8, ls="-.", zorder=0); t.axvline(0, color="#777", lw=.8, ls=":", zorder=0)
    if g.get("fus_type") == "box": f.add_patch(Rectangle((-g["fus_w"] / 2, -h / 2), g["fus_w"], h, fc=FC, ec=EC, lw=1.6, zorder=2))
    else: f.add_patch(Ellipse((0, 0), g["fus_w"], h, fc=FC, ec=EC, lw=1.6, zorder=2))
    f.add_patch(Rectangle((-b / 2, -.03 * h), b, .06 * h, fc=WING_FC, ec=EC, zorder=1))
    if vtl:       # V / A kuyruk: iki eğik panel
        gm = np.radians(vtl["gamma"]); dx, dz = vtl["panel"] * np.cos(gm), vtl["sign"] * vtl["panel"] * np.sin(gm)
        for sg in (-1, 1): f.plot([0, sg * dx], [vtl["z0"], vtl["z0"] + dz], color=EC, lw=6, solid_capstyle="round", zorder=1); f.plot([0, sg * dx], [vtl["z0"], vtl["z0"] + dz], color=TAIL_FC, lw=4, solid_capstyle="round", zorder=1)
    else:
        f.add_patch(Rectangle((-ht["span"] / 2, ht["z"] - .02 * h), ht["span"], .04 * h, fc=TAIL_FC, ec=EC, zorder=1))
        fins = [-g["fin_y"], g["fin_y"]] if (tt == "h" and g["fin_y"]) else [0.0]
        for fy in fins: f.add_patch(Polygon([(fy - .03 * vt["c_root"], zb), (fy - .02 * vt["c_root"], zb + vt["h"]), (fy + .02 * vt["c_root"], zb + vt["h"]), (fy + .03 * vt["c_root"], zb)], fc=TAIL_FC, ec=EC, zorder=1))
    f.axvline(0, color="#777", lw=.8, ls="-.", zorder=0); f.axhline(0, color="#777", lw=.8, ls=":", zorder=0)
    if gear: draw_gear_generic(axs, g)
    for a in (s, t, f): a.grid(alpha=.2)
    if titles:
        s.set_title("YAN GÖRÜNÜŞ (Side View)  –  burun solda, +X kuyruğa", fontsize=9, fontweight="bold")
        t.set_title("ÜST GÖRÜNÜŞ (Top View)  –  +Y yukarı = SAĞ kanat", fontsize=9, fontweight="bold")
        f.set_title("ÖNDEN GÖRÜNÜŞ (Front View)", fontsize=9, fontweight="bold")
    s.text(0, 1.05 * h, "X=0\nBURUN UCU", fontsize=7.5, ha="center", color="#555"); s.axvline(0, color="#777", lw=.8, ls=":", zorder=0)
    t.text(.02 * L, -.5 * b * .97, "SOL (−Y)", fontsize=8, color="#555"); t.text(.02 * L, .5 * b * .9, "SAĞ (+Y)", fontsize=8, color="#555")
    s.axhline(0, color="#777", lw=.8, ls="-.", zorder=0); s.text(L * 1.02, 0, "Z=0", fontsize=7.5, va="center", color="#555")
    t.text(L * 1.02, 0, "Y=0", fontsize=7.5, va="center", color="#555")
    f.text(0, .8 * h, "Önden bakınca pilotun SAĞ kanadı\nresmin SOL tarafında görünür", fontsize=7.5, ha="center", color="#555")
    triad(s, "side"); triad(t, "top"); triad(f, "front")


def _zext(g):
    """Çizimin düşey sınırları (ters V ve alt kuyruklar için aşağı da genişler)."""
    h = g["fus_h"]; zb = vt_base(g); vh = g["vt"]["h"]
    return min(-h / 2, zb + min(0.0, vh), g["ht"]["z"]), max(zb + max(0.0, vh), h / 2, g["ht"]["z"])


def set_limits(axs, g):
    L, b, h = g["L"], g["b"], g["fus_h"]; lo, hi = _zext(g); top = hi + .16 * L; bot = min(-.30 * L, lo - .08 * L)
    axs["side"].set_xlim(-.08 * L, 1.12 * L); axs["side"].set_ylim(bot, top)
    axs["top"].set_xlim(-.08 * L, 1.12 * L); axs["top"].set_ylim(-.62 * max(b, .5 * L), .62 * max(b, .5 * L))
    axs["front"].set_xlim(-.62 * b, .62 * b); axs["front"].set_ylim(bot, top)
    for a in axs.values(): a.set_aspect("equal", adjustable="box"); a.tick_params(labelsize=7)


# ---------------------------------------------------------------- vurgular
def _hl(R_, g, vals=None):
    L, b, half, h = g["L"], g["b"], g["b"] / 2, g["fus_h"]; s = L / 10; st = g["wing"]; m = g["m"]
    ht, vt = g["ht"], g["vt"]; zb = vt_base(g); hh = ht["span"] / 2; V = lambda k, t: t + (f"\n{vals[k]}" if vals and vals.get(k) else "")
    mac, mle, ym = m["mac"], m["mac_le_x"], m["y_mac"]; ztop = h / 2 + .12 * L; xtail = max(le + c for _, le, c in st) + .08 * L
    H = {}
    H["fuselage_length"] = lambda: (R_.xdim("side", 0, L, -.25 * L, 0, -.05 * h, V("fuselage_length", "Gövde uzunluğu L")), R_.xdim("top", 0, L, -.58 * b, 0, 0, "L"))
    typ = g.get("fus_type", "fusi"); nz = g["nose"] < 1e-6; nd = g["nose"] if not nz else .12 * L; tz = g["tail_cone"] < 1e-6; td = g["tail_cone"] if not tz else .15 * L
    nlab = ("Burun yuvarlama uzunluğu" if typ == "cyl" else "Burun konisi uzunluğu") + ("\n(örnek – girilmedi, burun düz)" if nz else "")
    H["nose_length"] = lambda: (R_.xdim("side", 0, nd, ztop, 0, .05 * h, V("nose_length", nlab)), R_.vline("side", nd, -.1 * h, ztop),
                                R_.xdim("top", 0, nd, -(g["fus_w"] / 2 + .1 * L), 0, -.05 * g["fus_w"], "Burun yuvarlama" if typ == "cyl" else "Burun konisi"))
    tlab = ("Kuyruk daralma uzunluğu" if typ == "cyl" else "Arka konik bölüm") + ("\n(örnek – girilmedi, daralma yok)" if tz else "")
    H["tail_cone"] = lambda: (R_.xdim("side", L - td, L, ztop, h / 2, g["tail_h"] / 2, V("tail_cone", tlab)), R_.vline("side", L - td, 0, ztop))
    H["fuselage_height"] = lambda: (R_.ydim("side", -h / 2, h / 2, .5 * L, .5 * L, .5 * L, V("fuselage_height", "Gövde yüksekliği")), R_.ydim("front", -h / 2, h / 2, g["fus_w"] / 2 + .08 * L, 0, 0, "Gövde yüksekliği"))
    H["fuselage_width"] = lambda: (R_.ydim("top", -g["fus_w"] / 2, g["fus_w"] / 2, .62 * L, .62 * L, .62 * L, V("fuselage_width", "Gövde genişliği"), ly=g["fus_w"] / 2 + .09 * L), R_.xdim("front", -g["fus_w"] / 2, g["fus_w"] / 2, -h / 2 - .1 * L, 0, 0, "Gövde genişliği"))
    H["tail_h"] = lambda: (R_.ydim("side", -g["tail_h"] / 2, g["tail_h"] / 2, L + .05 * L, L, L, V("tail_h", "Kuyruk ucu çapı" if typ == "cyl" else "Kuyruk ucu yüksekliği"), ly=-.18 * L),)
    H["tail_w"] = lambda: (R_.ydim("top", -g["tail_w"] / 2, g["tail_w"] / 2, L + .05 * L, L, L, V("tail_w", "Kuyruk ucu genişliği"), ly=.16 * L),)
    H["span"] = lambda: (R_.ydim("top", -half, half, xtail, st[-1][1] + st[-1][2], st[-1][1] + st[-1][2], V("span", "Kanat açıklığı b")), R_.xdim("front", -half, half, -.25 * L, -half, -half, "Kanat açıklığı b"))
    H["wing_area"] = lambda: (R_.poly("top", planform_poly(st), V("wing_area", "S: kanadın üstten görünen TOPLAM alanı\n(gövdenin içinden geçen kısım dahil)"), mle + mac * 3 + .1 * L, -half * .7),)
    H["mac"] = lambda: (R_.seg("top", (mle, ym), (mle + mac, ym), V("mac", "MAC"), mle + mac / 2, ym + .1 * b), R_.seg("top", (mle, -ym), (mle + mac, -ym), "", 0, 0),
                        R_.xdim("side", mle, mle + mac, .6 * h + .04 * L, 0, 0, "MAC", lx=mle + mac / 2))
    H["mac_le_x"] = lambda: (R_.seg("top", (mle, ym), (mle + mac, ym), "MAC", mle + mac + .08 * L, ym + .06 * b), R_.xdim("top", 0, mle, .5 * b + .08 * b, 0, ym, V("mac_le_x", "MAC hücum kenarı X")),
                             R_.vline("top", mle, 0, .5 * b + .08 * b), R_.xdim("side", 0, mle, ztop, 0, .05 * h, "MAC hücum kenarı X"), R_.vline("side", mle, 0, ztop))
    H["y_mac"] = lambda: (R_.ydim("top", 0, ym, mle - .06 * L, mle, mle, V("y_mac", "MAC'ın Y konumu"), ly=ym / 2), R_.seg("top", (mle, ym), (mle + mac, ym), "MAC", mle + mac + .06 * L, ym))
    H["taper"] = lambda: (R_.seg("top", (st[0][1], 0), (st[0][1] + st[0][2], 0), "c_kök", st[0][1] + st[0][2] / 2, -.05 * b), R_.seg("top", (st[-1][1], half), (st[-1][1] + st[-1][2], half), V("taper", "c_uç"), st[-1][1] + st[-1][2] / 2, half + .07 * b))
    H["sweep"] = lambda: (R_.seg("top", (st[0][1], 0), (st[-1][1], half), V("sweep", "Hücum kenarı (LE)"), (st[0][1] + st[-1][1]) / 2 - .09 * L, half * .5), R_.vline("top", st[0][1], 0, half, None))
    H["ar"] = lambda: (R_.ydim("top", -half, half, xtail, st[-1][1] + st[-1][2], st[-1][1] + st[-1][2], V("ar", "AR = b²/S")), R_.poly("top", planform_poly(st), "", 0, 0))
    for k in range(1, len(st) + 1):
        y, le, c = st[k - 1]
        H[f"af_y:{k}"] = (lambda y=y, le=le, c=c, k=k: (R_.ydim("top", 0, y, le - .08 * L, le, le, f"Y konumu (airfoil {k})", ly=max(y, .06 * b) / 2 + .02 * b) if y > 0 else R_.pt("top", le, 0, f"airfoil {k}: kök (Y=0)", .0, .08 * b),
                                         R_.seg("top", (le, y), (le + c, y), f"airfoil {k}", le + c + .06 * L, y)))
        H[f"af_chord:{k}"] = (lambda y=y, le=le, c=c, k=k: (R_.seg("top", (le, y), (le + c, y), V(f"af_chord:{k}", f"airfoil {k} kordu"), le + c / 2, y + .08 * b),))
        H[f"af_te:{k}"] = (lambda y=y, le=le, c=c, k=k: (R_.xdim("top", 0, le + c, *(lambda yd: (yd, 0, y))(y + .12 * b if y + .12 * b < .56 * b else y - .12 * b), V(f"af_te:{k}", f"T.E. uzaklığı (airfoil {k})")), R_.seg("top", (le, y), (le + c, y), "", 0, 0)))
        H[f"af_name:{k}"] = (lambda y=y, le=le, c=c, k=k: (R_.seg("top", (le, y), (le + c, y), f"airfoil {k}", le + c / 2, y + .08 * b),))
    H["af_count"] = lambda: tuple(R_.pt("top", le + c / 2, y, f"{i}", 0, .07 * b) for i, (y, le, c) in enumerate(st, 1))
    H["wing_type"] = lambda: (R_.poly("top", planform_poly(st), "kanat planformu", mle + mac * 3 + .1 * L, -half * .7),)
    H["ht_span"] = lambda: (R_.ydim("top", -hh, hh, ht["le"] + max(ht["c_root"], ht["tip_off"] + ht["c_tip"]) + .06 * L, ht["le"] + ht["tip_off"] + ht["c_tip"], ht["le"] + ht["tip_off"] + ht["c_tip"], V("ht_span", "Yatay kuyruk açıklığı")),
                            R_.xdim("front", -hh, hh, ht["z"] - .2 * h - .05 * L, -hh, -hh, "Yatay kuyruk açıklığı"))
    H["ht_c_root"] = lambda: (R_.seg("top", (ht["le"], 0), (ht["le"] + ht["c_root"], 0), V("ht_c_root", "kök kordu"), ht["le"] + ht["c_root"] / 2, -.07 * b),)
    H["ht_c_tip"] = lambda: (R_.seg("top", (ht["le"] + ht["tip_off"], hh), (ht["le"] + ht["tip_off"] + ht["c_tip"], hh), V("ht_c_tip", "uç kordu"), ht["le"] + ht["tip_off"] + ht["c_tip"] / 2, hh + .06 * b),)
    H["ht_root_le"] = lambda: (R_.xdim("top", 0, ht["le"], -hh - .08 * b, 0, 0, V("ht_root_le", "Kök hücum kenarı X")), R_.vline("top", ht["le"], -hh - .08 * b, 0), R_.xdim("side", 0, ht["le"], ztop, 0, ht["z"], "Kök hücum kenarı X"), R_.vline("side", ht["le"], ht["z"], ztop))
    H["ht_tip_off"] = lambda: (R_.xdim("top", ht["le"], ht["le"] + ht["tip_off"], hh + .06 * b, 0, hh, V("ht_tip_off", "ok mesafesi")), R_.vline("top", ht["le"], 0, hh + .06 * b))
    H["ht_z"] = lambda: (R_.ydim("side", 0, ht["z"], ht["le"] + ht["c_root"] + .05 * L, ht["le"] + ht["c_root"], ht["le"] + ht["c_root"], V("ht_z", "Z"), ly=ht["z"] + .15 * h), R_.ydim("front", 0, ht["z"], hh + .06 * b, hh, hh, "Yatay kuyruk Z", ly=ht["z"] + .15 * h))
    H["ht_area"] = lambda: (R_.poly("top", planform_poly(tail_st(ht)), V("ht_area", "S_t: yatay kuyruk\ntoplam alanı"), ht["le"] - .12 * L, -hh - .08 * b),)
    H["vt_height"] = lambda: (R_.ydim("side", zb, zb + vt["h"], vt["le"] + vt["c_root"] + .06 * L, vt["le"] + vt["c_root"], vt["le"] + vt["tip_off"] + vt["c_tip"], V("vt_height", "Dikey kuyruk\nyüksekliği")),
                              R_.ydim("front", zb, zb + vt["h"], .08 * L + vt["c_root"] * .1, 0, 0, "Dikey kuyruk\nyüksekliği"))
    H["vt_c_root"] = lambda: (R_.seg("side", (vt["le"], zb), (vt["le"] + vt["c_root"], zb), V("vt_c_root", "kök kordu"), vt["le"] + vt["c_root"] / 2, zb - .1 * h),)
    H["vt_c_tip"] = lambda: (R_.seg("side", (vt["le"] + vt["tip_off"], zb + vt["h"]), (vt["le"] + vt["tip_off"] + vt["c_tip"], zb + vt["h"]), V("vt_c_tip", "uç kordu"), vt["le"] + vt["tip_off"] + vt["c_tip"] / 2, zb + vt["h"] + .08 * L),)
    H["vt_root_le"] = lambda: (R_.xdim("side", 0, vt["le"], zb + vt["h"] + .08 * L, 0, zb, V("vt_root_le", "Kök hücum kenarı X")), R_.vline("side", vt["le"], zb, zb + vt["h"] + .08 * L))
    H["vt_tip_off"] = lambda: (R_.xdim("side", vt["le"], vt["le"] + vt["tip_off"], zb + vt["h"] + .06 * L, zb, zb + vt["h"], V("vt_tip_off", "ok mesafesi")), R_.vline("side", vt["le"], zb, zb + vt["h"] + .06 * L))
    H["vt_area"] = lambda: (R_.poly("side", vt_poly(g), V("vt_area", "S_v: dikey kuyruk\nyan alanı"), vt["le"] - .1 * L, zb + vt["h"] * .8),)
    H["fus_d"] = lambda: (R_.ydim("side", -h / 2, h / 2, .5 * L, .5 * L, .5 * L, V("fus_d", "Gövde çapı D")), R_.ydim("top", -g["fus_w"] / 2, g["fus_w"] / 2, .62 * L, .62 * L, .62 * L, "Gövde çapı D", ly=g["fus_w"] / 2 + .09 * L),
                          R_.ydim("front", -h / 2, h / 2, g["fus_w"] / 2 + .08 * L, 0, 0, "Çap D"))
    H["pod_len"] = lambda: (R_.xdim("side", 0, g["pod_len"] or .3 * L, ztop, 0, h / 2, V("pod_len", "Pod uzunluğu")),)
    H["boom_d"] = lambda: (R_.ydim("side", -(g["boom_d"] or .02 * L) / 2, (g["boom_d"] or .02 * L) / 2, .8 * L, .8 * L, .8 * L, V("boom_d", "Boru çapı"), ly=.1 * L),)
    H["wing_le_x"] = lambda: (R_.xdim("side", 0, st[0][1], ztop, 0, .05 * h, V("wing_le_x", "Burun ucu → kanat kökü hücum kenarı")), R_.vline("side", st[0][1], -.1 * h, ztop),
                              R_.xdim("top", 0, st[0][1], -(g["fus_w"] / 2 + .1 * L), 0, -.05 * g["fus_w"], "Burun ucu → kök hücum kenarı"), R_.vline("top", st[0][1], -(g["fus_w"] / 2 + .1 * L), 0))
    for k in range(1, len(st) + 1):
        y, le, c = st[k - 1]
        H[f"af_off:{k}"] = (lambda y=y, le=le, k=k: (R_.xdim("top", st[0][1], le, y + .1 * b if y + .1 * b < .56 * b else y - .1 * b, 0, y, V(f"af_off:{k}", f"LE kayması (airfoil {k})")), R_.vline("top", st[0][1], 0, y + .1 * b if y + .1 * b < .56 * b else y - .1 * b), R_.seg("top", (le, y), (le + st[k - 1][2], y), "", 0, 0)))
    H["fin_y"] = lambda: (R_.ydim("top", 0, g["fin_y"] or .2 * b, vt["le"] + vt["c_root"] + .05 * L, vt["le"] + vt["c_root"], vt["le"] + vt["c_root"], V("fin_y", "Dikey kuyruk Y konumu")), R_.ydim("front", 0, -(g["fin_y"] or .2 * b), ht["z"] - .15 * h, 0, 0, "Y"))
    vtl = g.get("vtail")
    if vtl:
        gm = np.radians(vtl["gamma"]); dx, dz, z0 = vtl["panel"] * np.cos(gm), vtl["sign"] * vtl["panel"] * np.sin(gm), vtl["z0"]
        H["v_panel"] = lambda: (R_.seg("front", (0, z0), (-dx, z0 + dz), V("v_panel", "Panel uzunluğu (eğim boyunca)"), -dx * .5 - .12 * L, z0 + dz * .5 + .06 * L),)
        H["v_gamma"] = lambda: (R_.seg("front", (0, z0), (-dx, z0 + dz), f"Γ = {vtl['gamma']:.0f}°  (dihedral)", -dx * .5 - .1 * L, z0 + dz * .5 + .06 * L), R_.vline("front", 0, z0, z0 + .02 * L, None), R_.seg("front", (0, z0), (-dx, z0), "", 0, 0))
    else:
        H["v_panel"] = H["v_gamma"] = lambda: ()
    for a_, b_ in (("v_c_root", "ht_c_root"), ("v_c_tip", "ht_c_tip"), ("v_root_le", "ht_root_le"), ("v_tip_off", "ht_tip_off"), ("v_z", "ht_z")): H[a_] = H[b_]
    def _arm():
        import derive
        x0 = derive.CURRENT_CG_X if derive.CURRENT_CG_X is not None else mle + .25 * mac; nm = "CG" if derive.CURRENT_CG_X is not None else "Kanat AC"
        return (R_.pt("side", x0, 0, nm, 0, -.5 * h, marker="D"), R_.pt("side", g["htm"]["ac_x"], ht["z"], "Kuyruk ¼-kord", 0, -.5 * h, marker="D"),
                R_.xdim("side", x0, g["htm"]["ac_x"], -.2 * L, 0, ht["z"], V("tail_arm", "Kuyruk kolu l_t")), R_.xdim("top", x0, g["htm"]["ac_x"], -.58 * b, 0, 0, "l_t"))
    H["tail_arm"] = _arm
    H["tail_vh"] = H["tail_vv"] = H["tail_arm"]
    return H


def _eq_xyz(R_, g):
    L, b, h = g["L"], g["b"], g["fus_h"]; ex, ey, ez = .43 * L, .14 * b, -.19 * h; w, hh = .09 * L, .03 * L
    for v, (px, py) in (("side", (ex, ez)), ("top", (ex, ey)), ("front", (-ey, ez))):
        R_.a[v].add_patch(Rectangle((px - w / 2, py - hh / 2), w, hh, fc="#f4b183", ec="k", zorder=6)); R_.a[v].plot([px], [py], "x", color="k", ms=9, zorder=12)
    R_.xdim("side", 0, ex, h / 2 + .12 * L, 0, ez, "X: burundan"); R_.ydim("side", 0, ez, ex + .13 * L, ex, 0, "Z", ly=ez - .05 * L)
    R_.xdim("top", 0, ex, -.58 * b, 0, 0, "X: burundan"); R_.ydim("top", 0, ey, ex + .15 * L, ex, 0, "Y: simetri düzleminden (+ sağ)", ly=ey + .08 * L)
    R_.xdim("front", 0, -ey, -.25 * L, 0, ez, "Y"); R_.ydim("front", 0, ez, -ey - .15 * L, -ey, 0, "Z: Z=0 düzleminden", ly=ez - .07 * L)
    R_.a["side"].text(ex, ez - .08 * L, "✕ = ekipmanın KÜTLE MERKEZİ", ha="center", fontsize=8, color="k")


def draw_reference(fig, key=None, g=None, vals=None, assumed=None):
    """Uçak üç görünüşü (g yoksa genel uçak) + seçili terimin ölçüsü kırmızı vurgulu. g verilirse girilen değerlere göre CANLI çizilir."""
    live = g is not None; g = g or GEN
    fig.clear(); gs = fig.add_gridspec(2, 2, width_ratios=[1.5, 1.4], height_ratios=[1, 1.45], hspace=.30, wspace=.12, left=.045, right=.99, top=.96, bottom=.05)
    axs = dict(side=fig.add_subplot(gs[0, 0]), top=fig.add_subplot(gs[1, 0]), front=fig.add_subplot(gs[0, 1]))
    info = fig.add_subplot(gs[1, 1]); info.axis("off")
    base_views(axs, g, gear=not live); set_limits(axs, g)
    r = R(axs); H = _hl(r, g, vals)
    if key == "eq_xyz": _eq_xyz(r, g)
    elif key in H: H[key]()
    info.text(0, 1, "NASIL OKUNUR?", fontsize=10, fontweight="bold", va="top")
    info.text(0, .88, "• Kırmızı = seçtiğiniz terimin neyi\n  ifade ettiği\n• X: burun ucundan kuyruğa (+)\n• Y: simetri düzleminden SAĞ kanada (+)\n• Z: gövde ref. düzleminden yukarı (+)\n" + ("• Çizim girdiğiniz değerlerle\n  CANLI yenilenir" if live else "• Çizim genel bir uçaktır (şematik)"), fontsize=8.5, va="top", linespacing=1.5)
    if assumed: info.text(0, .30, "Girilmediği için genel oranla\nçizilenler: " + ", ".join(assumed), fontsize=7.5, color="#a05a00", va="top", wrap=True)
    if key and key != "eq_xyz" and key not in H and not key.startswith("eq_"):
        info.text(0, .12, "Bu terim bir uzunluk/alan değil;\nçizimde ölçüsü yok. Açıklamaya bakın.", fontsize=8.5, color=HL, va="top")


# ===================================================================== AERO referans
def _inset(ax, kind):
    ax.clear(); ax.grid(alpha=.3); ax.tick_params(labelsize=7)
    a = np.linspace(-6, 12, 20)
    if kind in ("a_w", "a_t", "alpha0", "alpha_design"):
        slope, a0 = (.09, -2.0) if kind != "a_t" else (.06, 0.0)
        cl = slope * (a - a0); ax.plot(a, cl, color="#1f3b66", lw=2); ax.axhline(0, color="k", lw=.8); ax.axvline(0, color="k", lw=.8)
        ax.set_xlabel("hücum açısı α (°)", fontsize=8); ax.set_ylabel("CL" if kind != "a_t" else "CL,t", fontsize=8)
        if kind in ("a_w", "a_t"):
            ax.plot([2, 6, 6], [slope * (2 - a0), slope * (2 - a0), slope * (6 - a0)], color=HL, lw=2)
            _label(ax, 4, slope * (2 - a0) - .06, "Δα", fs=8); _label(ax, 7.2, slope * (4 - a0), "ΔCL", fs=8)
            ax.set_title("CLα = ΔCL/Δα  (eğim, 1/rad)", fontsize=8.5, color=HL, fontweight="bold")
        elif kind == "alpha0":
            ax.plot([a0], [0], "o", color=HL, ms=9, mec="k"); _label(ax, a0 + 1.8, .12, "α₀ (CL=0)", fs=8); ax.set_title("Sıfır kaldırma açısı", fontsize=8.5, color=HL, fontweight="bold")
        else:
            ax.plot([3], [slope * 5], "o", color=HL, ms=9, mec="k"); _label(ax, 3.5, slope * 5 + .17, "α_d (seyir)", fs=8); ax.set_title("Tasarım hücum açısı", fontsize=8.5, color=HL, fontweight="bold")
    elif kind == "eps":
        ax.plot(a, .38 * a, color="#1f3b66", lw=2); ax.set_xlabel("kanat hücum açısı α (°)", fontsize=8); ax.set_ylabel("downwash ε (°)", fontsize=8)
        ax.plot([2, 6, 6], [.76, .76, 2.28], color=HL, lw=2); _label(ax, 7.5, 1.5, "Δε", fs=8); _label(ax, 4, .35, "Δα", fs=8)
        ax.set_title("dε/dα = Δε/Δα", fontsize=8.5, color=HL, fontweight="bold")
    elif kind == "eta":
        ax.bar(["Serbest akım q", "Kuyruktaki q_t"], [1.0, .9], color=["#9db7d5", HL]); ax.set_ylim(0, 1.2); ax.set_title("η_t = q_t / q  (ör. 0.9)", fontsize=8.5, color=HL, fontweight="bold")
    elif kind == "sm":
        z = [(-.1, 0, "#d64545", "kararsız"), (0, .05, "#f08a24", "hassas"), (.05, .10, "#f2d43d", ""), (.10, .15, "#2e9e4f", "HEDEF"), (.15, .20, "#9ad66b", ""), (.20, .30, "#f08a24", "hantal")]
        for x0, x1, c, t in z: ax.barh(0, x1 - x0, left=x0, color=c, height=.5); ax.text((x0 + x1) / 2, 0, t, ha="center", va="center", fontsize=7, fontweight="bold")
        ax.set_xlim(-.1, .3); ax.set_yticks([]); ax.set_xlabel("Static Margin (MAC oranı)", fontsize=8); ax.set_title("Literatür özeti: %5–15 tipik, %10–15 varsayılan hedef", fontsize=8.5, color=HL, fontweight="bold")
    else: ax.axis("off")


def draw_aero_reference(fig, key=None, g=None):
    g = g or GEN; live = g is not GEN
    fig.clear(); gs = fig.add_gridspec(2, 2, height_ratios=[1.25, 1], hspace=.35, wspace=.18, left=.05, right=.98, top=.95, bottom=.07)
    s = fig.add_subplot(gs[0, :]); ins = fig.add_subplot(gs[1, 0]); t = fig.add_subplot(gs[1, 1])
    axs = dict(side=s, top=t, front=fig.add_axes([0, 0, .001, .001])); axs["front"].axis("off")
    base_views(axs, g, gear=False, titles=False); set_limits(axs, g); axs["front"].set_visible(False)
    s.set_title("Yan görünüş (kavramsal)" + (" – sizin uçağınız" if live else ""), fontsize=9, fontweight="bold"); t.set_title("Üst görünüş", fontsize=9, fontweight="bold")
    L, h = g["L"], g["fus_h"]; m = g["m"]; mle, mac = m["mac_le_x"], m["mac"]; w0 = g["wing"][0]; ht = g["ht"]
    acw, act = mle + .25 * mac, g["htm"]["ac_x"]; npx = acw + .35 * mac; cgx = npx - .15 * mac; r = R(axs); kind = "none"; hz = ht["z"]
    wing_hl = lambda: s.add_patch(Polygon(lens(w0[1], w0[1] + w0[2], 0, .24 * w0[2] * .6), fc=HL, ec=HL, alpha=.6, zorder=8))
    tail_hl = lambda: s.add_patch(Polygon(lens(ht["le"], ht["le"] + ht["c_root"], hz, .1 * ht["c_root"]), fc=HL, ec=HL, alpha=.6, zorder=8))
    zt = h / 2 + .1 * L
    if key == "a_w": wing_hl(); kind = "a_w"
    elif key == "a_t": tail_hl(); kind = "a_t"
    elif key == "x_ac_w":
        r.seg("side", (mle, 0), (mle + mac, 0), "MAC", mle + mac / 2, .45 * h); r.pt("side", acw, 0, "AC = ¼ MAC", 0, -.45 * h); r.xdim("side", 0, acw, zt, 0, 0, "x_ac,w (burundan)")
    elif key == "x_ac_t": r.pt("side", act, hz, "AC (¼ kord)", 0, -.5 * h); r.xdim("side", 0, act, zt, 0, hz, "x_ac,t (burundan)")
    elif key == "eta_t":
        tail_hl(); kind = "eta"
        for z in (-.4 * h, -.1 * h, .5 * h, .8 * h): _arrow(s, (-.05 * L, z), (.15 * L, z), color="#1f77b4", style="-|>", lw=1.5)
        for z in (hz - .1 * h, hz + .2 * h): _arrow(s, (ht["le"] - .14 * L, z), (ht["le"] - .02 * L, z), color="#1f77b4", style="-|>", lw=.9)
        _label(s, ht["le"] - .2 * L, .8 * h, "daha yavaş akış\n(kanat+gövde izi)", fs=7.5, color="#1f77b4")
    elif key == "deps_dalpha":
        wing_hl(); kind = "eps"; tail_hl()
        for z in (.3, 0, -.3): _arrow(s, (w0[1] + w0[2] + .01 * L, z * h * .5), (ht["le"] - .01 * L, z * h * .5 + hz - .55 * h * .5 - .2 * h), color="#1f77b4", style="-|>", lw=1.6)
        _label(s, (w0[1] + ht["le"]) / 2 + .1 * L, -.45 * h, "aşağı sapma ε\n(downwash)", fs=8, color="#1f77b4")
    elif key == "fuselage_np_shift":
        s.add_patch(Polygon(fus_side(g), fc=HL, ec=HL, alpha=.18, zorder=6)); r.pt("side", npx + .5 * mac, 0, "NP (kanat+kuyruk)", 0, .5 * h, color="#1f77b4", marker="D")
        r.pt("side", npx, 0, "NP (gövde dahil)", 0, -.5 * h, color=HL, marker="D"); _arrow(s, (npx + .45 * mac, 0), (npx + .05 * mac, 0), style="-|>", lw=3); _label(s, npx + .25 * mac, .95 * h, "ΔX_NP (öne, −)")
    elif key in ("sm_allow_min", "sm_allow_max", "sm_target_min", "sm_target_max"):
        kind = "sm"; r.pt("side", cgx, 0, "CG", 0, -.5 * h, marker="o"); r.pt("side", npx, 0, "NP", 0, .5 * h, color="#1f77b4", marker="D")
        r.xdim("side", cgx, npx, -.18 * L, 0, 0, "SM·MAC = X_NP − X_CG"); r.seg("side", (mle, -.1 * L), (mle + mac, -.1 * L), "MAC", mle - .05 * L, -.1 * L)
    elif key in ("y_allow", "y_target"):
        w = .02 * g["b"] if key == "y_target" else .07 * g["b"]
        t.add_patch(Rectangle((-.05 * L, -w), 1.1 * L, 2 * w, fc=HL, alpha=.3, zorder=0)); _label(t, .5 * L, w + .08 * g["b"], "izinli/hedef yanal CG bandı  (±)")
        _arrow(t, (.3 * L, 0), (.3 * L, w), lw=2); t.plot([.43 * L], [0], "o", color="k", ms=8, zorder=12); _label(t, .43 * L, -w - .08 * g["b"], "Y_CG ≈ 0 (hedef)")
    if key in ("a_w", "a_t", "alpha0", "alpha_design"): kind = key
    _inset(ins, kind)
    if kind == "none": ins.text(.5, .5, "Bu terim için ek grafik yok.\nÜstteki çizime ve açıklamaya bakın.", ha="center", va="center", fontsize=9, transform=ins.transAxes)


# ===================================================================== KULLANICI ÜÇ GÖRÜNÜŞ
def _ticks(ax, axis, lo, hi):
    span = hi - lo
    step = next((s for s in (.01, .02, .05, .1, .2, .25, .5, 1.0) if span / s <= 14), 1.0)
    (ax.xaxis if axis == "x" else ax.yaxis).set_major_locator(MultipleLocator(step))
    (ax.xaxis if axis == "x" else ax.yaxis).set_major_formatter(FuncFormatter(lambda v, _: f"{v*1e3:.0f}"))



def _place_badges(fig, axs, items, offs, out):
    """Numara rozetleri: örtüşmeyecek biçimde otomatik yerleştirilir, fareyle sürüklenebilir (canvas), her rozet ekipmanın merkezine ince bir çizgiyle bağlıdır.
    offs[(görünüş, i)] = (dx, dy) kullanıcı kaydırması (veri birimi, ekipman merkezine göre); yoksa otomatik."""
    import math
    for v, lst in items.items():
        ax = axs[v]
        if not lst or not ax.get_visible(): continue
        ax.apply_aspect(); pos = ax.get_position(); xl, yl = ax.get_xlim(), ax.get_ylim()
        per_in = (xl[1] - xl[0]) / max(pos.width * fig.get_figwidth(), 1e-6); d = 0.23 * per_in           # rozet çapı ≈ 0.23 inç
        placed = [(cx + offs[(v, i)][0], cy + offs[(v, i)][1]) for i, cx, cy, w, hh in lst if (v, i) in offs]
        for i, cx, cy, w, hh in lst:
            if (v, i) in offs: px, py = placed[[k for k, (j, *_r) in enumerate([t for t in lst if (v, t[0]) in offs]) if j == i][0]]
            else:
                ok = lambda x, y: xl[0] + d / 2 <= x <= xl[1] - d / 2 and min(yl) + d / 2 <= y <= max(yl) - d / 2 and all(math.hypot(x - qx, y - qy) >= 1.15 * d for qx, qy in placed)
                cands = [(cx, cy)] if (w >= 1.8 * d and hh >= 1.8 * d) else []
                base = max(w, hh) / 2 + .6 * d
                for r in (base, base + 1.1 * d, base + 2.2 * d, base + 3.3 * d, base + 4.4 * d):
                    cands += [(cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a))) for a in (90, -90, 0, 180, 45, 135, -45, -135, 22, 158, -22, -158)]
                px, py = next(((x, y) for x, y in cands if ok(x, y)), None) or max(cands, key=lambda c: min([math.hypot(c[0] - qx, c[1] - qy) for qx, qy in placed] or [9e9]))
                placed.append((px, py))
            near = math.hypot(px - cx, py - cy) < 1e-9
            ax.plot([cx], [cy], "o", ms=2.8, color="#222", zorder=11)
            ann = ax.annotate(str(i + 1), xy=(cx, cy), xycoords="data", xytext=(px, py), textcoords="data", ha="center", va="center", fontsize=7.5, fontweight="bold", zorder=12,
                              bbox=dict(boxstyle="circle,pad=0.12", fc="white", ec="#222", lw=.6),
                              arrowprops=None if near else dict(arrowstyle="-", color="#222", lw=.9, shrinkA=0, shrinkB=0))
            ann._num, ann._c, ann._d, ann._ax = (v, i), (cx, cy), d, ax; out.append(ann)

def draw_three_view(fig, ac, aero, eq, an, ex, show_eq=True, show_nums=True, show_cgnp=True, show_dims=True, compact=False, badge_off=None, badges_out=None):
    fig.clear(); items = {"side": [], "top": [], "front": []}
    if ac is None:
        fig.text(.5, .5, "Üç görünüş için önce Aşama 1'de uçak geometrisini uygulayın", ha="center", fontsize=13, color="#666"); return
    g, assumed = geometry_from(ac, ex)
    if compact:      # dar alan: yalnız yan + üst görünüş (numaralar ekipman tablosundaki satır numaralarıdır)
        gs = fig.add_gridspec(2, 1, height_ratios=[1, 2.3], hspace=.32, left=.13, right=.98, top=.95, bottom=.07)
        axs = dict(side=fig.add_subplot(gs[0, 0]), top=fig.add_subplot(gs[1, 0]), front=fig.add_axes([0, 0, .001, .001])); leg = fig.add_axes([0, 0, .001, .001])
        axs["front"].set_visible(False); leg.set_visible(False)
    else:
        gs = fig.add_gridspec(2, 2, width_ratios=[2.1, 1.35], height_ratios=[1, 2.0], hspace=.30, wspace=.12, left=.045, right=.99, top=.95, bottom=.07)
        axs = dict(side=fig.add_subplot(gs[0, 0]), top=fig.add_subplot(gs[1, 0]), front=fig.add_subplot(gs[0, 1])); leg = fig.add_subplot(gs[1, 1]); leg.axis("off")
    base_views(axs, g, gear=False, titles=True)
    for a in axs.values():
        for tx in list(a.texts):
            if isinstance(tx, Annotation) and a is axs["front"] or tx.get_text() in ("X=0\nBURUN UCU", "Z=0", "Y=0", "SOL (−Y)", "SAĞ (+Y)", "+Z", "+Y (sağ kanat)") and a is axs["front"] or tx.get_text().startswith("Önden") or tx.get_text() in ("X=0\nBURUN UCU", "Z=0", "Y=0", "SOL (−Y)", "SAĞ (+Y)"): tx.remove()
    L, b, h = g["L"], g["b"], g["fus_h"]; zlo_g, zhi_g = _zext(g)
    zs = [e.z - (e.height or .03) / 2 for e in eq] + [zlo_g, -.6 * h]; zt = [e.z + (e.height or .03) / 2 for e in eq] + [zhi_g, h]
    zlo, zhi = min(zs) - .05 * L, max(zt) + .08 * L
    ymax = max(b / 2, max([abs(e.y) + (e.width or .04) / 2 for e in eq] + [0])) * 1.12
    axs["side"].set_xlim(-.08 * L, 1.12 * L); axs["side"].set_ylim(zlo, zhi)
    axs["top"].set_xlim(-.08 * L, 1.12 * L); axs["top"].set_ylim(-ymax, ymax)
    axs["front"].set_xlim(-ymax, ymax); axs["front"].set_ylim(zlo, zhi)
    for a in axs.values(): a.set_aspect("equal", adjustable="box"); a.tick_params(labelsize=7)
    _ticks(axs["side"], "x", 0, L); _ticks(axs["top"], "x", 0, L); _ticks(axs["top"], "y", -ymax, ymax); _ticks(axs["side"], "y", zlo, zhi); _ticks(axs["front"], "x", -ymax, ymax); _ticks(axs["front"], "y", zlo, zhi)
    axs["side"].set_xlabel("X – burun ucundan (mm)", fontsize=8); axs["side"].set_ylabel("Z (mm)", fontsize=8)
    axs["top"].set_xlabel("X – burun ucundan (mm)", fontsize=8); axs["top"].set_ylabel("Y (mm)   + = sağ kanat", fontsize=8)
    axs["front"].set_xlabel("−Y (mm)   ← sağ kanat bu tarafta", fontsize=8); axs["front"].set_ylabel("Z (mm)", fontsize=8)
    for v, t_ in (("side", "Z=0 gövde ref. düzlemi"), ("top", "Y=0 simetri düzlemi")): axs[v].text(L * 1.115, 0, t_, fontsize=7, rotation=90, va="center", ha="right", color="#555")
    axs["side"].text(0, zhi, "X=0 burun ucu", fontsize=7.5, ha="left", va="top", color="#555")
    axs["front"].text(-ymax * .98, zhi, "SAĞ (+Y)", fontsize=8, va="top", color="#555"); axs["front"].text(ymax * .98, zhi, "SOL (−Y)", fontsize=8, va="top", ha="right", color="#555")
    axs["top"].text(L * .01, ymax * .93, "SAĞ (+Y)", fontsize=8, va="top", color="#555"); axs["top"].text(L * .01, -ymax * .93, "SOL (−Y)", fontsize=8, color="#555")
    m = g["m"]; mle, ym = m["mac_le_x"], m["y_mac"]
    axs["top"].plot([mle, mle + m["mac"]], [ym, ym], color="#0b5394", lw=4, solid_capstyle="butt", zorder=6); axs["top"].text(mle + m["mac"] / 2, ym + .02 * L, "MAC", ha="center", fontsize=8, color="#0b5394", fontweight="bold")
    if show_dims:
        d = dict(arrowstyle="<->", color="#222", lw=1.1)
        axs["side"].annotate("", xy=(L, zlo + .03 * L), xytext=(0, zlo + .03 * L), arrowprops=d); axs["side"].text(L / 2, zlo + .045 * L, f"L = {L*1e3:.0f} mm", ha="center", fontsize=8, bbox=dict(fc="white", ec="none", pad=1))
        axs["top"].annotate("", xy=(L * 1.04, b / 2), xytext=(L * 1.04, -b / 2), arrowprops=d); axs["top"].text(L * 1.035, 0, f"b = {b*1e3:.0f} mm", rotation=90, va="center", ha="right", fontsize=8, bbox=dict(fc="white", ec="none", pad=1))
        axs["front"].annotate("", xy=(b / 2, zlo + .03 * L), xytext=(-b / 2, zlo + .03 * L), arrowprops=d); axs["front"].text(0, zlo + .06 * L, f"b = {b*1e3:.0f} mm", ha="center", fontsize=8, bbox=dict(fc="white", ec="none", pad=1))
    if show_eq:
        order = sorted(range(len(eq)), key=lambda k: -((eq[k].length or .04) * (eq[k].height or .03)))
        for i in order:
            e = eq[i]; c = plots.kcolor(e.kind); ls = "--" if e.fixed else "-"
            for v, (x0, y0, w, hh) in (("side", (e.x - (e.length or .04) / 2, e.z - (e.height or .03) / 2, e.length or .04, e.height or .03)),
                                       ("top", (e.x - (e.length or .04) / 2, e.y - (e.width or .04) / 2, e.length or .04, e.width or .04)),
                                       ("front", (-e.y - (e.width or .04) / 2, e.z - (e.height or .03) / 2, e.width or .04, e.height or .03))):
                axs[v].add_patch(Rectangle((x0, y0), w, hh, fc=c, ec="#222", lw=1, ls=ls, alpha=.9, zorder=5))
                if show_nums: items[v].append((i, x0 + w / 2, y0 + hh / 2, w, hh))
    if show_nums: _place_badges(fig, axs, items, {} if badge_off is None else badge_off, [] if badges_out is None else badges_out)
    if show_cgnp and "cg" in an:
        x, y, z = an["cg"]
        for v, (px, py) in (("side", (x, z)), ("top", (x, y)), ("front", (-y, z))): axs[v].plot([px], [py], "o", ms=9 if v == "front" else 12, mfc="red", mec="k", zorder=13)
        for v in ("side", "top"): axs[v].axvline(x, color="red", lw=1, ls="--", zorder=4)
        axs["side"].text(x, zhi * .98, f"CG {x*1e3:.0f} ", color="red", fontsize=8, ha="right", va="top", fontweight="bold", bbox=dict(fc="white", ec="red", pad=1.5))
        if "np" in an:
            n = an["np"]["x_np"]
            for v in ("side", "top"): axs[v].axvline(n, color="#1f77b4", lw=1.3, ls="-.", zorder=4)
            axs["side"].plot([n], [0], "D", ms=10, mfc="#1f77b4", mec="k", zorder=13); axs["side"].text(n, zhi * .98, f" NP {n*1e3:.0f}", color="#1f77b4", fontsize=8, ha="left", va="top", fontweight="bold", bbox=dict(fc="white", ec="#1f77b4", pad=1.5))
    leg.text(0, 1, "EKİPMAN LİSTESİ", fontsize=9.5, fontweight="bold", va="top"); fs = 8 if len(eq) <= 18 else 6.5
    for k, e in enumerate(eq[:34]):
        leg.text(0, .945 - k * (.047 if len(eq) <= 18 else .027), f"{k+1:>2}  {e.name}  –  {e.mass:.3f} kg  (X {e.x*1e3:.0f}, Y {e.y*1e3:.0f}, Z {e.z*1e3:.0f})" + ("  [sabit]" if e.fixed else ""), fontsize=fs, va="top", family="DejaVu Sans")
    if assumed: fig.text(.5, .008, "Çizimde tahmin edilenler (girilmediği için): " + ", ".join(assumed) + "   |   ekipman konumları gerçek koordinattır", fontsize=7.5, ha="center", color="#a05a00")


def highlight_keys(g=None):
    """Resimde kırmızı vurgusu tanımlı terim anahtarları."""
    class _N:
        def __getattr__(self, n): return lambda *a, **k: None
    return set(_hl(_N(), g or GEN))
