"""Aircraft Weight, Balance & Stability Analyzer - hesaplama motoru.

Koordinat sistemi: X=0 burun ucu (+ kuyruğa doğru), Y=0 simetri düzlemi
(+ sağ kanat), Z gövde referans düzleminden (+ yukarı). Tüm hesaplar SI.
"""
from __future__ import annotations
from dataclasses import dataclass, field, replace
from typing import Optional

G = 9.80665  # m/s^2
_UNITS = {"mm": 1e-3, "cm": 1e-2, "m": 1.0}


class ValidationError(ValueError):
    """Fiziksel olarak imkânsız giriş."""


class MissingDataError(ValueError):
    """Eksik veri nedeniyle kesin sonuç üretilemez."""


# ----------------------------------------------------------------- birimler
def to_si(value: float, unit: str = "m") -> float:
    if unit not in _UNITS:
        raise ValidationError(f"Desteklenmeyen birim: {unit}")
    return value * _UNITS[unit]


def to_nose_x(value_m: float, ref: str = "nose", *, fuselage_length_m: float | None = None,
              wing_le_x_m: float | None = None, datum_x_m: float | None = None) -> float:
    """Farklı referanslı ölçüyü burun referanslı X'e çevirir (hepsi + kuyruğa doğru).

    ref: 'nose' | 'tail' (kuyruk ucundan öne doğru ölçü) | 'wing_le' (kanat/MAC
    hücum kenarından arkaya doğru) | 'datum' (burun koordinatında bilinen datum).
    """
    if ref == "nose":
        return value_m
    if ref == "tail":
        if fuselage_length_m is None:
            raise MissingDataError("'tail' referansı için gövde uzunluğu gerekli.")
        return fuselage_length_m - value_m
    if ref == "wing_le":
        if wing_le_x_m is None:
            raise MissingDataError("'wing_le' referansı için kanat hücum kenarı X gerekli.")
        return wing_le_x_m + value_m
    if ref == "datum":
        if datum_x_m is None:
            raise MissingDataError("'datum' referansı için datum X gerekli.")
        return datum_x_m + value_m
    raise ValidationError(f"Bilinmeyen referans: {ref}")


# ------------------------------------------------------------------ modeller
@dataclass
class Equipment:
    name: str
    mass: float                 # kg
    x: float                    # m, burundan
    y: float = 0.0              # m, simetri düzleminden (+ sağ)
    z: float = 0.0              # m
    length: float = 0.0
    width: float = 0.0
    height: float = 0.0
    kind: str = "diğer"
    fixed: bool = False         # kullanıcı sabit konum tanımladıysa True
    x_range: Optional[tuple[float, float]] = None  # izinli yerleşim sınırı
    y_range: Optional[tuple[float, float]] = None

    def validate(self, fuselage_length: float | None = None):
        if not self.mass > 0:
            raise ValidationError(f"{self.name}: kütle > 0 olmalı.")
        for d in (self.length, self.width, self.height):
            if d < 0:
                raise ValidationError(f"{self.name}: boyut negatif olamaz.")
        if fuselage_length is not None and not (0 <= self.x <= fuselage_length):
            raise ValidationError(f"{self.name}: x={self.x:.3f} m gövde dışında.")


@dataclass
class Aircraft:
    name: str
    fuselage_length: float
    span: float
    mac: float
    wing_area: float
    mac_le_x: float             # MAC hücum kenarının burundan X'i
    htail_area: float = 0.0
    vtail_area: float = 0.0

    def validate(self):
        for k in ("fuselage_length", "span", "mac", "wing_area"):
            if not getattr(self, k) > 0:
                raise ValidationError(f"{k} > 0 olmalı.")
        if self.mac > self.span:
            raise ValidationError("MAC kanat açıklığından büyük olamaz.")
        if self.wing_area > self.span * self.mac * 1.5:
            raise ValidationError("Kanat alanı span×MAC ile tutarsız.")
        if not (0 <= self.mac_le_x <= self.fuselage_length):
            raise ValidationError("MAC hücum kenarı gövde dışında.")


