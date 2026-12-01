"""Örnek proje: yaklaşık 2.4 m açıklıklı sabit kanatlı İHA (yalnızca demo verisi)."""
from core import Aircraft, Aero, Limits, Equipment, planform_metrics, classify_planform
from derive import ht_metrics, vt_metrics


def load_demo(p, which=1):
    if which == 2: return load_demo_vtail(p)
    from core import mac_trapezoid, mac_panel
    w = mac_trapezoid(0.30, 0.2167, 2.40, 0.52, 0.04)                      # kanat: ham ölçülerden
    ht = mac_trapezoid(0.169, 0.169, 0.65, 1.1778, 0.0); vt = mac_panel(0.20, 0.20, 0.30, 1.20, 0.0)
    wing = [(0.0, 0.52, 0.30), (0.5, 0.52, 0.30), (1.2, 0.56, 0.2167)]       # (Y, hücum kenarı X, kord): iç panel dikdörtgen + dış panel trapez
    wm = planform_metrics(wing); ht = dict(span=0.65, c_root=0.17, c_tip=0.15, root_le=1.14, tip_off=0.01, z=0.03); vt = dict(height=0.30, c_root=0.20, c_tip=0.12, root_le=1.17, tip_off=0.05)
    hm, vm = ht_metrics(ht), vt_metrics(vt)
    ac = Aircraft("Örnek İHA", fuselage_length=1.40, span=wm["span"], mac=wm["mac"], wing_area=wm["S"], mac_le_x=wm["mac_le_x"], htail_area=hm["S"], vtail_area=vm["S"])
    ex = dict(config="Konvansiyonel (tractor), yüksek kanat", flight_config="Seyir", wing_st=[list(s) for s in wing], airfoil_names=["NACA 2412", "NACA 2412", "NACA 2412"], af_count=3,
              wing_type=classify_planform(wing), fus_type="fusi", tail_type="conv", pos_mode="offset", tail_cat="mini", ht=ht, vt=vt, nose_length=0.25, tail_cone=0.55, fuselage_height=0.16, fuselage_width=0.10, tail_h=0.05, tail_w=0.04,
              v_design=22.0, v_min=13.0, v_max=38.0, w_design=4.2, w_mtow=4.8)
    lim = Limits(sm_allow_min=0.05, sm_allow_max=0.20, sm_target_min=0.10, sm_target_max=0.15, y_allow=0.024, y_target=0.006)
    eq = [Equipment("Elektrik motoru", 0.45, 0.04, 0, 0, 0.09, 0.05, 0.05, "motor", fixed=True),
          Equipment("ESC", 0.06, 0.20, 0, 0, 0.06, 0.03, 0.015, "esc", x_range=(0.1, 0.45)),
          Equipment("Batarya", 0.90, 0.44, 0, -0.01, 0.15, 0.05, 0.04, "batarya", x_range=(0.12, 0.55)),
          Equipment("Kamera", 0.25, 0.14, -0.012, -0.02, 0.07, 0.06, 0.06, "kamera", x_range=(0.08, 0.3)),
          Equipment("Uçuş kontrol kartı", 0.05, 0.55, 0, 0.01, 0.05, 0.04, 0.015, "uçuş kontrol", x_range=(0.4, 0.8)),
          Equipment("GPS", 0.03, 0.62, 0, 0.04, 0.04, 0.04, 0.01, "gps", fixed=True),
          Equipment("Telemetri", 0.04, 0.50, 0.03, 0.0, 0.05, 0.03, 0.01, "telemetri", x_range=(0.3, 0.9)),
          Equipment("Alıcı", 0.02, 0.72, 0.03, 0.0, 0.04, 0.02, 0.01, "alıcı", x_range=(0.3, 0.9)),
          Equipment("Servolar", 0.12, 1.15, 0, 0, 0.10, 0.04, 0.02, "servo", fixed=True),
          Equipment("Faydalı yük", 0.80, 0.80, 0.003, -0.01, 0.12, 0.08, 0.06, "faydalı yük", x_range=(0.4, 0.85)),
          Equipment("Gövde/yapı", 0.85, 0.80, 0, 0, 1.0, 0.1, 0.12, "diğer", fixed=True),
          Equipment("İniş takımı 1", 0.12, 0.25, 0, -0.10, 0.03, 0.04, 0.12, "iniş takımı", fixed=True),
          Equipment("İniş takımı 2", 0.28, 0.62, 0, -0.10, 0.03, 0.30, 0.12, "iniş takımı", fixed=True),
          Equipment("Boru 1", 0.10, 1.00, 0, 0, 0.60, 0.02, 0.02, "boru", fixed=True),
          Equipment("Boru 2", 0.09, 0.60, 0, 0.0, 0.02, 0.80, 0.02, "boru", fixed=True)]
    p.clear(); p.ac, p.lim, p.eq, p.extras = ac, lim, eq, ex
    p.aero_manual, p.aero_auto = dict(eta_t=0.9, fuselage_np_shift=-0.02), {}
    p.recompute_aero(); p.notify()


