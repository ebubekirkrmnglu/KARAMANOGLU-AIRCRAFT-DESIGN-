import math, pytest
import mech
from PyQt6.QtWidgets import QApplication
from main_window import MainWindow
from core import total_mass


def tube(name="t", od=0.016, wall=0.001, E=100, su=600, rho=1550, y0=0.0, y1=1.0, count=1): return dict(name=name, od=od, wall=wall, E=E, su=su, rho=rho, y0=y0, y1=y1, count=count)


def test_wing_loading_si_only():
    w = mech.wing_loading(2.5, 0.5); assert w == {"kg_m2": 5.0, "N_m2": pytest.approx(5 * 9.80665)}
    assert [b[0] for b in mech.position(5.0) if b[4]] == ["Yüksek"] and not any(b[4] for b in mech.position(20))
    assert not any("park" in b[0].lower() or "planör" in b[0].lower() for b in mech.WL_BANDS)

def test_stall_speed_formula():
    assert mech.stall_speed(2, 0.5, 1.2) == pytest.approx(math.sqrt(2 * 2 * 9.80665 / (1.225 * 0.5 * 1.2)))

def test_advice_target_area_and_mass():
    txt = " ".join(mech.advice(4.0, 0.5, 5.0)); assert "0.8000" in txt and "2.500" in txt          # S = 4/5, m = 5·0.5
    assert "uygunsunuz" in " ".join(mech.advice(2.5, 0.5, 5.0))

def test_single_tube_root_moment_closed_form_and_rf():
    r = mech.multi_beam(2.5, 2.0, [tube()], n=4); assert r["M_root"] == pytest.approx(4 * 2.5 * 9.80665 * 2.0 / (3 * math.pi), rel=2e-3)
    s = mech.section(0.016, 0.001); sig = r["M_root"] * 0.008 / s["I"] / 1e6; assert r["tubes"][0]["sigma"] == pytest.approx(sig, rel=1e-3) and r["tubes"][0]["rf"] == pytest.approx(600 / sig / 1.5, rel=1e-3)

def test_two_tubes_share_load_by_stiffness():
    r = mech.multi_beam(2.5, 2.0, [tube("a", 0.016), tube("b", 0.012)], n=4); a, b = r["tubes"]
    assert a["sigma"] / b["sigma"] == pytest.approx(0.016 / 0.012, rel=1e-3)                        # aynı eğrilik → σ ∝ yarıçap (aynı E)
    one = mech.multi_beam(2.5, 2.0, [tube("a", 0.016)], n=4); assert r["tubes"][0]["sigma"] < one["tubes"][0]["sigma"] and r["tip"] < one["tip"]

def test_short_tube_leaves_uncovered_region():
    r = mech.multi_beam(2.5, 2.0, [tube(y1=0.3)], n=4); assert r["uncovered"] and r["uncovered_from"] > 0.3 and not r["ok"]
    assert mech.multi_beam(2.5, 2.0, [tube(y1=1.0)], n=4)["uncovered"] is False

def test_tube_mass_and_length():
    r = mech.multi_beam(2.0, 2.0, [tube(y0=0.0, y1=0.5, count=2)]); s = mech.section(0.016, 0.001)
    assert r["tubes"][0]["length"] == pytest.approx(1.0) and r["tubes"][0]["mass"] == pytest.approx(2 * s["A"] * 1550 * 1.0)

def test_validation_errors():
    for bad in (tube(wall=0.01), tube(y0=0.5, y1=0.2), tube(count=0), tube(od=-1)):
        with pytest.raises(ValueError): mech.multi_beam(2, 2.0, [bad])
    with pytest.raises(ValueError): mech.multi_beam(2, 2.0, [])

def test_stronger_tube_higher_rf():
    assert mech.multi_beam(3, 2.4, [tube(od=0.02)])["rf"] > mech.multi_beam(3, 2.4, [tube(od=0.012)])["rf"]


# ---------- arayüz
@pytest.fixture(scope="module")
def app(): return QApplication.instance() or QApplication([])


