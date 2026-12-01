"""Mühendislik raporu: 20 maddelik içerik, PDF (reportlab) ve Excel (pandas/openpyxl) çıktısı."""
from __future__ import annotations
import io, os
from datetime import datetime
from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg
import matplotlib
from core import G
from analysis import gauge_long, gauge_lat
import plots, derive

EQUATIONS = [
    "X_CG = Σ(m_i·x_i) / Σm_i ;  Y_CG = Σ(m_i·y_i) / Σm_i ;  Z_CG = Σ(m_i·z_i) / Σm_i",
    "W = m·g  (g = 9.80665 m/s²)",
    "X_NP = (a_w·X_ac,w + η_t·a_t·(1−dε/dα)·(S_t/S_w)·X_ac,t) / (a_w + η_t·a_t·(1−dε/dα)·(S_t/S_w)) + ΔX_NP,gövde",
    "SM = (X_NP − X_CG) / MAC",
    "CG_ileri = X_NP − SM_max·MAC ;  CG_arka = X_NP − SM_min·MAC",
    "Ekipman taşıma: Δx = (X_hedef − X_CG)·M / m_i ;  Balast: m_b = M·(X_hedef − X_CG) / (X_b − X_hedef)",
]
DISCLAIMER = [
    "Bu çıktı tasarım ve ön değerlendirme amaçlıdır; CG'nin izinli aralıkta olması uçuşa elverişlilik veya dinamik kararlılık kanıtı değildir.",
    "Static Margin yalnızca boylamsal statik kararlılığı değerlendirir; yanal CG dengesi tek başına yönelme/yatış stabilitesini kanıtlamaz.",
    "CG limitleri kullanıcının tanımladığı SM sınırlarından türetilmiştir; uçağa özgü doğrulanmış uçuş zarfı verisiyle teyit edilmelidir.",
    "Dinamik kararlılık için uçuş dinamiği türevleri ve durum uzayı analizi ayrı bir modül olarak yapılmalıdır.",
]


def _f(v, nd=3, scale=1.0, unit=""):
    return "—" if v is None else f"{v*scale:.{nd}f}{unit}"