@dataclass
class Aero:
    a_w: Optional[float] = None            # kanat CLα (1/rad)
    a_t: Optional[float] = None            # yatay kuyruk CLα (1/rad)
    x_ac_w: Optional[float] = None         # kanat AC, burundan (m)
    x_ac_t: Optional[float] = None         # kuyruk AC, burundan (m)
    eta_t: Optional[float] = None          # kuyruk etkinliği (q_t/q)
    deps_dalpha: Optional[float] = None    # downwash gradyanı
    fuselage_np_shift: Optional[float] = None  # gövde katkısı ΔX_NP (m, - öne)


@dataclass
class Limits:
    """Kullanıcının tanımladığı Static Margin sınırları (boyutsuz)."""
    sm_allow_min: float
    sm_allow_max: float
    sm_target_min: float
    sm_target_max: float
    y_allow: float = 0.01   # m, izinli yanal CG sapması
    y_target: float = 0.002  # m

    def validate(self):
        if not (self.sm_allow_min <= self.sm_target_min <= self.sm_target_max <= self.sm_allow_max):
            raise ValidationError("SM sınırları sırası: izinli_min ≤ hedef_min ≤ hedef_max ≤ izinli_max.")
        if not (0 <= self.y_target <= self.y_allow):
            raise ValidationError("Yanal sınırlar: 0 ≤ hedef ≤ izinli.")


# ------------------------------------------------------------- ağırlık / CG
def total_mass(eq: list[Equipment]) -> float:
    return sum(e.mass for e in eq)


def cg(eq: list[Equipment]) -> tuple[float, float, float]:
    m = total_mass(eq)
    if m <= 0:
        raise MissingDataError("CG için en az bir ekipman gerekli.")
    return (sum(e.mass * e.x for e in eq) / m,
            sum(e.mass * e.y for e in eq) / m,
            sum(e.mass * e.z for e in eq) / m)


def lateral_report(eq: list[Equipment]) -> dict:
    m = total_mass(eq)
    right = [e for e in eq if e.y > 0]
    left = [e for e in eq if e.y < 0]
    m_r, m_l = sum(e.mass for e in right), sum(e.mass for e in left)
    M_r = sum(e.mass * e.y * G for e in right)       # N·m (pozitif)
    M_l = sum(e.mass * -e.y * G for e in left)       # N·m (büyüklük)
    y_cg = sum(e.mass * e.y for e in eq) / m
    return dict(y_cg=y_cg, mass_right=m_r, mass_left=m_l,
                moment_right=M_r, moment_left=M_l,
                net_moment=(M_r - M_l),  # + sağ ağır
                heavy_side="sağ" if y_cg > 1e-9 else "sol" if y_cg < -1e-9 else "dengeli")


# ---------------------------------------------------------- NP ve Static Margin
def neutral_point(ac: Aircraft, aero: Aero) -> dict:
    req = ["a_w", "a_t", "x_ac_w", "x_ac_t", "eta_t", "deps_dalpha"]
    missing = [k for k in req if getattr(aero, k) is None]
    if missing:
        raise MissingDataError("Eksik aerodinamik veri: " + ", ".join(missing))
    if ac.htail_area <= 0:
        raise MissingDataError("Yatay kuyruk alanı gerekli.")
    if not (0 < aero.eta_t <= 1.2):
        raise ValidationError("η_t (0, 1.2] aralığında olmalı.")
    if aero.a_w <= 0 or aero.a_t <= 0:
        raise ValidationError("CLα değerleri pozitif olmalı.")
    k = aero.eta_t * aero.a_t * (1 - aero.deps_dalpha) * ac.htail_area / ac.wing_area
    x_wt = (aero.a_w * aero.x_ac_w + k * aero.x_ac_t) / (aero.a_w + k)
    shift = aero.fuselage_np_shift
    x_np = x_wt + (shift or 0.0)
    assumptions = ["Kanat + yatay kuyruk modeli, lineer aerodinamik, küçük açılar"]
    reliability = "orta"
    if shift is None:
        assumptions.append("Gövde katkısı ihmal edildi (ΔX_NP verilmedi) — NP gerçekte daha önde olabilir")
        reliability = "düşük-orta"
    return dict(x_np=x_np, x_np_mm=x_np * 1e3, x_np_wing_tail=x_wt, k_tail=k,
                method="Kanat-yatay kuyruk NP (gövde katkısı ayrı)",
                assumptions=assumptions, reliability=reliability)


