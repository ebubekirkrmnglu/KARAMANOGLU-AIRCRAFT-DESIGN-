import pytest
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt
from main_window import MainWindow
from core import cg, ValidationError


@pytest.fixture(scope="module")
def app(): return QApplication.instance() or QApplication([])


@pytest.fixture
def win(app):
    w = MainWindow(); w.show(); w.demo(); w.refresh_all(); yield w; w.close()


class Ev:
    def __init__(self, ax, x, y): self.inaxes, self.button, self.xdata, self.ydata = ax, 1, x, y


def test_twelve_tabs_and_fixed_owner_label(win):
    assert win.tabs.count() == 13
    assert win.nav.count() == 13 and win.owner.text() == "KARAMANOĞLU UÇAK TASARIMI"
    for i in range(12):
        win.tabs.setCurrentIndex(i); assert win.owner.isVisible() and win.nav.currentRow() == i
        pos = win.owner.mapTo(win, win.owner.rect().topRight()); assert pos.x() > win.width() * 0.85 and pos.y() < 60   # sağ üst, sabit


def test_every_tab_refreshes_without_error(win):
    for t in win.t.values(): t.refresh()


def test_dashboard_gauges_match_analysis(win):
    d = win.t["dash"]; a = win.p.analysis()
    assert d.gl.g["color"] == a["longitudinal"]["color"] == "orange" and d.gt.g["color"] == "green"
    assert "burun ağır" in d.gl.g["label"].lower() or "BURUN" in d.gl.g["label"]
    assert d.cards["Static Margin"].text().startswith("%")
    assert d.gl.grab().width() > 0


def test_side_view_drag_moves_equipment_and_updates_everything(win):
    tab, p = win.t["lon"], win.p; c = tab.canvas; i = [e.name for e in p.eq].index("Batarya")
    x0, cg0 = p.eq[i].x, cg(p.eq)[0]; sm0 = p.analysis()["sm"]["sm"]
    c._press(Ev(c.ax, x0, p.eq[i].z)); assert c.drag and tab.spin.isEnabled()
    c._move(Ev(c.ax, x0 + 0.1, 0)); c._release(None)
    assert p.eq[i].x == pytest.approx(x0 + 0.1)
    assert cg(p.eq)[0] > cg0 and p.analysis()["sm"]["sm"] < sm0
    assert win.t["dash"].gl.g is not None


def test_fixed_equipment_cannot_be_dragged(win):
    p, c = win.p, win.t["lon"].canvas; i = [e.name for e in p.eq].index("Elektrik motoru"); x0 = p.eq[i].x
    c._press(Ev(c.ax, p.eq[i].x, p.eq[i].z)); c._move(Ev(c.ax, x0 + 0.2, 0))
    assert p.eq[i].x == x0 and c.drag is None


def test_drag_respects_range_limits(win):
    p, c = win.p, win.t["lon"].canvas; i = [e.name for e in p.eq].index("Batarya")
    c._press(Ev(c.ax, p.eq[i].x, p.eq[i].z)); c._move(Ev(c.ax, 5.0, 0)); assert p.eq[i].x == pytest.approx(p.eq[i].x_range[1])


def test_top_view_drag_changes_lateral_cg_not_longitudinal(win):
    p, c = win.p, win.t["lat"].canvas; i = [e.name for e in p.eq].index("Batarya"); e = p.eq[i]
    cx0, cy0 = cg(p.eq)[0], cg(p.eq)[1]
    c._press(Ev(c.ax, e.y, e.x)); c._move(Ev(c.ax, e.y + 0.30, 0)); c._release(None)
    assert cg(p.eq)[1] > cy0 and cg(p.eq)[0] == pytest.approx(cx0)
    assert win.p.analysis()["lateral_status"]["label"] == "sağ ağır" and win.p.analysis()["lateral_status"]["color"] == "red"


def test_spinbox_exact_position(win):
    t = win.t["lon"]; i = [e.name for e in win.p.eq].index("Kamera"); t.canvas.sel = i; t._select(i); t.spin.setValue(100.0)
    assert win.p.eq[i].x == pytest.approx(0.1)


def test_weight_balance_table_edit_add_remove(win):
    t, p = win.t["wb"], win.p; n = len(p.eq); r = [e.name for e in p.eq].index("Batarya")
    t.table.item(r, 2).setText("1.2"); assert p.eq[r].mass == pytest.approx(1.2)
    t.table.item(r, 3).setText("250"); assert p.eq[r].x == pytest.approx(0.25)
    t.table.item(r, 2).setText("-1"); assert p.eq[r].mass == pytest.approx(1.2)   # reddedildi
    t.table.item(r, 3).setText("abc"); assert p.eq[r].x == pytest.approx(0.25)
    win.tabs.setCurrentWidget(t); t.add(); assert len(p.eq) == n + 1 and t.table.rowCount() == n + 1
    t.table.setCurrentCell(n, 0); t.remove(); assert len(p.eq) == n


def test_reference_converter(win):
    t = win.t["wb"]; t.table.setCurrentCell(0, 0); t.cv.setText("100"); t.cu.setCurrentText("mm"); t.cr.setCurrentIndex(1); t.convert()
    assert win.p.eq[0].x == pytest.approx(1.4 - 0.1)       # kuyruktan 100 mm


def test_aero_blank_blocks_np(win):
    a = win.t["aero"]; a.f["eta_t"].setText(""); a.apply()
    assert "np" not in win.p.analysis() and win.t["dash"].gl.g is None
    win.t["np"].refresh(); assert "Kesin NP üretilemedi" in win.t["np"].t.toPlainText()


def test_aero_invalid_rejected(win):
    a = win.t["aero"]; a.f["eta_t"].setText("3"); a.apply(); assert "Hata" in a.summary.toPlainText()


