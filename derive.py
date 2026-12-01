"""Kullanıcının girdiği ham ölçülerden türetilen her şey (Qt'den bağımsız)."""
from __future__ import annotations
import math
from core import (Aero, planform_metrics, classify_planform, cl_alpha_helmbold, downwash_gradient, alpha0_naca4, ValidationError, G)

RHO0 = 1.225   # kg/m³ (ISA deniz seviyesi)


def panel(c_root, c_tip, h, le, off):
    """Tek panel (yarım yüzey): alan, MAC, MAC hücum kenarı X, ¼ MAC (AC) X, AR (tam yüzey için h = yarı açıklık)."""
    if min(c_root, c_tip, h) <= 0: raise ValidationError("Kord ve açıklık/yükseklik > 0 olmalı.")
    lam = c_tip / c_root; mac = (2 / 3) * c_root * (1 + lam + lam ** 2) / (1 + lam)
    yc = h * (1 + 2 * lam) / (3 * (1 + lam)); xle = le + off * yc / h; S = (c_root + c_tip) / 2 * h
    return dict(S=S, mac=mac, mac_le_x=xle, ac_x=xle + .25 * mac, y_mac=yc, taper=lam,
                sweep_c4=math.degrees(math.atan2((le + off + .25 * c_tip) - (le + .25 * c_root), h)))


def ht_metrics(d):
    p = panel(d["c_root"], d["c_tip"], d["span"] / 2, d["root_le"], d.get("tip_off", 0.0))
    p["S"] *= 2; p["AR"] = d["span"] ** 2 / p["S"]; return p


def vt_metrics(d):
    p = panel(d["c_root"], d["c_tip"], d["height"], d["root_le"], d.get("tip_off", 0.0)); p["AR"] = d["height"] ** 2 / p["S"]; return p


TAIL_TYPES = {"conv": "Klasik kuyruk (yatay + dikey)", "t": "T-kuyruk (yatay, dikeyin üstünde)", "v": "V-kuyruk (V-tail)",
              "a": "A-kuyruk (ters V / inverted V)", "h": "H-kuyruk (yatay + iki dikey)"}


def tail_metrics(ex):
    """Kuyruk tipine göre ETKİN yatay (S_H) ve dikey (S_V) alanlar, AC konumları, kuyruk AR'si ve oku.
    V/A kuyruk: S_H = S·cos²Γ, S_V = S·sin²Γ (Raymer/Sadraey yaklaşımı)."""
    t = ex.get("tail_type", "conv")
    if t in ("v", "a"):
        v = ex.get("vtail")
        if not v: return None
        g = math.radians(v["gamma"]); p = panel(v["c_root"], v["c_tip"], v["panel"], v["root_le"], v.get("tip_off", 0.0)); St = 2 * p["S"]
        return dict(type=t, S_total=St, S_H=St * math.cos(g) ** 2, S_V=St * math.sin(g) ** 2, ac_x=p["ac_x"], ac_x_v=p["ac_x"], AR_h=(2 * v["panel"]) ** 2 / St,
                    sweep_h=p["sweep_c4"], gamma=v["gamma"], mac=p["mac"], surf=p, S_proj=St * math.cos(g))
    h = ex.get("ht")
    if not h: return None
    hm = ht_metrics(h); r = dict(type=t, S_H=hm["S"], ac_x=hm["ac_x"], AR_h=hm["AR"], sweep_h=hm["sweep_c4"], mac=hm["mac"], surf=hm, S_V=0.0, ac_x_v=None)
    if ex.get("vt"):
        vm = vt_metrics(ex["vt"]); n = 2 if t == "h" else 1; r.update(S_V=n * vm["S"], ac_x_v=vm["ac_x"], AR_v=vm["AR"])
    return r


CATEGORIES = {"mini": ("Mini İHA / genel RC", 0.50, 0.03), "glider": ("Planör (glider)", 0.50, 0.02),
              "sport": ("Sport / ev yapımı (homebuilt)", 0.50, 0.04), "ga": ("Genel havacılık, tek motor", 0.70, 0.04)}


