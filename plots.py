"""Saf matplotlib çizimleri (hem arayüz hem PDF raporu kullanır)."""
from __future__ import annotations
from matplotlib.patches import Rectangle, Polygon
from analysis import COLOR_HEX

KIND_COLORS = {"batarya": "#f4b183", "motor": "#a9a9a9", "esc": "#ffd966", "uçuş kontrol": "#8fd3a6", "yardımcı bilgisayar": "#7fc8c8",
               "gps": "#9dc3e6", "kamera": "#c9a0dc", "telemetri": "#9dc3e6", "alıcı": "#9dc3e6",
               "servo": "#d9d9d9", "yakıt": "#f8cbad", "faydalı yük": "#ff9999",
               "iniş takımı": "#b7b7e6", "boru": "#d2b48c"}


def kcolor(kind: str) -> str:
    return KIND_COLORS.get((kind or "").lower(), "#cfd8e3")


def side_rect(e):
    w, h = e.length or 0.04, e.height or 0.03
    return e.x - w / 2, e.z - h / 2, w, h


def top_rect(e):
    """(y0, x0, genişlik_y, uzunluk_x) — üst görünüşte yatay eksen Y, düşey eksen X."""
    l, w = e.length or 0.04, e.width or 0.04
    return e.y - w / 2, e.x - l / 2, w, l


def _placeholder(ax, msg):
    ax.clear(); ax.axis("off")
    ax.text(0.5, 0.5, msg, transform=ax.transAxes, ha="center", va="center", fontsize=11, color="#666")


def _bands(ax, an, horizontal_axis_is_x=True):
    c = an.get("cg_limits")
    if c and horizontal_axis_is_x:
        ax.axvspan(c["allow_fwd"], c["allow_aft"], color="#f9c784", alpha=0.35, label="İzinli CG aralığı")
        ax.axvspan(c["target_fwd"], c["target_aft"], color="#6fcf97", alpha=0.45, label="Hedef CG aralığı")


def draw_side(ax, ac, aero, eq, an, ex, sel=None):
    if ac is None: return _placeholder(ax, "Önce Aşama 1'de uçak geometrisini uygulayın")
    ax.clear(); ax.axis("on")
    import diagrams as D
    g, _ = D.geometry_from(ac, ex); L = g["L"]; h = g["fus_h"]; w0 = g["wing"][0]; ht = g["ht"]
    ax.add_patch(Polygon(D.fus_side(g), fc="#eef2f7", ec="#44546a", lw=1.2, zorder=1))
    ax.add_patch(Polygon(D.lens(w0[1], w0[1] + w0[2], 0, .12 * w0[2]), fc="#9fb7d4", ec="#2f4b7c", zorder=2, label="Kanat"))
    ax.add_patch(Polygon(D.lens(ht["le"], ht["le"] + ht["c_root"], ht["z"], .12 * ht["c_root"]), fc="#7aa6c2", ec="#2f4b7c", zorder=2, label="Yatay kuyruk"))
    ax.add_patch(Polygon(D.vt_poly(g), fc="#c5d3e3", ec="#2f4b7c", zorder=1))
    _bands(ax, an)
    for i in sorted(range(len(eq)), key=lambda k: -(side_rect(eq[k])[2] * side_rect(eq[k])[3])):
        e = eq[i]; x0, z0, w, hh = side_rect(e)
        ax.add_patch(Rectangle((x0, z0), w, hh, fc=kcolor(e.kind), ec="#c00000" if i == sel else "#333",
                               lw=2.2 if i == sel else 0.8, ls="-" if not e.fixed else "--", zorder=4, alpha=0.88))
        ax.text(e.x, z0 + hh + 0.004, e.name, fontsize=6, ha="center", va="bottom", zorder=5)
    if "cg" in an:
        ax.plot(an["cg"][0], an["cg"][2], "o", ms=11, mfc="red", mec="k", zorder=6, label="Mevcut CG")
    if "np" in an:
        ax.plot(an["np"]["x_np"], 0, "D", ms=10, mfc="#1f77b4", mec="k", zorder=6, label="Neutral Point")
    ax.set_xlim(-0.04 * L, 1.04 * L); ax.set_ylim(-0.8 * h, max(1.0 * h, D.vt_base(g) + g['vt']['h'] + .05 * L)); ax.set_aspect("auto")
    ax.set_xlabel("X – burundan (m)"); ax.set_ylabel("Z (m)"); ax.grid(alpha=0.25)
    ax.set_title("Yan Görünüş (Side View) – burun solda", fontsize=10)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.17), fontsize=7, ncol=6, frameon=False)