def static_margin(x_np: float, x_cg: float, mac: float) -> dict:
    sm = (x_np - x_cg) / mac
    state = "pozitif (kararlı)" if sm > 1e-9 else "nötr" if abs(sm) <= 1e-9 else "negatif (kararsız)"
    return dict(sm=sm, sm_percent=sm * 100, state=state)


def cg_limits(x_np: float, mac: float, lim: Limits) -> dict:
    """SM sınırlarından CG sınırları. Büyük SM = ileri CG."""
    f = lambda sm: x_np - sm * mac
    return dict(allow_fwd=f(lim.sm_allow_max), allow_aft=f(lim.sm_allow_min),
                target_fwd=f(lim.sm_target_max), target_aft=f(lim.sm_target_min),
                target_cg=f(0.5 * (lim.sm_target_min + lim.sm_target_max)))


# ------------------------------------------------------------ denge göstergesi
COLORS = ("green", "lightgreen", "yellow", "orange", "red")


def zone_color(v: float, t_lo: float, t_hi: float, a_lo: float, a_hi: float) -> str:
    """Hedef bandından izinli banda doğru oransal renk (sınırlar kullanıcıdan)."""
    if v < a_lo or v > a_hi:
        return "red"
    if t_lo <= v <= t_hi:
        return "green"
    gap, dist = (t_lo - a_lo, t_lo - v) if v < t_lo else (a_hi - t_hi, v - t_hi)
    f = dist / gap if gap > 0 else 1.0
    return "lightgreen" if f <= 0.25 else "yellow" if f <= 0.5 else "orange"


def longitudinal_status(x_cg: float, cgl: dict) -> dict:
    col = zone_color(x_cg, cgl["target_fwd"], cgl["target_aft"], cgl["allow_fwd"], cgl["allow_aft"])
    mid = cgl["target_cg"]
    tag = "hedefte" if col == "green" else ("burun ağır" if x_cg < mid else "kuyruk ağır")
    return dict(color=col, label=tag, offset_from_target=x_cg - mid)


def lateral_status(y_cg: float, lim: Limits) -> dict:
    col = zone_color(abs(y_cg), 0, lim.y_target, 0, lim.y_allow)
    tag = "hedefte" if col == "green" else ("sağ ağır" if y_cg > 0 else "sol ağır")
    return dict(color=col, label=tag)


# ------------------------------------------------------- otomatik dengeleme
@dataclass
class Suggestion:
    strategy: str
    feasible: bool
    moves: list[tuple[str, float]] = field(default_factory=list)   # (ad, Δ m)
    ballast: Optional[tuple[float, float]] = None                  # (kg, konum m)
    new_value: float = 0.0
    note: str = ""


def _axis(e: Equipment, axis: str): return getattr(e, axis)


def _range(e: Equipment, axis: str, bound: float):
    r = e.x_range if axis == "x" else e.y_range
    return r if r else (-bound, bound)