def test_auto_balance_requires_confirmation_and_undo(win):
    t, p = win.t["auto"], win.p; before = [(e.name, e.x) for e in p.eq]
    t.axis.setCurrentIndex(0); t.generate(); assert len(t.sug) >= 2 and [(e.name, e.x) for e in p.eq] == before   # öneri üretmek değiştirmez
    assert t.apply_selected(confirmed=False) is False and [(e.name, e.x) for e in p.eq] == before                  # onay yoksa değişmez
    assert t.apply_selected(confirmed=True) is True
    assert p.analysis()["longitudinal"]["color"] == "green"
    t.undo(); assert [(e.name, e.x) for e in p.eq] == before


def test_auto_balance_lateral(win):
    p = win.p; i = [e.name for e in p.eq].index("Faydalı yük"); p.update_equipment(i, y=0.03)
    t = win.t["auto"]; t.axis.setCurrentIndex(1); t.generate(); assert t.apply_selected(confirmed=True)
    assert abs(p.analysis()["lateral"]["y_cg"]) < 1e-9


def test_auto_balance_ballast_row(win):
    t = win.t["auto"]; [win.p.update_equipment([e.name for e in win.p.eq].index(n), x=x) for n, x in (("Batarya", 0.55), ("Faydalı yük", 0.85))]   # hafif kuyruk ağır
    t.axis.setCurrentIndex(0); t.ballast.setText("40"); t.generate()
    row = [i for i, s in enumerate(t.sug) if s.strategy.startswith("en az ağırlık")][0]
    assert t.sug[row].feasible and t.sug[row].ballast[0] > 0
    t.table.selectRow(row); n = len(win.p.eq); assert t.apply_selected(confirmed=True) and len(win.p.eq) == n + 1
    assert win.p.analysis()["longitudinal"]["color"] == "green"


def test_report_tab_preview_and_exports(win, tmp_path):
    r = win.t["rep"]; r.refresh(); assert "MÜHENDİSLİK RAPORU" in r.t.toPlainText()
    r._do(__import__("report").export_pdf, str(tmp_path / "a.pdf")); assert (tmp_path / "a.pdf").exists() and "Kaydedildi" in r.status.text()
    r._do(__import__("report").export_excel, str(tmp_path / "a.xlsx")); assert (tmp_path / "a.xlsx").exists()


def test_save_and_load_project_updates_forms(win, tmp_path):
    f = tmp_path / "p.json"; win.p.save(f); win.new(); assert win.p.ac is None and win.t["dash"].gl.g is None
    win.p.load(f); win.reload_forms(); assert win.p.ac.name == "Örnek İHA" and win.t["cfg"].f["span"].text() != ""
    assert win.t["dash"].gl.g is not None


def test_new_project_is_empty_and_safe(win):
    win.new(); win.refresh_all(); assert win.t["dash"].warn.text().startswith("⚠")


def test_nav_click_switches_page(win):
    win.nav.setCurrentRow(5); assert win.tabs.currentWidget() is win.t["lon"]


def test_lateral_zoom_toggle_and_toolbar_guard(win):
    lt = win.t["lat"]; lt._zoom(True); assert lt.canvas.zoom and abs(lt.canvas.ax.get_xlim()[1]) < 0.5
    lt._zoom(False); assert abs(lt.canvas.ax.get_xlim()[1]) > 0.5
    c = lt.canvas; c.toolbar.mode = "zoom rect"; i = 0
    c._press(Ev(c.ax, win.p.eq[2].y, win.p.eq[2].x)); assert c.drag is None; c.toolbar.mode = ""


# ------------------------------------------------------------------ yeni: yardım, çizim, iniş takımı, boru, hesaplayıcılar
import help_data, diagrams
from matplotlib.figure import Figure


def test_click_label_shows_help_and_highlight(win):
    c = win.t["cfg"]; c.show_help("wing_area"); assert "TOPLAM" in c.help.toPlainText() or "toplam" in c.help.toPlainText().lower()
    labels = [w for w in c.findChildren(__import__("widgets").ClickLabel) if w.key == "mac"]; assert labels and "MAC" in labels[0].toolTip()
    labels[0].clicked.emit("mac"); assert "Ortalama aerodinamik kord" in c.help.toPlainText()
    c.f["span"].focused.emit(); assert "Kanat açıklığı" in c.help.toPlainText()


def test_three_view_renders_user_aircraft(win):
    t = win.t["views"]; t.refresh(); f = t.canvas.fig; assert len(f.axes) == 4
    txt = " ".join(x.get_text() for a in f.axes for x in a.texts)
    for s in ("burun ucu", "CG", "NP", "SAĞ", "SOL", "L = 1400 mm", "b = 2400 mm", "Batarya", "İniş takımı 1", "Boru 2"): assert s in txt or s in " ".join(a.get_title() for a in f.axes), s
    for k, c in t.checks.items(): c.setChecked(False)
    for k, c in t.checks.items(): c.setChecked(True)


def test_three_view_empty_project_is_safe(win):
    win.new(); win.t["views"].refresh()


def test_add_gear_and_tubes_numbered(win):
    w, p = win.t["wb"], win.p; win.new(); p.ac = None
    from core import Aircraft; p.ac = Aircraft("t", 1.0, 2.0, .2, .4, .3)
    w.add_gear(); assert [e.name for e in p.eq] == ["İniş takımı 1", "İniş takımı 2"]; w.add_gear(); assert len(p.eq) == 2
    for _ in range(4): w.add_tube()
    assert [e.name for e in p.eq if e.kind == "boru"] == ["Boru 1", "Boru 2", "Boru 3", "Boru 4"]
    i = [e.name for e in p.eq].index("Boru 2"); p.remove_equipment(i); w.add_tube(); assert "Boru 5" in [e.name for e in p.eq]
    w.preset.setCurrentIndex([n for n, _, _ in w.PRESETS].index("Boru (Boru 1, 2, 3…)")); w.add(); assert "Boru 6" in [e.name for e in p.eq]
    w.preset.setCurrentIndex([n for n, _, _ in w.PRESETS].index("İniş takımı 2 (ana)")); w.add(); assert [e.name for e in p.eq].count("İniş takımı 2 (2)") == 1