def collect(p) -> dict:
    an = p.analysis(); ac, ae, ex = p.ac, p.aero, p.extras
    d = dict(an=an, generated=datetime.now().strftime("%d.%m.%Y %H:%M"))
    d["general"] = [("Uçak adı", ac.name if ac else "—"), ("Konfigürasyon", ex.get("config", "—")),
                    ("Uçuş konfigürasyonu", ex.get("flight_config", "—")),
                    ("Tasarım hızı (m/s)", _f(ex.get("v_design"), 1)), ("Min / Maks hız (m/s)", f"{_f(ex.get('v_min'),1)} / {_f(ex.get('v_max'),1)}"),
                    ("Tasarım kütlesi (kg)", _f(ex.get("w_design"), 3)), ("Maks. kalkış kütlesi (kg)", _f(ex.get("w_mtow"), 3))]
    d["geometry"] = []
    if ac is not None:
        d["geometry"] = [("Gövde uzunluğu (m)", _f(ac.fuselage_length, 4)), ("Burun uzunluğu (m)", _f(ex.get("nose_length"), 4)),
                         ("Arka konik bölüm (m)", _f(ex.get("tail_cone"), 4)), ("Gövde yüksekliği / genişliği (m)", f"{_f(ex.get('fuselage_height'),4)} / {_f(ex.get('fuselage_width'),4)}"),
                         ("Kanat açıklığı b (m)", _f(ac.span, 4)), ("Kanat tipi (otomatik)", ex.get("wing_type", "—"))]
        wm = derive.wing_metrics(ex)
        if wm: d["geometry"] += [("Kanat alanı S (m²)", _f(wm["S"], 4)), ("MAC (m)", _f(wm["mac"], 4)), ("MAC hücum kenarı X (m)", _f(wm["mac_le_x"], 4)),
                                 ("MAC Y konumu (m)", _f(wm["y_mac"], 4)), ("Narinlik AR", _f(wm["AR"], 2)), ("Taper λ", _f(wm["taper"], 3)),
                                 ("Ok açısı LE / c/4 (°)", f"{wm['sweep_le']:.1f} / {wm['sweep_c4']:.1f}")]
        names = ex.get("airfoil_names") or []
        for k, (y, le, c) in enumerate(ex.get("wing_st") or [], 1):
            d["geometry"].append((f"Airfoil {k}" + (f" ({names[k-1]})" if k - 1 < len(names) and names[k-1] else ""), f"Y {y:.4f} m, kord {c:.4f} m, LE X {le:.4f} m, T.E. X {(le+c):.4f} m"))
        tm = derive.tail_metrics(ex)
        if tm:
            d["geometry"] += [("Kuyruk tipi", derive.TAIL_TYPES[tm["type"]]), ("Etkin yatay alan S_H (m²)", _f(tm["S_H"], 4)), ("Etkin dikey alan S_V (m²)", _f(tm["S_V"], 4)),
                              ("Kuyruk AC X (m)", _f(tm["ac_x"], 4)), ("Kuyruk AR", _f(tm["AR_h"], 2))]
            if tm["type"] in ("v", "a"): d["geometry"].append(("V/A dihedral Γ (°) / toplam alan (m²)", f"{tm['gamma']:.1f} / {tm['S_total']:.4f}"))
            g = derive.tail_guide(ac, ex, ex.get("tail_cat", "mini"))
            if g and "error" not in g:
                d["geometry"] += [("Kuyruk kolu l_t, CG→kuyruk ¼-kord (m)", f"{g['lt']:.3f} ({g['lt_over_mac']:.2f} × MAC; ref: {g['ref']})"), ("V_H / hedef", f"{g['VH']:.3f} / {g['VH_t']:.2f}"), ("V_V / hedef", f"{g['VV']:.3f} / {g['VV_t']:.3f}"),
                                  ("İdeal S_H / S_V (m²)", f"{g['SH_i']:.4f} / {g['SV_i']:.4f}")]
    src = lambda k: p.aero_info.get(k, "elle")
    d["aero"] = [("CLα kanat (1/rad)", f"{_f(ae.a_w, 3)}  [{src('a_w')}]"), ("CLα yatay kuyruk (1/rad)", f"{_f(ae.a_t, 3)}  [{src('a_t')}]"),
                 ("Kanat AC X (m)", f"{_f(ae.x_ac_w, 4)}  [{src('x_ac_w')}]"), ("Kuyruk AC X (m)", f"{_f(ae.x_ac_t, 4)}  [{src('x_ac_t')}]"),
                 ("Kuyruk etkinliği η_t", _f(ae.eta_t, 3)), ("dε/dα", f"{_f(ae.deps_dalpha, 3)}  [{src('deps_dalpha')}]"),
                 ("Gövde NP katkısı ΔX (m)", _f(ae.fuselage_np_shift, 4)),
                 ("Sıfır kaldırma açısı α₀ (°)", f"{_f(ex.get('alpha0'), 2)}  [{src('alpha0')}]"), ("Tasarım hücum açısı (°)", f"{_f(ex.get('alpha_design'), 2)}  [{src('alpha_design')}]")]
    rows = []
    for e in p.eq:
        rows.append([e.name, e.kind, e.mass, e.x, e.mass * e.x, e.y, e.mass * e.y, e.z, "Evet" if e.fixed else "Hayır"])
    d["equipment"] = rows
    s = []
    if "mass" in an:
        s += [("Toplam kütle (kg)", _f(an["mass"], 4)), ("Toplam ağırlık (N)", _f(an["weight"], 3)),
              ("Boylamsal CG X (m)", _f(an["cg"][0], 5)), ("Yanal CG Y (m)", _f(an["cg"][1], 5)),
              ("Düşey CG Z (m)", _f(an["cg"][2], 5))]
    if "np" in an:
        s += [("Neutral Point (m)", _f(an["np"]["x_np"], 4)), ("Neutral Point (m, burundan)", _f(an["np"]["x_np"], 4)),
              ("Static Margin (oran)", _f(an["sm"]["sm"], 4)), ("Static Margin (%)", _f(an["sm"]["sm_percent"], 2)),
              ("SM durumu", an["sm"]["state"]), ("NP yöntemi", an["np"]["method"]), ("NP güvenilirliği", an["np"]["reliability"])]
    if "cg_limits" in an:
        c = an["cg_limits"]
        s += [("İzinli CG aralığı (m)", f"{c['allow_fwd']:.4f} – {c['allow_aft']:.4f}"),
              ("Hedef CG aralığı (m)", f"{c['target_fwd']:.4f} – {c['target_aft']:.4f}"),
              ("Hedef CG (m)", _f(c["target_cg"], 4)),
              ("Boylamsal değerlendirme", f"{an['longitudinal']['label']} ({an['longitudinal']['color']})")]
    if "lateral" in an:
        l = an["lateral"]
        s += [("Sol kütle / moment", f"{l['mass_left']:.3f} kg / {l['moment_left']:.3f} N·m"),
              ("Sağ kütle / moment", f"{l['mass_right']:.3f} kg / {l['moment_right']:.3f} N·m")]
    if "lateral_status" in an:
        s.append(("Yanal değerlendirme", f"{an['lateral_status']['label']} ({an['lateral_status']['color']})"))
    d["summary"] = s
    d["assumptions"] = (an["np"]["assumptions"] if "np" in an else []) + (["CLα, dε/dα, AC konumları geometriden otomatik (yarı ampirik: Helmbold, 2·CLα/(π·AR), ¼ MAC) hesaplandı; kesin değerler için XFLR5/CFD/tünel verisi kullanılabilir."] if any(str(v).startswith("otomatik") for v in p.aero_info.values()) else []) + [
        "Ekipman X/Y/Z koordinatları kütle merkezine aittir.", "Yapı/gövde kütlesi ekipman listesinde ayrı kalem olarak verilmelidir.",
        "Çizimler şematiktir (kuyruk ve gövde ölçüleri çizim amaçlıdır)."]
    lim = p.lim
    if lim and all(abs(getattr(lim, k) - v) < 1e-9 for k, v in __import__("core").DEFAULT_SM.items()):
        d["assumptions"].append("SM sınırları literatür tabanlı varsayılan değerlerdir (izinli %5–20, hedef %10–15); kullanıcı değiştirmemiştir.")
    d["missing"] = an["missing"] + an["errors"]
    plan = p.last_plan
    d["plan"] = plan
    d["compare"] = []
    if plan:
        mv = {n: dlt for n, dlt in plan.get("moves", [])}
        ax, before = plan["axis"], plan.get("before")
        for e in p.eq:
            now = getattr(e, ax)
            if plan.get("applied") and before is not None:
                if e.name in before: d["compare"].append([e.name, before[e.name], now])   # uygulanmış: önceki → şimdiki
            else:
                d["compare"].append([e.name, now, now + mv.get(e.name, 0.0)])             # henüz uygulanmamış öneri
    d["method"] = (f"{plan['strategy']} — eksen {plan['axis'].upper()}, hedef {plan['target']:.4f} m"
                   if plan else "Öneri üretilmedi / uygulanmadı")
    d["conclusion"] = _conclusion(an)
    return d


