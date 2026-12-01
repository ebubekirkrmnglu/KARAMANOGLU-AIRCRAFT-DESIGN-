import os, pytest
from project import Project
from demo import load_demo
from core import Equipment, ValidationError, suggest, apply_moves, cg
import report


@pytest.fixture
def demo():
    p = Project(); load_demo(p); return p


def test_demo_complete_and_orange_nose_heavy(demo):
    a = demo.analysis()
    assert not a["missing"] and not a["errors"]
    assert a["longitudinal"]["color"] == "orange" and a["longitudinal"]["label"] == "burun ağır"
    assert a["lateral_status"]["color"] == "green"


def test_missing_aero_blocks_np_but_not_cg(demo):
    demo.aero.eta_t = None
    a = demo.analysis()
    assert "np" not in a and "cg" in a and any("eta_t" in m for m in a["missing"])


def test_no_limits_no_zone(demo):
    demo.lim = None
    a = demo.analysis()
    assert "sm" in a and "longitudinal" not in a and any("sınır" in m for m in a["missing"])


def test_unique_equipment_names(demo):
    n = len(demo.eq); e = demo.add_equipment(Equipment("Batarya", 0.1, 0.3))
    assert e.name == "Batarya (2)" and len(demo.eq) == n + 1
    with pytest.raises(ValidationError): demo.update_equipment(0, name="ESC")


def test_json_roundtrip(demo, tmp_path):
    f = tmp_path / "p.json"; demo.save(f); q = Project(); q.load(f)
    assert q.analysis()["cg"] == pytest.approx(demo.analysis()["cg"]) and q.eq[2].x_range == demo.eq[2].x_range


def test_undo_restores(demo):
    x0 = demo.eq[2].x; demo.snapshot(); demo.update_equipment(2, x=0.2); assert demo.undo() and demo.eq[2].x == x0


def test_autobalance_demo_reaches_target(demo):
    a = demo.analysis(); t = a["cg_limits"]["target_cg"]
    s = suggest(demo.eq, "x", t, bound=1.4)[0]
    assert s.feasible
    q = apply_moves(demo.eq, s.moves, "x")
    assert cg(q)[0] == pytest.approx(t)
    demo.eq = q; assert demo.analysis()["longitudinal"]["color"] == "green"


def test_pdf_export(demo, tmp_path):
    f = tmp_path / "r.pdf"; report.export_pdf(str(f), demo)
    b = f.read_bytes(); assert b[:4] == b"%PDF" and len(b) > 30000


def test_excel_export(demo, tmp_path):
    import openpyxl
    f = tmp_path / "r.xlsx"; report.export_excel(str(f), demo)
    wb = openpyxl.load_workbook(f)
    assert {"Sonuçlar", "Ekipman", "Geometri", "Aerodinamik", "Denklemler"} <= set(wb.sheetnames)
    assert wb["Ekipman"].max_row == len(demo.eq) + 1


def test_report_has_all_sections_and_disclaimer(demo):
    d = report.collect(demo)
    assert d["general"] and d["geometry"] and d["aero"] and d["summary"] and d["equipment"] and d["conclusion"]
    assert len(report.EQUATIONS) >= 5 and len(report.DISCLAIMER) == 4
    assert "Static Margin (%)" in dict(d["summary"])


def test_report_with_incomplete_project_still_exports(tmp_path):
    p = Project(); report.export_pdf(str(tmp_path / "e.pdf"), p); report.export_excel(str(tmp_path / "e.xlsx"), p)
    assert (tmp_path / "e.pdf").stat().st_size > 1000


def test_report_compare_not_double_counted_after_apply(demo):
    from core import suggest
    t = demo.analysis()["cg_limits"]["target_cg"]; s = suggest(demo.eq, "x", t, bound=1.4)[0]
    before = {e.name: e.x for e in demo.eq}; demo.eq = apply_moves(demo.eq, s.moves, "x")
    demo.last_plan = dict(axis="x", target=t, strategy=s.strategy, moves=s.moves, ballast=None, before=before, applied=True)
    row = {n: (a, b) for n, a, b in report.collect(demo)["compare"]}
    n, dl = s.moves[0]
    assert row[n][0] == pytest.approx(before[n]) and row[n][1] == pytest.approx((before[n] + dl))
    demo.last_plan = dict(axis="x", target=t, strategy=s.strategy, moves=s.moves, ballast=None)      # önerilmiş, uygulanmamış
    demo.eq = [e for e in demo.eq]; r2 = {n: (a, b) for n, a, b in report.collect(demo)["compare"]}
    assert r2[n][1] - r2[n][0] == pytest.approx(dl)