def suggest(eq: list[Equipment], axis: str, target: float, *, bound: float,
            ballast_pos: float | None = None) -> list[Suggestion]:
    """axis 'x' veya 'y'. Hiçbir ekipmanı değiştirmez; yalnızca öneri üretir.

    Stratejiler: (1) en az hareket, (2) en az ağırlık ilavesi (balast), (3) en az
    yanal değişiklik (x ekseninde yalnız Y sabit tutularak çözülür).
    """
    m = total_mass(eq)
    cur = sum(e.mass * _axis(e, axis) for e in eq) / m
    need = (target - cur) * m                      # gerekli moment değişimi (kg·m)
    out: list[Suggestion] = []
    movable = [e for e in eq if not e.fixed]
    if abs(need) < 1e-12:
        return [Suggestion("zaten hedefte", True, new_value=cur)]

    # (1) en az hareket: önce tek ekipman, yoksa kapasiteye göre açgözlü dağıtım
    best = None
    for e in movable:
        lo, hi = _range(e, axis, bound)
        d = need / e.mass
        if lo <= _axis(e, axis) + d <= hi and (best is None or abs(d) < abs(best[1])):
            best = (e.name, d)
    if best:
        out.append(Suggestion("en az ekipman hareketi", True, [best], new_value=target,
                              note="tek ekipman taşıma"))
    else:
        rem, moves = need, []
        for e in sorted(movable, key=lambda e: -e.mass):
            lo, hi = _range(e, axis, bound)
            cap = (hi - _axis(e, axis)) if rem > 0 else (lo - _axis(e, axis))
            d = max(rem / e.mass, cap) if rem < 0 else min(rem / e.mass, cap)
            if abs(d) > 1e-12:
                moves.append((e.name, d)); rem -= d * e.mass
            if abs(rem) < 1e-12:
                break
        ok = abs(rem) < 1e-9
        out.append(Suggestion("en az ekipman hareketi", ok, moves,
                              new_value=target if ok else target - rem / m,
                              note="çoklu ekipman" if ok else "yerleşim sınırları yetersiz"))

    # (3) eşit kaydırma: tüm hareketli ekipman aynı miktarda kayar (en küçük azami yer değişimi)
    if movable:
        d = need / sum(e.mass for e in movable)
        ok = all(_range(e, axis, bound)[0] <= _axis(e, axis) + d <= _range(e, axis, bound)[1] for e in movable)
        out.append(Suggestion("eşit kaydırma (en küçük azami yer değişimi)", ok,
                              [(e.name, d) for e in movable], None, target if ok else cur,
                              "" if ok else "bazı ekipman yerleşim sınırını aşar"))

    # (2) en az ağırlık ilavesi: balast, m_b = M (target-cur)/(x_b-target)
    if ballast_pos is not None:
        den = ballast_pos - target
        mb = m * (target - cur) / den if abs(den) > 1e-12 else -1
        ok = mb > 0
        out.append(Suggestion("en az ağırlık ilavesi", ok, [], (mb, ballast_pos) if ok else None,
                              target if ok else cur,
                              "balast konumu hedefin yanlış tarafında" if not ok else ""))
    return out


def apply_moves(eq: list[Equipment], moves: list[tuple[str, float]], axis: str) -> list[Equipment]:
    """Kullanıcı onayladıktan sonra çağrılır; kopya döndürür."""
    d = dict(moves)
    return [replace(e, **{axis: _axis(e, axis) + d[e.name]}) if e.name in d else e for e in eq]


def full_analysis(ac: Aircraft, aero: Aero, eq: list[Equipment], lim: Limits) -> dict:
    ac.validate(); lim.validate()
    for e in eq:
        e.validate(ac.fuselage_length)
    x, y, z = cg(eq)
    npr = neutral_point(ac, aero)
    sm = static_margin(npr["x_np"], x, ac.mac)
    cgl = cg_limits(npr["x_np"], ac.mac, lim)
    lat = lateral_report(eq)
    return dict(mass=total_mass(eq), weight=total_mass(eq) * G, cg=(x, y, z), np=npr, sm=sm,
                cg_limits=cgl, longitudinal=longitudinal_status(x, cgl), lateral=lat,
                lateral_status=lateral_status(lat["y_cg"], lim))


# ------------------------------------------------------- yardımcı hesaplayıcılar
import math

# Literatür tabanlı başlangıç değerleri (kullanıcı değiştirebilir)
DEFAULT_SM = dict(sm_allow_min=0.05, sm_allow_max=0.20, sm_target_min=0.10, sm_target_max=0.15)
DEFAULT_Y_FRAC = dict(y_target=0.0025, y_allow=0.01)   # kanat açıklığına oran (literatür standardı yok; başlangıç önerisi)