def _conclusion(an):
    if an["errors"]: return "Giriş hataları var: " + "; ".join(an["errors"])
    out = []
    if "longitudinal" in an:
        out.append(f"Boylamsal: SM = %{an['sm']['sm_percent']:.1f}, CG {an['longitudinal']['label']} ({an['longitudinal']['color']}).")
    elif "sm" in an:
        out.append(f"SM = %{an['sm']['sm_percent']:.1f} ({an['sm']['state']}); hedef SM aralığı tanımlanmadığı için bölge değerlendirmesi yapılmadı.")
    if "lateral_status" in an:
        out.append(f"Yanal: Y_CG = {an['lateral']['y_cg']:.5f} m, {an['lateral_status']['label']} ({an['lateral_status']['color']}).")
    if an["missing"]: out.append("Eksik veriler tamamlanmadan sonuçlar kesin kabul edilmemelidir.")
    return " ".join(out) or "Değerlendirme için veri yok."


def text_preview(p) -> str:
    d = collect(p); L = [f"MÜHENDİSLİK RAPORU — {d['generated']}", ""]
    for title, rows in (("1-3. Genel / Geometrik / Aerodinamik", d["general"] + d["geometry"] + d["aero"]),
                        ("4-12. Sonuçlar", d["summary"])):
        L.append(title)
        L += [f"  {k}: {v}" for k, v in rows]; L.append("")
    L += ["Varsayımlar:"] + [f"  - {a}" for a in d["assumptions"]]
    L += ["Eksik/belirsiz veriler:"] + ([f"  - {m}" for m in d["missing"]] or ["  - yok"])
    L += ["", "Optimizasyon yöntemi: " + d["method"], "", "Sonuç: " + d["conclusion"]]
    return "\n".join(L)


