"""Tüm analizi tek yerde toplar ve gösterge verisi üretir (Qt'den bağımsız)."""
from __future__ import annotations
from core import (Aircraft, Aero, Limits, Equipment, ValidationError, MissingDataError, G,
                  cg, total_mass, lateral_report, neutral_point, static_margin, cg_limits,
                  longitudinal_status, lateral_status, zone_color)

COLOR_HEX = {"green": "#2e9e4f", "lightgreen": "#9ad66b", "yellow": "#f2d43d",
             "orange": "#f08a24", "red": "#d64545"}


def analyze(ac, aero, lim, eq) -> dict:
    r: dict = {"missing": [], "errors": []}
    if ac is None: r["missing"].append("Aşama 1: uçak geometrisi uygulanmadı")
    if not eq: r["missing"].append("Aşama 5: ekipman listesi boş")
    if ac is not None:
        try: ac.validate()
        except ValidationError as ex: r["errors"].append(str(ex)); return r
    if eq:
        names = [e.name for e in eq]
        if len(set(names)) != len(names): r["errors"].append("Ekipman adları benzersiz olmalı."); return r
        try:
            for e in eq: e.validate(ac.fuselage_length if ac else None)
        except ValidationError as ex: r["errors"].append(str(ex)); return r
        r.update(mass=total_mass(eq), weight=total_mass(eq) * G, cg=cg(eq), lateral=lateral_report(eq))
    if lim is None:
        r["missing"].append("Aşama 2: hedef/izinli SM ve yanal sınırlar tanımlanmadı")
    else:
        try: lim.validate()
        except ValidationError as ex: r["errors"].append(str(ex)); lim = None
    if ac is not None and "cg" in r:
        try:
            npr = neutral_point(ac, aero)
            r["np"] = npr
            r["sm"] = static_margin(npr["x_np"], r["cg"][0], ac.mac)
            if lim:
                r["cg_limits"] = cg_limits(npr["x_np"], ac.mac, lim)
                r["longitudinal"] = longitudinal_status(r["cg"][0], r["cg_limits"])
        except MissingDataError as ex: r["missing"].append(f"Aşama 2/3: {ex}")
        except ValidationError as ex: r["errors"].append(str(ex))
    if lim and "lateral" in r:
        r["lateral_status"] = lateral_status(r["lateral"]["y_cg"], lim)
    r["limits"] = lim
    return r


def _zones(lo, hi, fn, n=200):
    out, step = [], (hi - lo) / n
    for i in range(n):
        a, b = lo + i * step, lo + (i + 1) * step
        c = fn((a + b) / 2)
        if out and out[-1][2] == c: out[-1] = (out[-1][0], b, c)
        else: out.append((a, b, c))
    return out


def gauge_long(an):
    if "cg_limits" not in an: return None
    c = an["cg_limits"]; span = c["allow_aft"] - c["allow_fwd"]
    lo, hi = c["allow_fwd"] - 0.35 * span, c["allow_aft"] + 0.35 * span
    z = _zones(lo, hi, lambda v: zone_color(v, c["target_fwd"], c["target_aft"], c["allow_fwd"], c["allow_aft"]))
    st = an["longitudinal"]
    return dict(title="Boylamsal Denge (Longitudinal)", lo=lo, hi=hi, value=an["cg"][0], zones=z,
                marks=[(c["target_cg"], "Hedef")], color=st["color"], label=st["label"].upper(),
                left="◄ BURUN AĞIR (Nose Heavy)", right="KUYRUK AĞIR (Tail Heavy) ►",
                lines=[f"Mevcut CG: {an['cg'][0]:.4f} m   Hedef CG: {c['target_cg']:.4f} m",
                       f"Neutral Point: {an['np']['x_np']:.4f} m   Static Margin: %{an['sm']['sm_percent']:.1f}",
                       f"İzinli CG: {c['allow_fwd']*1e3:.1f} – {c['allow_aft']:.4f} m"])


def gauge_lat(an):
    if "lateral_status" not in an: return None
    lim = an["limits"]; w = 1.6 * lim.y_allow
    z = _zones(-w, w, lambda v: zone_color(abs(v), 0, lim.y_target, 0, lim.y_allow))
    st, lat = an["lateral_status"], an["lateral"]
    return dict(title="Yanal Denge (Lateral)", lo=-w, hi=w, value=lat["y_cg"], zones=z,
                marks=[(0.0, "Hedef")], color=st["color"], label=st["label"].upper(),
                left="◄ SOL AĞIR (Left Heavy)", right="SAĞ AĞIR (Right Heavy) ►",
                lines=[f"Yanal CG: {lat['y_cg']:.5f} m   Hedef: 0 ± {lim.y_target:.4f} m",
                       f"Sol: {lat['mass_left']:.3f} kg / {lat['moment_left']:.3f} N·m   "
                       f"Sağ: {lat['mass_right']:.3f} kg / {lat['moment_right']:.3f} N·m",
                       f"İzinli: ±{lim.y_allow:.4f} m"])
