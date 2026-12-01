"""Mekanik: kanat yüklemesi, öneriler, çok borulu lonjeron dayanımı (Qt'siz). Tüm birimler SI: m, kg, N, Pa (E için GPa, σ için MPa girişi)."""
from __future__ import annotations
import math

G = 9.80665
# kanat yüklemesi (kg/m²) için betimleyici bantlar: ad, alt, üst, açıklama (RC pratiğinden kaba rehber)
WL_BANDS = [("Düşük", 0.0, 2.5, "yavaş, hafif model; sakin uçar, rüzgârda savrulur"), ("Orta", 2.5, 4.0, "kolay kalkış-iniş, dengeli"),
            ("Yüksek", 4.0, 7.5, "yüksek seyir hızı, rüzgâra dayanıklı; stall hızı yüksek"), ("Çok yüksek", 7.5, 13.0, "çok hızlı model; uzun pist, sert iniş")]
SCENARIOS = [("Düz uçuş (n = 1)", 1.0), ("Hafif türbülans (n = 2)", 2.0), ("Normal RC uçuşu ve çekiş (n = 4)", 4.0), ("Sert akrobasi / ani çekiş (n = 6)", 6.0)]
MATERIALS = {  # ad: (E [GPa], σ_u [MPa], yoğunluk [kg/m³])
    "Karbon tüp (CFRP)": (100, 600, 1550), "Cam elyaf tüp (GFRP)": (25, 300, 1900), "Alüminyum 6061-T6 tüp": (69, 270, 2700), "Balsa/kontrplak (lonjeron)": (4, 35, 400)}


def wing_loading(mass_kg: float, S: float) -> dict:
    wl = mass_kg / S
    return {"kg_m2": wl, "N_m2": wl * G}


def position(kg_m2: float) -> list[tuple]:
    return [(n, lo, hi, d, lo <= kg_m2 < hi or (hi == WL_BANDS[-1][2] and kg_m2 == hi)) for n, lo, hi, d in WL_BANDS]


def stall_speed(mass_kg: float, S: float, clmax: float, rho: float = 1.225) -> float:
    return math.sqrt(2 * mass_kg * G / (rho * S * clmax))


def advice(mass_kg: float, S: float, target_wl: float | None = None, v_design: float | None = None, clmax: float = 1.2, rho: float = 1.225) -> list[str]:
    wl = mass_kg / S; inside = [b[0] for b in position(wl) if b[4]]; out = []
    out.append(f"Kanat yüklemesi W/S = {mass_kg:.3f} kg / {S:.4f} m² = {wl:.2f} kg/m² ({wl*G:.1f} N/m²). Betimleme: {inside[0] + ' yükleme' if inside else 'standart bantların dışında'}.")
    vs = stall_speed(mass_kg, S, clmax, rho)
    out.append(f"Stall hızı ≈ {vs:.1f} m/s (CLmax = {clmax:.2f}); güvenli yaklaşma hızı ≈ {1.3*vs:.1f} m/s.")
    if v_design: out.append(f"Seyir hızı / stall hızı = {v_design/vs:.2f} (genelde ≥ 1.6–2 sağlıklıdır).")
    if target_wl:
        S_need, m_allow = mass_kg / target_wl, target_wl * S
        if abs(wl - target_wl) / target_wl < 0.03: out.append(f"Hedef yüklemeye ({target_wl:g} kg/m²) uygunsunuz.")
        elif wl > target_wl: out.append(f"Hedef {target_wl:g} kg/m² için yük fazla: kanat alanını ≈ {S_need:.4f} m² yapın (şimdi {S:.4f}) ya da kütleyi ≤ {m_allow:.3f} kg'a indirin (şimdi {mass_kg:.3f}).")
        else: out.append(f"Hedef {target_wl:g} kg/m² için yük az: alan ≈ {S_need:.4f} m² yeterli (şimdi {S:.4f}) ya da kütle ≈ {m_allow:.3f} kg olabilir.")
    return out