def _fig_png(draw, size, *args):
    fig = Figure(figsize=size, dpi=130); FigureCanvasAgg(fig); ax = fig.add_subplot(111)
    draw(ax, *args); fig.tight_layout(); buf = io.BytesIO(); fig.savefig(buf, format="png"); buf.seek(0); return buf


def export_pdf(path, p):
    from reportlab.lib.pagesizes import A4
    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, TableStyle, Spacer, Image, PageBreak, KeepTogether
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    fd = os.path.join(matplotlib.get_data_path(), "fonts", "ttf")
    pdfmetrics.registerFont(TTFont("DV", os.path.join(fd, "DejaVuSans.ttf")))
    pdfmetrics.registerFont(TTFont("DVB", os.path.join(fd, "DejaVuSans-Bold.ttf")))
    ss = getSampleStyleSheet()
    body = ParagraphStyle("b", parent=ss["Normal"], fontName="DV", fontSize=8.5, leading=11)
    h1 = ParagraphStyle("h1", parent=body, fontName="DVB", fontSize=13, leading=17, spaceBefore=10, spaceAfter=8, textColor=colors.HexColor("#1f3b66"))
    ttl = ParagraphStyle("t", parent=body, fontName="DVB", fontSize=17, leading=22, spaceAfter=6)
    d = collect(p); S = []

    def tbl(rows, head=None, widths=None):
        data = ([head] if head else []) + [[Paragraph(str(c), body) for c in r] for r in rows]
        if head: data[0] = [Paragraph(f"<b>{c}</b>", body) for c in head]
        t = Table(data, colWidths=widths, repeatRows=1 if head else 0)
        t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.3, colors.grey), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                               ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#dde6f3") if head else colors.white)]))
        return t

    S += [Paragraph("Uçak Ağırlık, Denge ve Stabilite Analiz Raporu", ttl),
          Paragraph(f"Aircraft Weight, Balance & Stability Analyzer — {d['generated']} — KARAMANOĞLU UÇAK TASARIMI", body), Spacer(1, 10)]
    for no, title, rows in ((1, "Uçak Genel Özellikleri", d["general"]), (2, "Geometrik Veriler", d["geometry"]), (3, "Aerodinamik Veriler", d["aero"]),
                            ("4-12", "Kütle, CG, Neutral Point, Static Margin ve Değerlendirmeler", d["summary"])):
        S.append(KeepTogether([Paragraph(f"{no}. {title}", h1), tbl(rows, widths=[75 * mm, 100 * mm]) if rows else Paragraph("Veri yok.", body)]))
    blk = [Paragraph("13. Ekipman Kütle ve Moment Tablosu", h1)]
    if d["equipment"]:
        rows = [[r[0], r[1], f"{r[2]:.3f}", f"{r[3]:.4f}", f"{r[4]:.4f}", f"{r[5]:.4f}", f"{r[6]:.4f}", f"{r[7]:.4f}", r[8]] for r in d["equipment"]]
        blk.append(tbl(rows, ["Ad", "Tür", "m (kg)", "X (m)", "m·X (kg·m)", "Y (m)", "m·Y (kg·m)", "Z (m)", "Sabit"]))
    S.append(KeepTogether(blk)); blk = [Paragraph("14. Mevcut ve Önerilen Ekipman Konumları", h1)]
    if d["compare"]:
        ax = d["plan"]["axis"].upper()
        blk.append(tbl([[n, f"{a:.4f}", f"{b:.4f}", f"{b-a:+.4f}"] for n, a, b in d["compare"]], ["Ekipman", f"Mevcut {ax} (m)", f"Önerilen {ax} (m)", "Δ (m)"]))
        if d["plan"].get("ballast"):
            mb, xb = d["plan"]["ballast"]; blk.append(Paragraph(f"Balast önerisi: {mb:.3f} kg, konum {xb:.4f} m.", body))
    else: blk.append(Paragraph("Öneri üretilmedi veya uygulanmadı.", body))
    S.append(KeepTogether(blk))
    S += [PageBreak(), Paragraph("15. Denge Göstergeleri ve Görünüşler", h1)]
    an, ac, ae = d["an"], p.ac, p.aero
    for draw, size, args in ((plots.draw_gauge, (7, 1.6), (gauge_long(an),)), (plots.draw_gauge, (7, 1.6), (gauge_lat(an),)),
                             (plots.draw_side, (7, 3.2), (ac, ae, p.eq, an, p.extras)), (plots.draw_top, (6, 4.2), (ac, ae, p.eq, an, p.extras))):
        w = 170 * mm; S += [Image(_fig_png(draw, size, *args), width=w, height=w * size[1] / size[0]), Spacer(1, 4)]
    S += [Paragraph("16. Kullanılan Matematiksel Denklemler", h1)] + [Paragraph(f"• {e}", body) for e in EQUATIONS]
    S += [Paragraph("17. Varsayımlar", h1)] + [Paragraph(f"• {a}", body) for a in d["assumptions"]]
    S += [Paragraph("18. Eksik veya Belirsiz Veriler", h1)] + [Paragraph(f"• {m}", body) for m in (d["missing"] or ["Tanımlı eksik veri yok."])]
    S += [Paragraph("19. Uygulanan Optimizasyon Yöntemi", h1), Paragraph(d["method"], body)]
    S += [Paragraph("20. Sonuç ve Mühendislik Değerlendirmesi", h1), Paragraph(d["conclusion"], body), Spacer(1, 4)]
    S += [Paragraph(f"⚠ {t}", body) for t in DISCLAIMER]
    SimpleDocTemplate(path, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=15 * mm, bottomMargin=15 * mm,
                      title="Weight & Balance Raporu", author="KARAMANOĞLU UÇAK TASARIMI").build(S)