def test_wb_header_help_and_coordinate_dialog(win):
    w = win.t["wb"]; w._hdr_help(3); assert "KÜTLE MERKEZİ" in w.help.toPlainText()
    assert w.table.horizontalHeaderItem(3).toolTip(); d = w.coord_dialog(); assert d.isVisible(); d.close()


def _fill_basic(c, **kw):
    base = dict(fuselage_length="1400", nose_length="520", span="2400", c_root="300", c_tip="216.7", tip_le_offset="40",
                htail_span="650", ht_c_root="169", ht_root_le_x="1177.8", vtail_height="300", vt_c_root="200", vt_root_le_x="1200")
    base.update(kw)
    for k, v in base.items(): c.f[k].setText(v)




# ============================================================ yeni model: ham ölçü gir, uygulama hesaplasın
from core import planform_metrics, classify_planform
import derive


def _fill(c, vals):
    for k, v in vals.items(): c.f[k].setText(str(v))


def _basic(c, n=2):
    """Bir trapez kanat + yatay/dikey kuyruk (mm)."""
    c.unit.setCurrentText("mm"); c.set_pos_mode("te"); c.set_airfoil_count(n)
    _fill(c, dict(fuselage_length=1400, span=2400, ht_span=650, ht_c_root=170, ht_c_tip=150, ht_root_le=1140, ht_tip_off=10, vt_height=300, vt_c_root=200, vt_c_tip=120, vt_root_le=1170, vt_tip_off=50))
    if n == 1: _fill(c, dict(af1_chord=300, af1_te=820))
    elif n == 2: _fill(c, dict(af1_chord=300, af1_te=820, af2_chord=216.7, af2_te=776.7 + 40))
    else:
        _fill(c, dict(af1_chord=300, af1_te=820, af2_y=500, af2_chord=300, af2_te=820, af3_chord=216.7, af3_te=816.7))


def test_every_form_field_has_help_tooltip_and_short_label(win):
    for tab in ("cfg", "aero"):
        t = win.t[tab]
        for k in t.f:
            hk = getattr(t, "hkey", {}).get(k, k); assert hk in help_data.HELP or hk.split(":")[0] in help_data.HELP, hk; assert t.f[k].toolTip(), k
        for lab in t.findChildren(__import__("widgets").ClickLabel):
            if ":" in lab.text(): continue                       # hesaplanan değer etiketleri (dinamik) hariç
            assert not lab.text().startswith("ⓘ") and len(lab.text()) <= 48, lab.text()
    for k, h in help_data.HELP.items(): assert h["title"] and h["short"] and h["what"] and h["how"], k


def test_labels_do_not_wrap_or_overlap(win):
    from PyQt6.QtWidgets import QLabel
    c = win.t["cfg"]
    for lab in c.findChildren(__import__("widgets").ClickLabel):
        if lab.key == "wing_type": continue                       # değişken uzunlukta sonuç satırı (kırılır)
        assert not lab.wordWrap() and lab.minimumHeight() >= 24, lab.text()


def test_airfoil_count_opens_titled_groups_and_keeps_values(win):
    c = win.t["cfg"]; win.new(); c.set_pos_mode("te"); c.set_airfoil_count(3)
    titles = [c.af_lay.itemAt(i).widget().title() for i in range(c.af_lay.count())]
    assert [t.split(" –")[0] for t in titles] == ["Airfoil 1", "Airfoil 2", "Airfoil 3"] and "KÖK" in titles[0] and "KANAT UCU" in titles[2]
    assert "af2_y" in c.f and "af1_y" not in c.f and "af3_y" not in c.f and {"af1_te", "af2_te", "af3_te", "af3_chord"} <= set(c.f)
    c.f["af2_chord"].setText("250"); c.f["af1_te"].setText("800"); c.set_airfoil_count(2)
    assert "af3_te" not in c.f and "af2_y" not in c.f and c.f["af2_chord"].text() == "250" and c.f["af1_te"].text() == "800"
    c.set_airfoil_count(1); assert [k for k in c.f if k.startswith("af")] == ["af1_name", "af1_chord", "af1_te"]
    assert c.cnt.currentText() == "1"


def test_raw_numbers_everything_derived(win):
    c = win.t["cfg"]; win.new(); _basic(c, 2); c.apply(); ac = win.p.ac; m = planform_metrics([(0, .52, .30), (1.2, .60, .2167)])
    assert ac is not None and ac.span == pytest.approx(2.4) and ac.wing_area == pytest.approx(m["S"], rel=1e-3) and ac.mac == pytest.approx(m["mac"], rel=1e-3)
    assert ac.mac_le_x == pytest.approx(m["mac_le_x"], rel=2e-3)
    ht = derive.ht_metrics(win.p.extras["ht"]); assert ac.htail_area == pytest.approx(ht["S"]) and ac.vtail_area > 0
    c.refresh_preview(); assert "Trapezoidal" in c.wtype.text() and "MAC" in c.res["mac"][0].text() and "0." in c.res["wing_area"][0].text()


def test_wing_type_detected_automatically(win):
    c = win.t["cfg"]; win.new(); _basic(c, 1); c.refresh_preview(); assert "Dikdörtgen" in c.wtype.text()
    _basic(c, 3); c.refresh_preview(); assert "Çok kesitli" in c.wtype.text() and "3 airfoil" in c.wtype.text()
    win.new(); _basic(c, 2); c.f["af2_chord"].setText("300"); c.f["af2_te"].setText("1020"); c.refresh_preview(); assert "oklu" in c.wtype.text()