def load_demo_vtail(p):
    """Kullanıcının XFLR5 verileri: 3 kesitli kanat (y 0/0.4/1.0 m; kord 0.38/0.36/0.20) + 35° V-kuyruk (panel 0.53 m, kord 0.26/0.182, offset 0.078, kökün x'i 1.19 m).
    Gövde ölçüleri, burun→kanat mesafesi (0.30 m) ve ekipman YER TUTUCUDUR (verilmedi)."""
    from derive import tail_metrics
    root = 0.30; wing = [(0.0, root, 0.38), (0.4, root, 0.36), (1.0, root, 0.20)]; wm = planform_metrics(wing)
    vtail = dict(panel=0.53, c_root=0.26, c_tip=0.182, root_le=root + 1.19, tip_off=0.078, gamma=35.0, z=0.0)
    ex = dict(config="V-kuyruklu, alçak/orta kanat (XFLR5 verileri)", flight_config="Seyir", wing_st=[list(s) for s in wing], airfoil_names=["var_0140_polar(optimal4414CST)", "var_0140_polar(optimal4414CST)", "NACA 2412"],
              af_count=3, pos_mode="offset", tail_cat="mini", fus_type="fusi", tail_type="v", vtail=vtail, nose_length=0.20, tail_cone=0.55, fuselage_height=0.12, fuselage_width=0.11, tail_h=0.04, tail_w=0.04)
    ex["wing_type"] = classify_planform(wing); tm = tail_metrics(ex)
    ac = Aircraft("V-kuyruklu örnek (XFLR5)", fuselage_length=1.75, span=wm["span"], mac=wm["mac"], wing_area=wm["S"], mac_le_x=wm["mac_le_x"], htail_area=tm["S_H"], vtail_area=tm["S_V"])
    lim = Limits(sm_allow_min=0.05, sm_allow_max=0.20, sm_target_min=0.10, sm_target_max=0.15, y_allow=0.02, y_target=0.005)
    eq = [Equipment("Elektrik motoru", 0.28, 0.05, 0, 0, 0.08, 0.05, 0.05, "motor", fixed=True), Equipment("ESC", 0.06, 0.15, 0, 0, 0.06, 0.03, 0.015, "esc", x_range=(0.08, 0.5)),
          Equipment("Batarya", 0.55, 0.22, 0, -0.01, 0.14, 0.05, 0.04, "batarya", x_range=(0.10, 0.45)), Equipment("Kamera", 0.12, 0.12, 0, -0.02, 0.06, 0.05, 0.05, "kamera", x_range=(0.08, 0.3)),
          Equipment("Uçuş kontrol kartı", 0.04, 0.40, 0, 0.01, 0.05, 0.04, 0.015, "uçuş kontrol", x_range=(0.3, 0.8)), Equipment("GPS", 0.03, 0.55, 0, 0.04, 0.04, 0.04, 0.01, "gps", fixed=True),
          Equipment("Alıcı", 0.02, 0.45, 0.02, 0.0, 0.04, 0.02, 0.01, "alıcı", x_range=(0.3, 0.9)), Equipment("Kuyruk servoları", 0.06, 1.50, 0, 0, 0.06, 0.04, 0.02, "servo", fixed=True),
          Equipment("Kanat servoları", 0.08, 0.38, 0, 0, 0.06, 0.3, 0.02, "servo", fixed=True), Equipment("Faydalı yük", 0.40, 0.33, 0.003, -0.01, 0.10, 0.08, 0.06, "faydalı yük", x_range=(0.2, 0.6)),
          Equipment("Gövde/yapı", 0.85, 0.70, 0, 0, 1.4, 0.1, 0.11, "diğer", fixed=True), Equipment("Kanat yapısı", 0.60, 0.40, 0, 0, 0.25, 1.9, 0.03, "diğer", fixed=True),
          Equipment("Kuyruk yapısı", 0.10, 1.58, 0, 0, 0.20, 0.5, 0.02, "diğer", fixed=True),
          Equipment("İniş takımı 1", 0.08, 0.22, 0, -0.10, 0.03, 0.04, 0.10, "iniş takımı", fixed=True), Equipment("İniş takımı 2", 0.15, 0.38, 0, -0.10, 0.03, 0.30, 0.10, "iniş takımı", fixed=True),
          Equipment("Boru 1", 0.10, 1.10, 0, 0, 0.90, 0.02, 0.02, "boru", fixed=True), Equipment("Boru 2", 0.12, 0.40, 0, 0, 0.02, 1.60, 0.02, "boru", fixed=True)]
    p.clear(); p.ac, p.lim, p.eq, p.extras = ac, lim, eq, ex
    p.aero_manual, p.aero_auto = dict(eta_t=0.9), {}
    p.recompute_aero(); p.notify()