def mac_trapezoid(c_root: float, c_tip: float, span: float, root_le_x: float, tip_le_offset: float) -> dict:
    """Trapez (yarım kanat) için S, MAC, MAC'ın y konumu ve MAC hücum kenarı X."""
    if c_root <= 0 or c_tip <= 0 or span <= 0: raise ValidationError("Kord ve açıklık > 0 olmalı.")
    lam = c_tip / c_root
    mac = (2 / 3) * c_root * (1 + lam + lam ** 2) / (1 + lam)
    y_mac = (span / 6) * (1 + 2 * lam) / (1 + lam)
    return dict(S=(c_root + c_tip) / 2 * span, mac=mac, y_mac=y_mac,
                mac_le_x=root_le_x + y_mac * tip_le_offset / (span / 2), taper=lam, AR=span ** 2 / ((c_root + c_tip) / 2 * span))


def cl_alpha_helmbold(AR: float, sweep_deg: float = 0.0, kappa: float = 1.0) -> float:
    """Sonlu kanat kaldırma eğimi (1/rad), Helmbold/Polhamus (M≈0). kappa = a0/(2π); sweep: maks. kalınlık çizgisi."""
    if AR <= 0 or kappa <= 0: raise ValidationError("AR ve kappa > 0 olmalı.")
    t = math.tan(math.radians(sweep_deg))
    return 2 * math.pi * AR / (2 + math.sqrt(4 + AR ** 2 * (1 + t * t) / kappa ** 2))


def downwash_gradient(a_w: float, AR_w: float) -> float:
    """dε/dα ≈ 2·CLα,w / (π·AR_w)  (Nelson / Etkin yaklaşımı, düşük hız)."""
    if a_w <= 0 or AR_w <= 0: raise ValidationError("CLα ve AR > 0 olmalı.")
    return 2 * a_w / (math.pi * AR_w)


def mac_panel(c_root: float, c_tip: float, length: float, root_le_x: float, tip_le_offset: float) -> dict:
    """Tek taraflı panel (dikey kuyruk gibi): S, MAC, MAC hücum kenarı X ve ¼-MAC noktası X."""
    if c_root <= 0 or c_tip <= 0 or length <= 0: raise ValidationError("Kord ve yükseklik > 0 olmalı.")
    lam = c_tip / c_root
    mac = (2 / 3) * c_root * (1 + lam + lam ** 2) / (1 + lam)
    y_mac = (length / 3) * (1 + 2 * lam) / (1 + lam)
    le = root_le_x + y_mac * tip_le_offset / length
    return dict(S=(c_root + c_tip) / 2 * length, mac=mac, y_mac=y_mac, mac_le_x=le, x_ac=le + 0.25 * mac, taper=lam)


# ------------------------------------------------ çok kesitli kanat (airfoil istasyonları)
def planform_metrics(st: list) -> dict:
    """st = [(y, le_x, chord), ...] y artan (0 = simetri düzlemi, son = yarı açıklık). Tam kanat (iki yarı) için S, MAC, MAC LE X, AR, taper, oklar.
    Her panel trapezdir; MAC = ΣMAC_i·S_i/ΣS_i ve MAC hücum kenarı alan merkezli doğrusal LE için tam olarak ağırlıklandırılır."""
    if len(st) < 2: raise ValidationError("En az 2 kesit (kök ve uç) gerekir.")
    ys = [s[0] for s in st]
    if any(b <= a for a, b in zip(ys, ys[1:])): raise ValidationError("Kesit Y konumları artan olmalı.")
    if any(s[2] <= 0 for s in st): raise ValidationError("Kord uzunlukları > 0 olmalı.")
    Ssum = Msum = Xsum = Ysum = 0.0
    for (y0, x0, c0), (y1, x1, c1) in zip(st, st[1:]):
        h = y1 - y0; a = (c0 + c1) / 2 * h
        lam = c1 / c0; mac_i = (2 / 3) * c0 * (1 + lam + lam ** 2) / (1 + lam)
        yc = y0 + h * (1 + 2 * lam) / (3 * (1 + lam))           # panel alan merkezi (y)
        xle = x0 + (x1 - x0) * (yc - y0) / h
        Ssum += a; Msum += mac_i * a; Xsum += xle * a; Ysum += yc * a
    half = ys[-1]; S = 2 * Ssum; mac = Msum / Ssum
    (_, xr, cr), (_, xt, ct) = st[0], st[-1]
    sweep_le = math.degrees(math.atan2(xt - xr, half - ys[0])); sweep_c4 = math.degrees(math.atan2((xt + .25 * ct) - (xr + .25 * cr), half - ys[0]))
    return dict(S=S, mac=mac, mac_le_x=Xsum / Ssum, y_mac=Ysum / Ssum, span=2 * half, AR=(2 * half) ** 2 / S, taper=ct / cr,
                sweep_le=sweep_le, sweep_c4=sweep_c4, c_root=cr, c_tip=ct, root_le_x=xr, tip_le_offset=xt - xr)