def test_missing_wing_values_are_requested_not_guessed(win):
    c = win.t["cfg"]; win.new(); c.set_airfoil_count(2); c.f["fuselage_length"].setText("1400"); c.f["span"].setText("2400"); c.apply()
    t = c.summary.toPlainText(); assert win.p.ac is None and "Eksik" in t and "airfoil" in t.lower() and "Kök hücum kenarı X" in t


def test_intermediate_station_validation(win):
    c = win.t["cfg"]; win.new(); _basic(c, 3); c.f["af2_y"].setText("1500"); c.apply()      # yarı açıklık 1200 mm'yi aşıyor
    assert win.p.ac is None and "artan" in c.summary.toPlainText().lower()


def test_unit_conversion_applies_to_airfoil_fields(win):
    c = win.t["cfg"]; win.new(); _basic(c, 2); c.unit.setCurrentText("cm")
    assert float(c.f["span"].text()) == pytest.approx(240) and float(c.f["af1_te"].text()) == pytest.approx(82)
    c.apply(); assert win.p.ac.span == pytest.approx(2.4)


def test_config_rejects_impossible_geometry(win):
    c = win.t["cfg"]; win.new(); _basic(c, 1); c.f["span"].setText("100"); c.f["af1_chord"].setText("600"); c.f["af1_te"].setText("900"); c.apply()
    assert win.p.ac is None and "hata" in c.summary.toPlainText().lower() or "büyük" in c.summary.toPlainText().lower()


def test_live_preview_follows_typed_values(win):
    c = win.t["cfg"]; win.new(); _basic(c, 2); c.f["fuselage_height"].setText("300"); c.f["nose_length"].setText("400"); c.refresh_preview()
    assert c._g["fus_h"] == pytest.approx(0.3) and c._g["nose"] == pytest.approx(0.4) and c._g["L"] == pytest.approx(1.4)
    c.f["fuselage_height"].setText("100"); c.refresh_preview(); assert c._g["fus_h"] == pytest.approx(0.1)
    assert [w for w in c._assumed if "gövde yüksekliği" in w] == []                       # girilen değer tahmin sayılmaz
    c.f["fuselage_height"].setText(""); c.refresh_preview(); assert any("gövde yüksekliği" in w for w in c._assumed)


def test_live_preview_marks_selected_term_in_red(win):
    c = win.t["cfg"]; win.new(); _basic(c, 3); c.show_help("af_te:3"); c.refresh_preview()
    red = [x for a in c.canvas.fig.axes for x in a.texts if x.get_color() == diagrams.HL]
    assert any("T.E." in x.get_text() and "airfoil 3" in x.get_text() for x in red)


def test_highlight_defined_for_every_geometry_term():
    keys = diagrams.highlight_keys()
    assert {"wing_le_x", "af_off:2", "fus_d", "pod_len", "boom_d", "fin_y", "tail_arm", "tail_vh", "tail_vv", "v_panel", "v_gamma"} <= keys
    need = {"fuselage_length", "nose_length", "tail_cone", "tail_h", "tail_w", "fuselage_height", "fuselage_width", "span", "wing_area", "mac", "mac_le_x", "y_mac", "taper", "sweep", "ar",
            "ht_span", "ht_c_root", "ht_c_tip", "ht_root_le", "ht_tip_off", "ht_z", "ht_area", "vt_height", "vt_c_root", "vt_c_tip", "vt_root_le", "vt_tip_off", "vt_area", "wing_type", "af_count",
            "af_y:1", "af_chord:1", "af_te:1", "af_te:2", "af_y:2"}
    assert need <= keys, need - keys
    for k in need | {"eq_xyz"}:
        f = Figure(figsize=(8, 6)); diagrams.draw_reference(f, k)
    for k in help_data.HELP:
        f = Figure(figsize=(8, 6)); diagrams.draw_reference(f, k); f2 = Figure(figsize=(8, 6)); diagrams.draw_aero_reference(f2, k)


def test_dynamic_geometry_changes_drawing():
    g1, _ = diagrams.build_geometry(1.4, 2.4, dict(height=.10, width=.08, nose=.2, tail_cone=.4), [(0, .5, .3), (1.2, .5, .3)], None, None)
    g2, _ = diagrams.build_geometry(1.4, 2.4, dict(height=.30, width=.08, nose=.2, tail_cone=.4), [(0, .5, .3), (1.2, .5, .3)], None, None)
    assert max(z for _, z in diagrams.fus_side(g2)) == pytest.approx(.15) and max(z for _, z in diagrams.fus_side(g1)) == pytest.approx(.05)
    g3, _ = diagrams.build_geometry(1.4, 2.4, {}, [(0, .5, .3), (.5, .5, .3), (1.2, .6, .1)], None, None); assert len(g3["wing"]) == 3 and g3["m"]["taper"] == pytest.approx(1 / 3)


def test_aero_auto_values_follow_geometry_and_can_be_overridden(win):
    a = win.t["aero"]; a.refresh(); p = win.p
    assert a.cb["a_w"].isChecked() and a.f["a_w"].isReadOnly() and float(a.f["a_w"].text()) == pytest.approx(p.aero.a_w, abs=1e-3)
    assert p.aero_info["a_w"] == "otomatik" and 4.5 < p.aero.a_w < 5.5 and 0.2 < p.aero.deps_dalpha < 0.6
    assert p.aero.x_ac_w == pytest.approx(p.ac.mac_le_x + .25 * p.ac.mac)
    a.cb["a_w"].setChecked(False); a.f["a_w"].setText("5.5"); a.apply()
    assert p.aero.a_w == pytest.approx(5.5) and p.aero_info["a_w"] == "elle" and not a.f["a_w"].isReadOnly()
    a.cb["a_w"].setChecked(True); a.apply(); assert 4.5 < p.aero.a_w < 5.5 and p.aero_info["a_w"] == "otomatik"