def draw_top(ax, ac, aero, eq, an, ex, sel=None, zoom=False):
    if ac is None: return _placeholder(ax, "Önce Aşama 1'de uçak geometrisini uygulayın")
    ax.clear(); ax.axis("on")
    import diagrams as D
    g, _ = D.geometry_from(ac, ex); L, b = g["L"], g["b"]
    sw = lambda pts: [(y, x) for x, y in pts]
    ax.add_patch(Polygon(sw(D.fus_top(g)), fc="#eef2f7", ec="#44546a", zorder=1))
    ax.add_patch(Polygon(sw(D.planform_poly(g["wing"])), fc="#9fb7d4", ec="#2f4b7c", alpha=0.7, zorder=1, label="Kanat"))
    ax.add_patch(Polygon(sw(D.planform_poly(D.tail_st(g["ht"]))), fc="#7aa6c2", ec="#2f4b7c", alpha=0.8, zorder=1))
    lim = an.get("limits")
    if lim:
        ax.axvspan(-lim.y_allow, lim.y_allow, color="#f9c784", alpha=0.35, label="İzinli yanal CG")
        ax.axvspan(-lim.y_target, lim.y_target, color="#6fcf97", alpha=0.45, label="Hedef yanal CG")
    ax.axvline(0, color="k", lw=0.6, ls="-.")
    for i in sorted(range(len(eq)), key=lambda k: -(top_rect(eq[k])[2] * top_rect(eq[k])[3])):
        e = eq[i]; y0, x0, w, l = top_rect(e)
        ax.add_patch(Rectangle((y0, x0), w, l, fc=kcolor(e.kind), ec="#c00000" if i == sel else "#333",
                               lw=2.2 if i == sel else 0.8, ls="-" if not e.fixed else "--", zorder=4, alpha=0.88))
        ax.text(e.y, x0, e.name, fontsize=6, ha="center", va="bottom", zorder=5)
    if "lateral" in an:
        ax.plot(an["lateral"]["y_cg"], an["cg"][0], "o", ms=11, mfc="red", mec="k", zorder=6, label="Mevcut CG (Y,X)")
    hw = max(0.12 * L, 0.06) if zoom else 0.55 * b
    ax.set_xlim(-hw, hw); ax.set_ylim(1.04 * L, -0.04 * L); ax.set_aspect("auto" if zoom else "equal")
    ax.text(0.26, 0.96, "◄ SOL (Left)", transform=ax.transAxes, fontsize=8, ha="center"); ax.text(0.86, 0.96, "SAĞ (Right) ►", transform=ax.transAxes, fontsize=8, ha="center")
    ax.set_xlabel("Y (m)  [+ sağ kanat]"); ax.set_ylabel("X – burundan (m)"); ax.grid(alpha=0.25)
    ax.set_title("Üst Görünüş (Top View) – burun yukarıda", fontsize=10)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.12), fontsize=7, ncol=4, frameon=False)


def draw_gauge(ax, g):
    ax.clear()
    if g is None: return _placeholder(ax, "Gösterge için veri eksik")
    for a, b, c in g["zones"]:
        ax.barh(0, b - a, left=a, height=0.5, color=COLOR_HEX[c], edgecolor="none")
    for pos, name in g["marks"]:
        ax.axvline(pos, color="k", lw=1, ls=":"); ax.text(pos, 0.38, name, ha="center", fontsize=7)
    v = min(max(g["value"], g["lo"]), g["hi"])
    ax.plot(v, 0, "o", ms=14, mfc="white", mec="k", mew=2)
    ax.set_xlim(g["lo"], g["hi"]); ax.set_ylim(-0.6, 0.6); ax.set_yticks([])
    ax.set_title(f"{g['title']} — {g['label']}", fontsize=9, color=COLOR_HEX[g["color"]])
    ax.set_xlabel(g["left"] + "      " + g["right"], fontsize=7)