def classify_planform(st: list) -> str:
    """Kanat tipini kesit değerlerinden otomatik belirler (Türkçe + İngilizce terim)."""
    m = planform_metrics(st); lam, sw, n = m["taper"], m["sweep_le"], len(st)
    swept = "geri oklu (swept-back)" if sw > 5 else "ileri oklu (forward-swept)" if sw < -5 else "oksuz (unswept)"
    if n >= 4 and lam < 0.2:
        half = st[-1][0] - st[0][0]; cr = st[0][2]
        err = max(abs(c - cr * math.sqrt(max(0.0, 1 - ((y - st[0][0]) / half) ** 2))) / cr for y, _, c in st[1:-1])
        if err < 0.08: return f"Eliptik'e yakın kanat (near-elliptical), taper λ={lam:.2f}"
    if n == 2:
        if abs(lam - 1) < 0.03:
            return "Dikdörtgen kanat (rectangular)" if abs(sw) < 2 else f"Sabit kordlu {swept} kanat (constant chord, swept)"
        if lam < 0.1 and sw > 35: return f"Delta / üçgen kanat (delta), LE oku {sw:.0f}°"
        if lam < 0.1: return f"Sivri uçlu trapezoidal kanat (pointed tip), λ={lam:.2f}, {swept}"
        return f"Trapezoidal kanat (tapered), λ={lam:.2f}, {swept}"
    kinds = []
    for (y0, x0, c0), (y1, x1, c1) in zip(st, st[1:]):
        l = c1 / c0; s = math.degrees(math.atan2(x1 - x0, y1 - y0))
        kinds.append("dikdörtgen" if abs(l - 1) < .03 and abs(s) < 2 else "oklu sabit kord" if abs(l - 1) < .03 else "trapezoidal")
    return f"Çok kesitli kanat ({n} airfoil, {n-1} panel): " + " + ".join(f"{i+1}. panel {k}" for i, k in enumerate(kinds)) + f"; genel λ={lam:.2f}, {swept}"


def alpha0_naca4(name: str):
    """NACA 4 hane (ör. 'NACA 2412') için ince-profil teorisiyle sıfır kaldırma açısı (°); tanınmazsa None."""
    import re
    m = re.search(r"(?i)naca\s*[-_ ]?(\d)(\d)(\d\d)", name or "")
    if not m: return None
    mc, p = int(m.group(1)) / 100, int(m.group(2)) / 10
    if mc == 0: return 0.0
    if p == 0: return None
    n = 4000; tot = 0.0
    for i in range(n):
        th = (i + .5) * math.pi / n; x = (1 - math.cos(th)) / 2
        dz = 2 * mc / p ** 2 * (p - x) if x < p else 2 * mc / (1 - p) ** 2 * (p - x)
        tot += dz * (math.cos(th) - 1) * math.pi / n
    return math.degrees(-tot / math.pi)