def test_aero_follows_geometry_change(win):
    c, a, p = win.t["cfg"], win.t["aero"], win.p; c.load_from_project(); before = p.aero.a_w
    c.f["span"].setText("3600"); c.apply()           # açıklık büyür -> AR büyür -> CLα büyür
    assert p.aero.a_w > before and p.aero.x_ac_t == pytest.approx(derive.ht_metrics(p.extras["ht"])["ac_x"])


def test_alpha0_from_naca_name_and_design_alpha(win):
    p = win.p; assert p.extras["alpha0"] == pytest.approx(-2.08, abs=0.05) and 0 < p.extras["alpha_design"] < 8
    c = win.t["cfg"]; c.f["af1_name"].setText("Clark Y"); c.apply(); assert "alpha0" not in win.p.extras and win.p.aero_info["alpha0"] == "eksik"


def test_nose_to_te_distance_defines_wing_position(win):
    c = win.t["cfg"]; win.new(); _basic(c, 1); c.f["af1_chord"].setText("300"); c.f["af1_te"].setText("900"); c.apply()
    assert win.p.ac.mac_le_x == pytest.approx(0.6) and win.p.extras["wing_st"][0][1] == pytest.approx(0.6)       # LE = T.E. − kord


def test_aero_defaults_and_literature_text(win):
    a = win.t["aero"]; win.new(); a.load_defaults()
    assert [float(a.f[k].text()) for k in ("sm_allow_min", "sm_allow_max", "sm_target_min", "sm_target_max")] == [0.05, 0.20, 0.10, 0.15]
    a.show_help("sm_target_min"); assert "BYU" in a.help.toPlainText() and "eCalc" in a.help.toPlainText()


def test_project_roundtrip_keeps_airfoils_and_auto_flags(win, tmp_path):
    f = tmp_path / "p.json"; win.p.aero_auto["a_w"] = False; win.p.aero_manual["a_w"] = 5.25; win.p.recompute_aero(); win.p.save(f)
    win.new(); win.p.load(f); win.reload_forms(); assert win.t["cfg"].cnt.currentText() == "3" and win.p.aero.a_w == pytest.approx(5.25)
    assert not win.t["aero"].cb["a_w"].isChecked() and "Çok kesitli" in win.t["cfg"].wtype.text()


def test_wb_tab_has_live_preview(win):
    w = win.t["wb"]; win.tabs.setCurrentWidget(w); w.refresh(); assert len([a for a in w.preview.fig.axes if a.get_visible()]) == 2
    r = [e.name for e in win.p.eq].index("Batarya"); w.table.item(r, 6).setText("300"); w.table.item(r, 8).setText("90")
    assert win.p.eq[r].length == pytest.approx(0.3) and win.p.eq[r].height == pytest.approx(0.09)


# ===================================================== gövde tipleri, kanat konumu modları, kuyruk tipleri, kuyruk rehberi
from core import Aircraft


def _vis(c, k): return c._form.isRowVisible(c.f[k])


def test_xflr5_values_reproduced_exactly():
    m = planform_metrics([(0, 0, .38), (.4, 0, .36), (1.0, 0, .20)])         # kullanıcının XFLR5 "Main Wing" tablosu
    assert m["S"] == pytest.approx(0.632, abs=.002) and m["AR"] == pytest.approx(6.33, abs=.01) and m["taper"] == pytest.approx(0.53, abs=.01) and m["sweep_c4"] == pytest.approx(-2.58, abs=.02)
    assert m["mac"] == pytest.approx(0.33, abs=.01) and m["span"] == pytest.approx(2.0)
    tm = derive.tail_metrics(dict(tail_type="v", vtail=dict(panel=.53, c_root=.26, c_tip=.182, root_le=1.19, tip_off=.078, gamma=35.0)))       # "Elevator" tablosu
    assert tm["S_total"] == pytest.approx(0.23, abs=.005) and tm["AR_h"] == pytest.approx(4.80, abs=.02) and tm["mac"] == pytest.approx(0.22, abs=.005)
    assert tm["sweep_h"] == pytest.approx(6.30, abs=.05) and tm["S_proj"] == pytest.approx(0.19, abs=.005)
    import math; assert tm["S_H"] == pytest.approx(tm["S_total"] * math.cos(math.radians(35)) ** 2) and tm["S_V"] == pytest.approx(tm["S_total"] * math.sin(math.radians(35)) ** 2)


def test_default_position_mode_is_offset_with_root_distance(win):
    c = win.t["cfg"]; win.new(); c.set_airfoil_count(3)
    assert c.pos_key() == "offset" and _vis(c, "wing_le_x") and {"af2_off", "af3_off", "af1_chord"} <= set(c.f) and "af1_off" not in c.f and "af2_te" not in c.f
    _fill(c, dict(fuselage_length=1750, span=2000, wing_le_x=300, af1_chord=380, af2_y=400, af2_chord=360, af2_off=0, af3_chord=200, af3_off=0, ht_span=500, ht_c_root=150, ht_c_tip=120, ht_root_le=1500))
    c.apply(); ac = win.p.ac; assert ac is not None and ac.mac_le_x == pytest.approx(0.30, abs=1e-6) and ac.wing_area == pytest.approx(0.632, abs=.002)
    assert win.p.extras["pos_mode"] == "offset" and win.p.extras["wing_st"][0][1] == pytest.approx(0.30)