@pytest.fixture
def win(app):
    w = MainWindow(); w.show(); w.demo2(); w.refresh_all(); yield w; w.close()


def test_twelve_tabs_no_airfoil_tab_and_owner(win):
    assert win.nav.count() == 13 and win.tabs.count() == 13 and "airfoil" not in win.t and win.owner.text() == "KARAMANOĞLU UÇAK TASARIMI"
    assert not any("Airfoil Seçimi" in win.nav.item(i).text() for i in range(win.nav.count()))

def test_mech_tab_si_values_and_hover(win):
    t = win.t["mech"]; t.refresh(); wl = total_mass(win.p.eq) / win.p.ac.wing_area
    assert t.last["wl"]["kg_m2"] == pytest.approx(wl) and f"{wl:.2f} kg/m²" in t.val_wl.text() and "g/dm" not in t.adv.toPlainText() and "g/dm" not in t.val_wl.text()
    for l in (t.lbl_wl, t.lbl_t, t.lbl_c, t.lbl_s, t.lbl_n, t.lbl_sf, t.lbl_st, t.lbl_rf): assert l.toolTip()           # her ifadenin üstüne gelince açıklama

def test_mech_click_explanations(win):
    t = win.t["mech"]; t.refresh()
    for lab, word in ((t.lbl_wl, "kg/m²"), (t.lbl_t, "Hedef"), (t.lbl_c, "CLmax"), (t.lbl_s, "senaryo"), (t.lbl_sf, "Güvenlik")):
        lab.clicked.emit(lab.key); assert t.tabs.currentIndex() == 2 and word.lower() in t.explain.toPlainText().lower()

def test_scenario_sets_n_and_changes_rf(win):
    t = win.t["mech"]; t.refresh(); r4 = t.res["rf"]; t.scen.setCurrentIndex(3); assert t.nf.text() == "6" and t.res["rf"] < r4

def test_default_two_tubes_and_user_editable_rows(win):
    t = win.t["mech"]; t.refresh(); assert t.tt.rowCount() == 2 and t.rt.rowCount() == 2
    t.add_tube("Boru 3", 2, 0.012, 0.001, "Alüminyum 6061-T6 tüp", 0.0, 0.4); t.refresh(); assert t.rt.rowCount() == 3 and float(t.tt.item(2, 5).text()) == 69
    t.tt.setCurrentCell(2, 0); t._del(); assert t.rt.rowCount() == 2

def test_short_tube_warning_in_ui(win):
    t = win.t["mech"]; t.refresh(); t.tt.item(0, 8).setText("0.2"); t.tt.item(1, 8).setText("0.2"); assert t.res["uncovered"] and "HİÇ boru yok" in t.adv.toPlainText()

def test_bad_cell_reported_not_crash(win):
    t = win.t["mech"]; t.refresh(); t.tt.item(0, 2).setText("abc"); assert "geçersiz" in t.adv.toPlainText().lower() or "geçersiz" in t.tnote.text().lower()

def test_target_wl_advice(win):
    t = win.t["mech"]; t.refresh(); t.target.setText("3"); t.refresh(); assert "kanat alanını" in t.adv.toPlainText() or "alan" in t.adv.toPlainText()

def test_other_data_untouched(win):
    before = (win.p.ac, tuple(win.p.eq), dict(win.p.extras)); win.t["mech"].refresh(); assert (win.p.ac, tuple(win.p.eq), dict(win.p.extras)) == before


# ---------- NP / SM sayfası
def test_np_page_explains_concepts_formula_and_user_numbers(win):
    t = win.t["np"]; t.refresh(); txt = t.t.toPlainText(); an = win.p.analysis()
    for w in ("CG (Center of Gravity", "NP (Neutral Point", "SM (Static Margin", "nasıl hesaplanıyor", "Sonucunuz ne anlama geliyor", "MIT 16.01", "MIT 16.885"): assert w in txt, w
    assert f"{an['np']['x_np']:.4f}" in txt and f"{an['cg'][0]:.4f}" in txt and "mm" not in txt.split("Güvenilirlik")[0]
    assert len(t.scale.fig.axes) == 1