def export_excel(path, p):
    import pandas as pd
    d = collect(p)
    eq = pd.DataFrame(d["equipment"], columns=["Ad", "Tür", "Kütle (kg)", "X (m)", "m·X (kg·m)", "Y (m)", "m·Y (kg·m)", "Z (m)", "Sabit"])
    comp = pd.DataFrame(d["compare"], columns=["Ekipman", "Mevcut (m)", "Önerilen (m)"]) if d["compare"] else pd.DataFrame({"Bilgi": ["Öneri yok"]})
    if d["compare"]: comp["Δ (m)"] = comp["Önerilen (m)"] - comp["Mevcut (m)"]
    kv = lambda rows: pd.DataFrame(rows, columns=["Parametre", "Değer"])
    with pd.ExcelWriter(path, engine="openpyxl") as w:
        kv(d["summary"]).to_excel(w, sheet_name="Sonuçlar", index=False)
        kv(d["general"] + d["geometry"]).to_excel(w, sheet_name="Geometri", index=False)
        kv(d["aero"]).to_excel(w, sheet_name="Aerodinamik", index=False)
        eq.to_excel(w, sheet_name="Ekipman", index=False); comp.to_excel(w, sheet_name="Öneriler", index=False)
        pd.DataFrame({"Varsayımlar": d["assumptions"]}).to_excel(w, sheet_name="Varsayımlar", index=False)
        pd.DataFrame({"Eksik/Belirsiz": d["missing"] or ["yok"]}).to_excel(w, sheet_name="Eksik Veriler", index=False)
        pd.DataFrame({"Denklemler": EQUATIONS, }).to_excel(w, sheet_name="Denklemler", index=False)
        for ws in w.book.worksheets:
            for col in ws.columns:
                ws.column_dimensions[col[0].column_letter].width = min(60, max(12, max(len(str(c.value or "")) for c in col) + 2))