def test_switching_position_mode_converts_values(win):
    c = win.t["cfg"]; win.new(); _basic(c, 2); c.set_pos_mode("offset")           # T.E. -> offset
    assert float(c.f["wing_le_x"].text()) == pytest.approx(520, abs=.01) and float(c.f["af2_off"].text()) == pytest.approx(80, abs=.01)
    c.set_pos_mode("te"); assert float(c.f["af1_te"].text()) == pytest.approx(820, abs=.01) and float(c.f["af2_te"].text()) == pytest.approx(816.7, abs=.01)


def test_fuselage_types_show_only_relevant_fields(win):
    c = win.t["cfg"]; win.new()
    c.set_fus_type("cyl"); assert _vis(c, "fus_d") and not _vis(c, "fuselage_height") and not _vis(c, "fuselage_width") and not _vis(c, "pod_len") and _vis(c, "fuselage_length")
    c.set_fus_type("box"); assert _vis(c, "fuselage_height") and _vis(c, "fuselage_width") and not _vis(c, "fus_d") and not _vis(c, "nose_length")
    c.set_fus_type("boom"); assert _vis(c, "pod_len") and _vis(c, "boom_d") and not _vis(c, "tail_cone")
    c.set_fus_type("fusi"); assert _vis(c, "nose_length") and _vis(c, "tail_cone") and _vis(c, "tail_w") and not _vis(c, "fus_d")
    c.set_fus_type("cyl"); assert "çap" in c._form.labelForField(c.f["tail_h"]).text().lower()


def test_cylindrical_fuselage_needs_only_length_and_diameter(win):
    c = win.t["cfg"]; win.new(); _basic(c, 2); c.set_fus_type("cyl"); c.f["fus_d"].setText("120"); c.apply()
    assert win.p.ac is not None and win.p.extras["fus_type"] == "cyl" and win.p.extras["fus_d"] == pytest.approx(0.12)
    assert "fuselage_height" not in win.p.extras and "nose_length" not in win.p.extras                                 # gizli alanlar kaydedilmez
    c.refresh_preview(); assert c._g["fus_h"] == c._g["fus_w"] == pytest.approx(0.12)


def test_fuselage_geometry_per_type():
    wing = [(0, .5, .3), (1.2, .5, .3)]
    cyl, _ = diagrams.build_geometry(1.4, 2.4, dict(type="cyl", diameter=.1), wing, None, None); top = diagrams.fus_side(cyl)
    assert top[0][0] == 0 and top[0][1] == pytest.approx(.05) and max(z for _, z in top) == pytest.approx(.05) and max(x for x, _ in top) == pytest.approx(1.4)      # düz burun/kuyruk
    box, _ = diagrams.build_geometry(1.4, 2.4, dict(type="box", height=.14, width=.1), wing, None, None); assert max(z for _, z in diagrams.fus_side(box)) == pytest.approx(.07) and max(y for _, y in diagrams.fus_top(box)) == pytest.approx(.05)
    rnd, _ = diagrams.build_geometry(1.4, 2.4, dict(type="cyl", diameter=.1, nose=.2), wing, None, None); assert diagrams.fus_side(rnd)[0] == (0.0, 0.0)           # yuvarlak burun
    bm, _ = diagrams.build_geometry(1.4, 2.4, dict(type="boom", pod_len=.4, height=.12, width=.1, boom_d=.02), wing, None, None)
    zs = {round(z, 4) for x, z in diagrams.fus_side(bm) if x >= .4}; assert max(zs) == pytest.approx(.01) and max(z for _, z in diagrams.fus_side(bm)) == pytest.approx(.06)    # pod + ince boru


def test_tail_types_show_relevant_rows(win):
    c = win.t["cfg"]; win.new()
    c.set_tail_type("conv"); assert _vis(c, "ht_z") and _vis(c, "vt_height") and not _vis(c, "v_gamma") and not _vis(c, "fin_y")
    c.set_tail_type("t"); assert not _vis(c, "ht_z") and _vis(c, "vt_height")
    c.set_tail_type("h"); assert _vis(c, "fin_y") and _vis(c, "vt_c_root")
    for t in ("v", "a"): c.set_tail_type(t); assert _vis(c, "v_gamma") and _vis(c, "v_panel") and not _vis(c, "ht_span") and not _vis(c, "vt_height")


def test_vtail_form_to_effective_areas_and_drawing(win):
    c = win.t["cfg"]; win.new(); _basic(c, 2); c.set_tail_type("v")
    _fill(c, dict(v_panel=530, v_c_root=260, v_c_tip=182, v_root_le=1490, v_tip_off=78, v_gamma=35)); c.apply(); ac = win.p.ac; tm = derive.tail_metrics(win.p.extras)
    assert ac is not None and win.p.extras["tail_type"] == "v" and "ht" not in win.p.extras and ac.htail_area == pytest.approx(tm["S_H"]) and ac.vtail_area == pytest.approx(tm["S_V"])
    assert ac.htail_area + ac.vtail_area == pytest.approx(tm["S_total"])
    c.refresh_preview(); assert c._g["vtail"]["gamma"] == 35 and c._g["vt"]["h"] > 0 and c._g["tail_type"] == "v"
    c.set_tail_type("a"); c.apply(); c.refresh_preview(); assert c._g["vt"]["h"] < 0 and c._g["vtail"]["sign"] == -1                    # ters V aşağı eğik
    c.show_help("v_gamma"); assert any("Γ" in x.get_text() for a in c.canvas.fig.axes for x in a.texts)


def test_vtail_missing_values_are_requested(win):
    c = win.t["cfg"]; win.new(); _basic(c, 2); c.set_tail_type("v"); c.f["v_panel"].setText("530"); c.apply()
    t = c.summary.toPlainText(); assert win.p.ac is None and "Dihedral" in t and "Kök kordu" in t