def test_sm_verdict_zones_follow_user_limits():
    from tabs_view import sm_verdict
    from core import Limits
    lim = Limits(sm_allow_min=0.05, sm_allow_max=0.20, sm_target_min=0.10, sm_target_max=0.15, y_allow=0.02, y_target=0.005)
    names = [sm_verdict(v, lim)[1] for v in (-0.05, 0.02, 0.07, 0.12, 0.18, 0.30)]
    assert names[0] == "KARARSIZ" and names[1].startswith("SINIRDA") and "tail" not in names[2] and names[3] == "HEDEFTE (ideal)" and names[4].startswith("KABUL") and names[5].startswith("ÇOK KARARLI")
    assert "kuyruk ağırlıklı" in names[2] and "burun ağırlıklı" in names[4]

def test_np_page_missing_data(app):
    w = MainWindow(); t = w.t["np"]; t.refresh(); assert "üretilemedi" in t.t.toPlainText(); w.close()

def test_displays_are_in_metres(win):
    assert " m" in win.t["dash"].cards["CG (X)"].text() and "mm" not in win.t["dash"].cards["CG (X)"].text()


# ---------- kapatırken kaydetme sorusu
from PyQt6.QtWidgets import QMessageBox


def _answer(monkeypatch, which):
    def ex(self):
        self._btn = next(b for b in self.buttons() if b.text() == which); ex.asked += 1
    ex.asked = 0; monkeypatch.setattr(QMessageBox, "exec", ex); monkeypatch.setattr(QMessageBox, "clickedButton", lambda self: self._btn); return ex


def test_close_clean_project_does_not_ask(app, monkeypatch):
    w = MainWindow(); w.show(); ex = _answer(monkeypatch, "İptal"); w.demo2(); assert not w.is_dirty(); w.close(); assert ex.asked == 0 and not w.isVisible()

def test_close_dirty_asks_and_cancel_keeps_window(app, monkeypatch):
    w = MainWindow(); w.show(); w.demo2(); w.p.eq[0].mass += 0.1; w.p.notify(); assert w.is_dirty(); ex = _answer(monkeypatch, "İptal"); w.close()
    assert ex.asked == 1 and w.isVisible(); w._force_close = True; w.close()

def test_close_without_saving(app, monkeypatch):
    w = MainWindow(); w.show(); w.demo2(); w.p.eq[0].mass += 0.1; ex = _answer(monkeypatch, "Kaydetmeden çık"); w.close(); assert ex.asked == 1 and not w.isVisible()

def test_close_with_save_writes_json_then_closes(app, monkeypatch, tmp_path):
    from PyQt6.QtWidgets import QFileDialog
    w = MainWindow(); w.show(); w.demo2(); w.p.eq[0].mass += 0.1; f = tmp_path / "p.json"; ex = _answer(monkeypatch, "Kaydet")
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a, **k: (str(f), "")); w.close()
    assert f.exists() and not w.isVisible(); from project import Project; q = Project(); q.load(str(f)); assert q.eq[0].mass == pytest.approx(w.p.eq[0].mass)

def test_close_save_dialog_cancelled_keeps_window(app, monkeypatch):
    from PyQt6.QtWidgets import QFileDialog
    w = MainWindow(); w.show(); w.demo2(); w.p.eq[0].mass += 0.1; _answer(monkeypatch, "Kaydet"); monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a, **k: ("", ""))
    w.close(); assert w.isVisible() and w.is_dirty(); w._force_close = True; w.close()

def test_menu_has_only_new_load_save(app):
    w = MainWindow(); acts = [a.text() for a in w.menuBar().actions()[0].menu().actions()]; assert acts == ["Yeni proje", "Proje yükle (JSON)…", "Proje kaydet (JSON)…"]; w._force_close = True; w.close()