CURRENT_CG_X = None            # Project.notify günceller: ekipman tablosundan hesaplanan X_CG (m); yoksa None
VH_RANGE, VV_RANGE = (0.30, 0.60), (0.02, 0.05)          # MIT 16.01 (Unified Eng.) Lab notları: V_H = 0.30–0.60, V_V = 0.02–0.05
RC_SH_FRAC, RC_SV_OVER_SH, RC_AR_H = (0.20, 0.25), (1 / 3, 1 / 2), (4.0, 6.0)   # RC pratiği (RCU forum: S_H ≈ %20–25 S; S_V ≈ 1/3–1/2 S_H; AR_h 4–6)


def tail_guide(ac, ex, cat="mini", x_cg="auto"):
    """Kuyruk kolu (MIT: CG ile kuyruk ortalama ¼-kord noktası arası), hacim katsayıları, ideal alanlar ve ölçüler.
    x_cg verilmezse/yoksa ekipmandan gelen CG kullanılır; hiç CG yoksa kanat AC (¼ MAC) referans alınır (uyarı ile)."""
    wm, tm = wing_metrics(ex), tail_metrics(ex)
    if not wm or not tm: return None
    if x_cg == "auto": x_cg = CURRENT_CG_X
    acw = ac.mac_le_x + .25 * ac.mac; ref = x_cg if x_cg is not None else acw; ref_name = "CG" if x_cg is not None else "kanat AC (CG henüz yok)"
    lt = tm["ac_x"] - ref; lv = (tm["ac_x_v"] if tm.get("ac_x_v") is not None else tm["ac_x"]) - ref
    if lt <= 0: return dict(error=f"Kuyruk ¼-kord noktası, {ref_name} noktasının ARKASINDA olmalı (kuyruk kolu > 0).")
    name, vh_t, vv_t = CATEGORIES[cat]; k = .95 if tm["type"] == "t" else 1.0; vh_t, vv_t = vh_t * k, vv_t * k
    S, mac, b = ac.wing_area, ac.mac, ac.span
    VH = tm["S_H"] * lt / (S * mac); VV = tm["S_V"] * lv / (S * b) if lv > 0 else 0.0
    SH_vol, SV_vol = vh_t * S * mac / lt, vv_t * S * b / max(lv, 1e-9)
    SH_i = min(SH_vol, RC_SH_FRAC[1] * S)                                         # hacim katsayısı yöntemi, RC üst sınırı (%25 S) ile sınırlı
    SV_i = min(max(SV_vol, SH_i * RC_SV_OVER_SH[0]), SH_i * RC_SV_OVER_SH[1])     # dikey alan: hacim katsayısı, S_H'nin 1/3–1/2'si aralığında
    inr = lambda v, r: r[0] <= v <= r[1]
    r = dict(cat=name, lt=lt, lv=lv, ref=ref_name, lt_over_mac=lt / mac, lt_over_L=lt / ac.fuselage_length, VH=VH, VV=VV, VH_t=vh_t, VV_t=vv_t, S_H=tm["S_H"], S_V=tm["S_V"],
             SH_i=SH_i, SV_i=SV_i, SH_vol=SH_vol, SV_vol=SV_vol, capped=SH_vol > RC_SH_FRAC[1] * S, ratio_H=tm["S_H"] / SH_i, ratio_V=(tm["S_V"] / SV_i) if SV_i > 0 else None, type=tm["type"], tm=tm,
             VH_ok=inr(VH, VH_RANGE), VV_ok=inr(VV, VV_RANGE), SH_frac=tm["S_H"] / S, SH_rc=(RC_SH_FRAC[0] * S, RC_SH_FRAC[1] * S), SH_rc_ok=inr(tm["S_H"] / S, (RC_SH_FRAC[0], 0.30)),
             SV_over_SH=(tm["S_V"] / tm["S_H"]) if tm["S_H"] > 0 else None)
    ARh, lam = 4.0, 0.6
    if tm["type"] in ("v", "a"):
        St_i = SH_i + SV_i; gam = math.degrees(math.atan(math.sqrt(SV_i / SH_i))); lam = 0.7; panel_i = math.sqrt(ARh * St_i) / 2
        c_r = St_i / (panel_i * (1 + lam)); r["ideal"] = dict(v_panel=panel_i, v_c_root=c_r, v_c_tip=lam * c_r, v_gamma=gam); r.update(S_tot_i=St_i, gamma_i=gam)
    else:
        n_f = 2 if tm["type"] == "h" else 1; hs = math.sqrt(ARh * SH_i); c_r = 2 * SH_i / (hs * (1 + lam)); ARv = 1.0 if tm["type"] == "t" else 1.5; lamv = 0.6
        hv = math.sqrt(ARv * SV_i / n_f); cv = 2 * (SV_i / n_f) / (hv * (1 + lamv))
        r["ideal"] = dict(ht_span=hs, ht_c_root=c_r, ht_c_tip=lam * c_r, vt_height=hv, vt_c_root=cv, vt_c_tip=lamv * cv)
    return r