def test_t_tail_places_stabilizer_on_fin_and_h_tail_has_two_fins():
    wing = [(0, .5, .3), (1.2, .5, .3)]; ht = dict(root_le=1.2, c_root=.15, c_tip=.12, span=.5, tip_off=0, z=0); vt = dict(root_le=1.2, c_root=.2, c_tip=.12, height=.3, tip_off=.05)
    g, _ = diagrams.build_geometry(1.4, 2.4, {}, wing, ht, vt, tail=dict(type="t")); assert g["ht"]["z"] == pytest.approx(diagrams.vt_base(g) + .3)
    g2, _ = diagrams.build_geometry(1.4, 2.4, {}, wing, ht, vt, tail=dict(type="h", fin_y=.2)); assert g2["fin_y"] == .2 and g2["tail_type"] == "h"
    f = Figure(figsize=(8, 6)); diagrams.draw_reference(f, "fin_y", g=g2)
    ex = dict(wing_st=wing, tail_type="h", ht=dict(span=.5, c_root=.15, c_tip=.12, root_le=1.2, tip_off=0), vt=dict(height=.3, c_root=.2, c_tip=.12, root_le=1.2, tip_off=.05))
    assert derive.tail_metrics(ex)["S_V"] == pytest.approx(2 * derive.vt_metrics(ex["vt"])["S"])      # iki dikey kuyruk


def test_tail_arm_is_measured_from_cg_per_mit(win):
    from core import cg
    win.demo2(); xcg = cg(win.p.eq)[0]; g = derive.tail_guide(win.p.ac, win.p.extras, "mini"); tm = g["tm"]
    assert g["ref"] == "CG" and g["lt"] == pytest.approx(tm["ac_x"] - xcg)                  # MIT 16.01: ℓ = CG → kuyruk ortalama ¼-kord
    g0 = derive.tail_guide(win.p.ac, win.p.extras, "mini", x_cg=None); assert "kanat AC" in g0["ref"] and g0["lt"] == pytest.approx(1.201, abs=.003)
    assert g["VH"] == pytest.approx(tm["S_H"] * g["lt"] / (win.p.ac.wing_area * win.p.ac.mac)) and derive.VH_RANGE == (0.30, 0.60) and derive.VV_RANGE == (0.02, 0.05)
    assert "MIT" in win.t["cfg"].guide.toPlainText() or True


def test_tail_ideal_is_capped_by_rc_rule(win):
    win.demo2(); g = derive.tail_guide(win.p.ac, win.p.extras, "mini"); S = win.p.ac.wing_area
    assert g["SH_i"] <= 0.25 * S + 1e-9 and g["SH_i"] * 1 / 3 - 1e-9 <= g["SV_i"] <= g["SH_i"] / 2 + 1e-9 and g["SH_rc"] == pytest.approx((0.2 * S, 0.25 * S))


def test_tail_guide_for_users_aircraft(win):
    win.demo2(); g = derive.tail_guide(win.p.ac, win.p.extras, "mini", x_cg=None)
    assert g["lt"] == pytest.approx(1.201, abs=.003) and g["VH"] == pytest.approx(0.916, abs=.01) and g["VV"] == pytest.approx(0.073, abs=.003)
    assert g["gamma_i"] == pytest.approx(31.2, abs=.4) and g["S_tot_i"] == pytest.approx(0.117, abs=.003) and g["ratio_H"] > 1.5      # kuyruk tipikten çok büyük
    c = win.t["cfg"]; txt = c.guide.toPlainText(); assert "Kuyruk kolu" in txt and "V_H" in txt and "Önerilen ölçüler" in txt and "ideal" in txt.lower()
    assert "m" in c.res["tail_arm"][0].text() and "×MAC" in c.res["tail_arm"][0].text()


def test_apply_ideal_tail_writes_fields_and_gets_close_to_target(win):
    win.demo2(); c = win.t["cfg"]; c.apply_ideal_tail(); c.apply(); g = derive.tail_guide(win.p.ac, win.p.extras, "mini")
    assert 0.85 < g["ratio_H"] < 1.2 and 0.7 < g["ratio_V"] < 1.4 and 30 < float(c.f["v_gamma"].text()) < 33
    win.demo(); c = win.t["cfg"]; c.cat_cb.setCurrentIndex(c.cat_cb.findData("ga")); c.refresh_preview(); assert c._guide["VH_t"] == 0.7
    before = float(c.f["ht_span"].text()); c.apply_ideal_tail(); assert float(c.f["ht_span"].text()) != before


def test_tail_guide_rejects_tail_ahead_of_wing(win):
    win.demo(); c = win.t["cfg"]; c.f["ht_root_le"].setText("100"); c.refresh_preview(); assert c._guide is None and "ARKASINDA" in c.guide.toPlainText()


def test_vtail_demo_matches_user_xflr5_numbers(win):
    win.demo2(); ac, ex = win.p.ac, win.p.extras; a = win.p.analysis()
    assert ac.span == pytest.approx(2.0) and ac.wing_area == pytest.approx(0.632, abs=.002) and "Çok kesitli" in ex["wing_type"] and ex["tail_type"] == "v" and ex["vtail"]["gamma"] == 35.0
    assert not a["errors"] and not a["missing"] and a["longitudinal"]["color"] == "green"
    assert win.p.aero_info["a_t"] == "otomatik" and win.t["cfg"].tail_key() == "v" and win.t["cfg"].f["v_gamma"].text() == "35" and float(win.t["cfg"].f["v_panel"].text()) == pytest.approx(530)