def test_new_project_asks_when_dirty(app, monkeypatch):
    w = MainWindow(); w.show(); w.demo2(); w.p.eq[0].mass += 0.1; calls = []
    monkeypatch.setattr(QMessageBox, "question", staticmethod(lambda *a, **k: calls.append(1) or QMessageBox.StandardButton.No)); w.new(); assert calls and w.p.eq
    monkeypatch.setattr(QMessageBox, "question", staticmethod(lambda *a, **k: QMessageBox.StandardButton.Yes)); w.new(); assert not w.p.eq and not w.is_dirty(); w._force_close = True; w.close()


def test_three_view_badges_draggable(win):
    import math
    from core import Equipment, Aircraft
    from widgets import ThreeViewCanvas
    p = win.p; p.ac = Aircraft("t", 1.0, 2.0, .2, .4, .3)
    p.eq = [Equipment(str(i), .1, .3 + .02 * i, 0, 0, .05, .04, .03) for i in range(7)]
    c = ThreeViewCanvas(p); c.resize(1300, 850); c.redraw(); c.draw()
    assert len(c._anns) == 21
    for v in ("side", "top", "front"):
        L = [a for a in c._anns if a._num[0] == v]
        assert all(math.hypot(L[i].xyann[0] - L[j].xyann[0], L[i].xyann[1] - L[j].xyann[1]) >= L[i]._d
                   for i in range(len(L)) for j in range(i + 1, len(L)))
    a = c._anns[0]; px, py = a._ax.transData.transform(a.xyann)
    class E:
        def __init__(s, x, y): s.x, s.y, s.button = x, y, 1
    c._press(E(px, py)); c._move(E(px + 30, py + 20)); c._release(E(px + 30, py + 20))
    assert a._num in c._off
    c.redraw(); assert a._num in c._off
    c.reset_badges(); assert not c._off


def test_battery_flight_time():
    import batt, pytest
    r = batt.flight_time(21000, [("m1", 12), ("m2", 12), ("aux", 3), ("fc", 1), ("cam", 2)], .8, 1.2, 22.2)
    assert r["I"] == 30 and abs(r["t_ideal_min"] - 42) < 1e-9 and abs(r["t_usable_min"] - 33.6) < 1e-9 and abs(r["t_safe_min"] - 28) < 1e-9
    assert abs(r["wh"] - 466.2) < 1e-6 and abs(sum(s for *_, s in r["share"]) - 100) < 1e-9
    for bad in (dict(mah=0, loads=[("a", 1)]), dict(mah=1000, loads=[]), dict(mah=1000, loads=[("a", 1)], sf=.9), dict(mah=1000, loads=[("a", 1)], usable=0), dict(mah=1000, loads=[("a", -1)])):
        with pytest.raises(ValueError): batt.flight_time(**bad)


def test_battery_tab_roundtrip(win):
    b = win.t["batt"]; assert win.nav.count() == 13
    b.mah.setText("21000"); b.mcount.setCurrentIndex(1); b.motors[0].setText("12"); b.motors[1].setText("12"); b.aux.setText("3"); b.fc.setText("1")
    b.others[0][1].setText("Kamera"); b.others[0][2].setText("2"); b.add_other("GPS", 0.1)
    r = b.calc(); assert abs(r["I"] - 30.1) < 1e-9 and abs(r["t_safe_min"] - 21000 / 1000 * .8 / 30.1 / 1.2 * 60) < 1e-6
    assert [n for n, *_ in r["share"]] == ["Motor 1", "Motor 2", "Yardımcı bilgisayar", "Uçuş kontrol kartı", "Kamera", "GPS"]
    d = win.p.to_dict(); assert d["extras"]["batt"]["mah"] == "21000"
    win.p.load_dict(d); b.refresh(); assert b.mah.text() == "21000" and len(b.others) == 2 and b.mcount.currentText() == "2"
    b.mah.setText(""); assert b.calc() is None and "Hesaplanamadı" in b.res.toPlainText()