def span_loads(mass_kg: float, span: float, n: float = 4.0, nsta: int = 201):
    """Eliptik yük dağılımı, toplam kaldırma n·W. y: 0..b/2 (kökten uca). Döner: y, V(y), M(y), M_kök."""
    L = n * mass_kg * G; b2 = span / 2; y = [b2 * i / (nsta - 1) for i in range(nsta)]; w0 = L / 2 / (math.pi * b2 / 4)     # w = w0·√(1−(y/b2)²)

    def V(yy): return w0 * b2 / 2 * (math.acos(min(1.0, yy / b2)) - (yy / b2) * math.sqrt(max(0.0, 1 - (yy / b2) ** 2)))
    def M(yy): return w0 * b2 * b2 / 3 * max(0.0, 1 - (yy / b2) ** 2) ** 1.5 - yy * V(yy)
    Vs = [V(v) for v in y]; Ms = [M(v) for v in y]; return y, Vs, Ms, Ms[0]


def section(od: float, wall: float) -> dict:
    """Boru kesiti (m): I [m⁴], A [m²], c [m]."""
    ro, ri = od / 2, max(od / 2 - wall, 0.0); return dict(I=math.pi / 4 * (ro ** 4 - ri ** 4), A=math.pi * (ro ** 2 - ri ** 2), c=ro)


def tube_defaults(name: str) -> tuple[float, float, float]:
    return MATERIALS[name]


def multi_beam(mass_kg: float, span: float, tubes: list[dict], n: float = 4.0, sf: float = 1.5, nsta: int = 201) -> dict:
    """Her satır = merkez çizgisinden her iki yarı kanada simetrik uzanan bir boru (y0→y1, m), 'count' adet paralel.
    Aynı kesitte tüm borular aynı eğriliği (κ = M/ΣEI) paylaşır; yük, EI payına göre bölünür. tubes[i]: name, od, wall, E (GPa), su (MPa), rho, y0, y1, count."""
    if not tubes: raise ValueError("En az bir boru girin.")
    b2 = span / 2; y, V, M, M0 = span_loads(mass_kg, span, n, nsta); dy = y[1] - y[0]
    for t in tubes:
        if not (t["od"] > 0 and 0 < t["wall"] < t["od"] / 2): raise ValueError(f"{t['name']}: dış çap > 0 ve 0 < et kalınlığı < çap/2 olmalı.")
        if not (0 <= t["y0"] < t["y1"]): raise ValueError(f"{t['name']}: başlangıç < bitiş (≥ 0) olmalı.")
        if t["count"] < 1 or t["E"] <= 0 or t["su"] <= 0: raise ValueError(f"{t['name']}: adet ≥ 1, E ve σ_u > 0 olmalı.")
    sec = [section(t["od"], t["wall"]) for t in tubes]; EI, kap, uncovered = [], [], []
    for i, yy in enumerate(y):
        ei = sum(t["count"] * t["E"] * 1e9 * s["I"] for t, s in zip(tubes, sec) if t["y0"] - 1e-9 <= yy <= min(t["y1"], b2) + 1e-9)
        EI.append(ei); kap.append(M[i] / ei if ei > 0 else 0.0); uncovered.append(ei == 0 and M[i] > 0.01 * M0)
    res_t = []
    for t, s in zip(tubes, sec):
        smax, rf = 0.0, float("inf"); ymax = t["y0"]
        for i, yy in enumerate(y):
            if t["y0"] - 1e-9 <= yy <= min(t["y1"], b2) + 1e-9 and EI[i] > 0:
                sig = t["E"] * 1e9 * kap[i] * s["c"] / 1e6                          # MPa
                if sig > smax: smax, ymax = sig, yy
        rf = (t["su"] / smax) / sf if smax > 0 else float("inf")
        L = 2 * (min(t["y1"], b2) - t["y0"]); mass = t["count"] * s["A"] * t["rho"] * L
        res_t.append(dict(name=t["name"], sigma=smax, sigma_allow=t["su"] / sf, rf=rf, mass=mass, length=L, y_at=ymax, ok=rf >= 1.0))
    th = [0.0] * len(y); w = [0.0] * len(y)
    for i in range(1, len(y)): th[i] = th[i - 1] + 0.5 * (kap[i] + kap[i - 1]) * dy; w[i] = w[i - 1] + 0.5 * (th[i] + th[i - 1]) * dy
    rfs = [r["rf"] for r in res_t]; unc = any(uncovered)
    return dict(tubes=res_t, rf=min(rfs), tip=w[-1], tip_pct=100 * w[-1] / b2, M_root=M0, mass=sum(r["mass"] for r in res_t), uncovered=unc, ok=all(r["ok"] for r in res_t) and not unc,
                y=y, M=M, w=w, EI=EI, uncovered_from=next((y[i] for i, u in enumerate(uncovered) if u), None))