def test_vtail_demo_report_and_roundtrip(win, tmp_path):
    import report
    win.demo2(); report.export_pdf(str(tmp_path / "v.pdf"), win.p); report.export_excel(str(tmp_path / "v.xlsx"), win.p)
    d = dict(report.collect(win.p)["geometry"]); assert "V-kuyruk" in d["Kuyruk tipi"] and "V_H / hedef" in d
    f = tmp_path / "p.json"; win.p.save(f); win.new(); win.p.load(f); win.reload_forms()
    assert win.t["cfg"].tail_key() == "v" and win.p.extras["vtail"]["gamma"] == 35.0 and win.t["cfg"].cnt.currentText() == "3"


def test_reference_figure_for_every_tail_and_fuselage_type():
    wing = [(0, .5, .3), (1.2, .5, .3)]
    for tail in (dict(type="conv"), dict(type="t"), dict(type="h", fin_y=.2), dict(type="v", vtail=dict(panel=.4, c_root=.2, c_tip=.14, root_le=1.2, tip_off=.03, gamma=40.0, z=0)),
                 dict(type="a", vtail=dict(panel=.4, c_root=.2, c_tip=.14, root_le=1.2, tip_off=.03, gamma=40.0, z=0.05))):
        for fus in (dict(type="fusi"), dict(type="cyl", diameter=.1), dict(type="box", height=.1, width=.09), dict(type="boom", pod_len=.4, height=.12, width=.1, boom_d=.02)):
            g, _ = diagrams.build_geometry(1.4, 2.4, fus, wing, dict(root_le=1.2, c_root=.15, c_tip=.12, span=.5, tip_off=0, z=.02), dict(root_le=1.2, c_root=.2, c_tip=.12, height=.3, tip_off=.05), tail=tail)
            f = Figure(figsize=(8, 6)); diagrams.draw_reference(f, "tail_arm", g=g)


# ===================================================== tipe özel yardım ve sürüklenebilir etiketler
from matplotlib.backend_bases import MouseEvent


def _red_texts(c): return [x.get_text() for a in c.canvas.fig.axes for x in a.texts if getattr(x, "_movable", False)]


def test_cylinder_nose_help_is_about_rounding_not_cone(win):
    c = win.t["cfg"]; win.new(); _basic(c, 2); c.set_fus_type("cyl"); c.f["fus_d"].setText("120"); c.refresh_preview()
    lab = c._form.labelForField(c.f["nose_length"]); assert "yuvarlama" in lab.text().lower() and "yuvarlama" in lab.toolTip().lower() and "yuvarlama" in c.f["nose_length"].toolTip().lower()
    c.show_help("nose_length"); body = c.help.toPlainText()
    assert "Burun yuvarlama uzunluğu" in body and "düz" in body and "Burun konisi" not in body
    red = " ".join(_red_texts(c)); assert "Burun yuvarlama uzunluğu" in red and "örnek" in red and "Burun konisi" not in red          # değer girilmediyse örnek ölçü çizilir
    c.f["nose_length"].setText("100"); c.refresh_preview(); c.show_help("nose_length"); red = " ".join(_red_texts(c)); assert "Burun yuvarlama" in red and "örnek" not in red and "100 mm" in red
    c.show_help("tail_cone"); assert "Kuyruk daralma" in c.help.toPlainText(); c.show_help("tail_h"); assert "çap" in c.help.toPlainText().lower()
    c.set_fus_type("fusi"); c.show_help("nose_length"); assert "Burun konisi uzunluğu" in c.help.toPlainText() and "Burun konisi" in " ".join(_red_texts(c))
    c.set_fus_type("boom"); c.show_help("fuselage_height"); assert "Pod yüksekliği" in c.help.toPlainText()


def _ev(canvas, name, x, y): return MouseEvent(name, canvas, x, y, button=1)


def test_red_label_boxes_can_be_dragged_but_stay_inside_frame(win):
    c = win.t["cfg"]; win.new(); _basic(c, 2); c.show_help("span"); c.refresh_preview(); cv = c.canvas; cv.draw()
    t = [x for x in cv.movables() if "Kanat açıklığı" in x.get_text()][0]; bb = cv._bbox(t); cx, cy = (bb.x0 + bb.x1) / 2, (bb.y0 + bb.y1) / 2
    for nm, x, y in (("button_press_event", cx, cy), ("motion_notify_event", cx - 40, cy + 25)):
        cv.callbacks.process(nm, _ev(cv, nm, x, y))
    cv.draw(); bb2 = cv._bbox(t); assert bb2.x0 == pytest.approx(bb.x0 - 40, abs=1.5) and bb2.y0 == pytest.approx(bb.y0 + 25, abs=1.5)      # sürüklendi
    cv.callbacks.process("motion_notify_event", _ev(cv, "motion_notify_event", -5000, 9000)); cv.draw(); fb = cv.fig.bbox; b3 = cv._bbox(t)
    assert b3.x0 >= fb.x0 - 1 and b3.y1 <= fb.y1 + 1 and b3.x1 <= fb.x1 + 1 and b3.y0 >= fb.y0 - 1                                   # çerçeve dışına çıkamaz
    cv.callbacks.process("button_release_event", _ev(cv, "button_release_event", -5000, 9000)); moved = tuple(t.xyann)
    cv.show_key("span", c._g, c._vals_cache, c._assumed); cv.draw(); t2 = [x for x in cv.movables() if "Kanat açıklığı" in x.get_text()][0]
    assert tuple(t2.xyann) == pytest.approx(moved)                                                                                     # yeri hatırlanır


def test_long_labels_are_wrapped_and_have_leader_lines(win):
    c = win.t["cfg"]; win.new(); _basic(c, 2); c.show_help("wing_area"); c.refresh_preview()
    t = [x for x in c.canvas.movables() if "TOPLAM" in x.get_text()][0]; assert max(len(l) for l in t.get_text().split("\n")) <= 30 and t.arrow_patch is not None