def wing_metrics(ex):
    st = ex.get("wing_st")
    return planform_metrics([tuple(s) for s in st]) if st and len(st) >= 2 else None


def wing_type(ex):
    st = ex.get("wing_st"); return classify_planform([tuple(s) for s in st]) if st and len(st) >= 2 else None


AUTO_KEYS = ("a_w", "a_t", "x_ac_w", "x_ac_t", "deps_dalpha", "alpha0", "alpha_design")


def derive_aero(ac, ex, manual: dict, auto: dict):
    """-> (Aero, kaynak bilgisi {anahtar: 'otomatik'|'elle'|'eksik'}, türetilen ekstra {alpha0, alpha_design})."""
    info, v = {}, {}
    wm = wing_metrics(ex); ht = tail_metrics(ex)

    def pick(key, comp):
        if auto.get(key, True) and comp is not None: v[key] = comp; info[key] = "otomatik"
        else:
            v[key] = manual.get(key); info[key] = "elle" if v[key] is not None else "eksik"
    pick("a_w", cl_alpha_helmbold(wm["AR"], wm["sweep_c4"]) if wm else None)
    pick("a_t", cl_alpha_helmbold(ht["AR_h"], ht["sweep_h"]) if ht else None)
    pick("x_ac_w", (ac.mac_le_x + .25 * ac.mac) if ac else None)
    pick("x_ac_t", ht["ac_x"] if ht else None)
    pick("deps_dalpha", downwash_gradient(v["a_w"], wm["AR"]) if (wm and v["a_w"]) else None)
    for k in ("eta_t", "fuselage_np_shift"): v[k] = manual.get(k); info[k] = "elle" if v[k] is not None else "eksik"
    names = ex.get("airfoil_names") or []
    a0c = alpha0_naca4(names[0]) if names else None
    out = {}
    out["alpha0"] = a0c if (auto.get("alpha0", True) and a0c is not None) else manual.get("alpha0")
    info["alpha0"] = "otomatik (NACA 4 hane, ince profil teorisi)" if (auto.get("alpha0", True) and a0c is not None) else ("elle" if manual.get("alpha0") is not None else "eksik")
    ad = None
    if auto.get("alpha_design", True) and ac and v["a_w"] and out["alpha0"] is not None and ex.get("w_design") and ex.get("v_design"):
        cl = 2 * ex["w_design"] * G / (RHO0 * ex["v_design"] ** 2 * ac.wing_area); ad = out["alpha0"] + math.degrees(cl / v["a_w"])
        info["cl_design"] = cl
    out["alpha_design"] = ad if ad is not None else manual.get("alpha_design")
    info["alpha_design"] = "otomatik (CL = 2W/(ρV²S), α = α₀ + CL/CLα; ISA deniz seviyesi)" if ad is not None else ("elle" if manual.get("alpha_design") is not None else "eksik")
    return Aero(v["a_w"], v["a_t"], v["x_ac_w"], v["x_ac_t"], v["eta_t"], v["deps_dalpha"], v["fuselage_np_shift"]), info, out
