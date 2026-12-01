import sys, os, pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from core import *

AC = Aircraft("Test", fuselage_length=1.2, span=2.0, mac=0.25, wing_area=0.5, mac_le_x=0.40, htail_area=0.10)
AERO = Aero(a_w=5.0, a_t=4.0, x_ac_w=0.40 + 0.25 * 0.25, x_ac_t=1.05, eta_t=0.9, deps_dalpha=0.4,
            fuselage_np_shift=0.0)
LIM = Limits(sm_allow_min=0.05, sm_allow_max=0.25, sm_target_min=0.10, sm_target_max=0.15)
NP = neutral_point(AC, AERO)["x_np"]


def ballasted(x_cg_target, y=0.0):
    """Toplam 2 kg, CG'si istenen x'te olan iki ekipman."""
    return [Equipment("A", 1.0, x_cg_target - 0.1, y), Equipment("B", 1.0, x_cg_target + 0.1, y)]


def test_01_np_formula_hand_check():
    k = 0.9 * 4.0 * 0.6 * 0.10 / 0.5
    exp = (5.0 * 0.4625 + k * 1.05) / (5.0 + k)
    assert NP == pytest.approx(exp)

def test_02_balanced_aircraft_target_green():
    r = full_analysis(AC, AERO, ballasted(NP - 0.125 * AC.mac), LIM)
    assert r["sm"]["sm"] == pytest.approx(0.125) and r["longitudinal"]["color"] == "green"

def test_03_nose_heavy():
    r = full_analysis(AC, AERO, ballasted(NP - 0.22 * AC.mac), LIM)
    assert r["longitudinal"]["label"] == "burun ağır" and r["longitudinal"]["color"] != "green"

def test_04_tail_heavy_outside_limit_red():
    r = full_analysis(AC, AERO, ballasted(NP - 0.02 * AC.mac), LIM)
    assert r["longitudinal"]["label"] == "kuyruk ağır" and r["longitudinal"]["color"] == "red"

def test_05_right_heavy():
    eq = [Equipment("R", 2.0, 0.4, 0.1), Equipment("L", 1.0, 0.4, -0.1)]
    lat = lateral_report(eq)
    assert lat["heavy_side"] == "sağ" and lat["y_cg"] == pytest.approx(0.1 / 3)
    assert lateral_status(lat["y_cg"], LIM)["label"] == "sağ ağır"

def test_06_left_heavy_moment_not_just_mass():
    # sağ kütle fazla ama kol kısa -> sol momentli ağır
    eq = [Equipment("R", 2.0, 0.4, 0.05), Equipment("L", 1.0, 0.4, -0.2)]
    lat = lateral_report(eq)
    assert lat["mass_right"] > lat["mass_left"] and lat["heavy_side"] == "sol"

def test_07_positive_sm():
    assert static_margin(NP, NP - 0.1, AC.mac)["state"].startswith("pozitif")

def test_08_zero_sm():
    s = static_margin(NP, NP, AC.mac)
    assert s["sm"] == 0 and s["state"] == "nötr"

def test_09_negative_sm():
    assert static_margin(NP, NP + 0.05, AC.mac)["state"].startswith("negatif")

def test_10_equipment_move_updates_cg():
    eq = [Equipment("Bat", 0.5, 0.3), Equipment("Gov", 1.5, 0.6)]
    x0 = cg(eq)[0]
    eq[0].x += 0.1
    assert cg(eq)[0] - x0 == pytest.approx(0.5 * 0.1 / 2.0)

def test_11_auto_balance_multi_equipment():
    eq = [Equipment("Bat", 0.6, 0.3, x_range=(0.2, 0.5)), Equipment("Kam", 0.3, 0.25, x_range=(0.15, 0.35)),
          Equipment("FC", 0.1, 0.5, fixed=True), Equipment("Yük", 1.0, 0.7, fixed=True)]
    target = cg(eq)[0] + 0.07                      # tek ekipman yetmez (Bat 0.233 m gerekir > 0.2 m sınır)
    sug = suggest(eq, "x", target, bound=1.2, ballast_pos=1.0)
    mv = next(s for s in sug if s.strategy.startswith("en az ekipman"))
    assert mv.feasible and len(mv.moves) == 2
    assert cg(apply_moves(eq, mv.moves, "x"))[0] == pytest.approx(target)
    assert all(e.x == o.x for e, o in zip(eq[2:], eq[2:]))  # sabitler dokunulmaz

def test_12_ballast_solution():
    eq = [Equipment("A", 2.0, 0.3, fixed=True)]
    s = [x for x in suggest(eq, "x", 0.4, bound=1.2, ballast_pos=1.0) if x.ballast][0]
    mb, xb = s.ballast
    assert (2 * 0.3 + mb * xb) / (2 + mb) == pytest.approx(0.4)

def test_13_lateral_autobalance():
    eq = [Equipment("R", 2.0, 0.4, 0.1), Equipment("L", 1.0, 0.4, -0.1)]
    s = suggest(eq, "y", 0.0, bound=1.0)[0]
    assert s.feasible and cg(apply_moves(eq, s.moves, "y"))[1] == pytest.approx(0.0)

def test_14_missing_aero_not_silent():
    with pytest.raises(MissingDataError):
        neutral_point(AC, Aero(a_w=5.0))

def test_15_physical_validation():
    with pytest.raises(ValidationError): Equipment("x", -1, 0.1).validate()
    with pytest.raises(ValidationError): Equipment("x", 1, 2.0).validate(1.2)
    with pytest.raises(ValidationError): Limits(0.2, 0.1, 0.1, 0.15).validate()

def test_16_units_and_reference_conversion():
    assert to_si(350, "mm") == pytest.approx(0.35)
    assert to_nose_x(0.2, "tail", fuselage_length_m=1.2) == pytest.approx(1.0)
    assert to_nose_x(0.1, "wing_le", wing_le_x_m=0.4) == pytest.approx(0.5)

def test_17_lateral_and_longitudinal_independent():
    a = ballasted(0.5, y=0.0); b = ballasted(0.5, y=0.05)
    assert cg(a)[0] == cg(b)[0] and cg(a)[1] != cg(b)[1]


def test_helper_calculators():
    from core import mac_trapezoid, cl_alpha_helmbold, downwash_gradient
    assert cl_alpha_helmbold(9) == pytest.approx(5.04, abs=0.02) and cl_alpha_helmbold(4) < cl_alpha_helmbold(9) < 2 * 3.14159
    assert cl_alpha_helmbold(9, 30) < cl_alpha_helmbold(9)          # ok açısı eğimi azaltır
    assert downwash_gradient(5.04, 9) == pytest.approx(0.3565, abs=0.002)
    m = mac_trapezoid(0.3, 0.3, 2.4, 0.5, 0.0)                       # dikdörtgen: MAC = kord, LE = kök LE
    assert m["mac"] == pytest.approx(0.3) and m["mac_le_x"] == pytest.approx(0.5) and m["S"] == pytest.approx(0.72)
    t = mac_trapezoid(0.4, 0.2, 2.0, 0.5, 0.1)                       # kontrol: MAC formülü
    assert t["mac"] == pytest.approx(2 / 3 * 0.4 * (1 + .5 + .25) / 1.5) and t["mac_le_x"] > 0.5
    with pytest.raises(ValidationError): mac_trapezoid(0, 0.2, 2, 0.5, 0)


def test_default_sm_values_are_valid():
    from core import DEFAULT_SM
    Limits(**DEFAULT_SM, y_allow=0.01, y_target=0.002).validate()
