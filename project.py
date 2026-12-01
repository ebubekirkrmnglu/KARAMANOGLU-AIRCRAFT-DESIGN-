"""Proje durumu (Qt'den bağımsız): veri, değişiklik bildirimi, JSON kaydet/yükle."""
from __future__ import annotations
import json
from dataclasses import asdict, replace
from core import Aircraft, Aero, Limits, Equipment, ValidationError
from analysis import analyze
from derive import derive_aero


class Project:
    def __init__(self):
        self.ac: Aircraft | None = None
        self.aero = Aero()
        self.aero_manual: dict = {}      # kullanıcının elle girdiği değerler
        self.aero_auto: dict = {}        # anahtar -> True/False (False = elle)
        self.aero_info: dict = {}
        self.lim: Limits | None = None
        self.eq: list[Equipment] = []
        self.extras: dict = {}
        self.history: list[list[Equipment]] = []     # otomatik dengeleme geri alma
        self.last_plan: dict | None = None            # son uygulanan/seçilen öneri
        self._subs = []

    # --- bildirim
    def subscribe(self, fn): self._subs.append(fn)
    def notify(self):
        try:
            import derive; from core import cg as _cg
            derive.CURRENT_CG_X = _cg(self.eq)[0] if self.eq else None
        except Exception: pass
        for f in self._subs: f()

    def analysis(self) -> dict:
        return analyze(self.ac, self.aero, self.lim, self.eq)

    # --- ayarlayıcılar
    def set_aircraft(self, ac, extras=None):
        self.ac = ac
        if extras is not None:      # geometri ekstraları tamamen yenilenir (silinen girişler eski kalmasın); aero ekstraları korunur
            keep = {k: v for k, v in self.extras.items() if k in ("alpha0", "alpha_design", "batt")}
            self.extras = {**keep, **extras}
        self.recompute_aero(); self.notify()

    def recompute_aero(self):
        """Geometriden türetilen aerodinamik değerleri (otomatik işaretliler) yeniden hesaplar."""
        if self.ac is None and not self.aero_manual: return
        try:
            self.aero, self.aero_info, d = derive_aero(self.ac, self.extras, self.aero_manual, self.aero_auto)
            for k in ("alpha0", "alpha_design"):
                if d.get(k) is not None: self.extras[k] = d[k]
                else: self.extras.pop(k, None)
        except Exception as ex:                      # eksik/tutarsız geometri: eski değerleri bozma
            self.aero_info = {"hata": str(ex)}

    def set_aero_inputs(self, manual, auto, lim, extras=None):
        self.aero_manual, self.aero_auto, self.lim = dict(manual), dict(auto), lim
        if extras: self.extras.update(extras)
        self.recompute_aero(); self.notify()

    def set_aero(self, aero, lim, extras=None):
        self.aero, self.lim = aero, lim
        if extras: self.extras.update(extras)
        self.notify()

    def unique_name(self, name: str) -> str:
        names = {e.name for e in self.eq}
        if name not in names: return name
        i = 2
        while f"{name} ({i})" in names: i += 1
        return f"{name} ({i})"

    def add_equipment(self, e: Equipment) -> Equipment:
        e.name = self.unique_name(e.name)
        self.eq.append(e); self.notify(); return e

    def remove_equipment(self, i: int):
        del self.eq[i]; self.notify()

    def update_equipment(self, i: int, **kw):
        if "name" in kw and kw["name"] != self.eq[i].name and kw["name"] in {e.name for e in self.eq}:
            raise ValidationError("Ekipman adı benzersiz olmalı.")
        if "mass" in kw and not kw["mass"] > 0:
            raise ValidationError("Kütle > 0 olmalı.")
        self.eq[i] = replace(self.eq[i], **kw); self.notify()

    def snapshot(self): self.history.append([replace(e) for e in self.eq])

    def undo(self) -> bool:
        if not self.history: return False
        self.eq = self.history.pop(); self.notify(); return True

    def clear(self):
        self.ac, self.aero, self.lim, self.eq, self.extras = None, Aero(), None, [], {}
        self.aero_manual, self.aero_auto, self.aero_info = {}, {}, {}
        self.history, self.last_plan = [], None; self.notify()

    # --- JSON
    def to_dict(self) -> dict:
        return dict(ac=asdict(self.ac) if self.ac else None, aero=asdict(self.aero), aero_manual=self.aero_manual, aero_auto=self.aero_auto,
                    lim=asdict(self.lim) if self.lim else None,
                    eq=[asdict(e) for e in self.eq], extras=self.extras)

    def load_dict(self, d: dict):
        self.ac = Aircraft(**d["ac"]) if d.get("ac") else None
        self.aero = Aero(**d.get("aero", {}))
        self.lim = Limits(**d["lim"]) if d.get("lim") else None
        self.eq = []
        for e in d.get("eq", []):
            for k in ("x_range", "y_range"):
                if e.get(k): e[k] = tuple(e[k])
            self.eq.append(Equipment(**e))
        self.extras = d.get("extras", {}); self.history, self.last_plan = [], None
        self.aero_manual, self.aero_auto = d.get("aero_manual", {}), d.get("aero_auto", {})
        if self.aero_manual or self.aero_auto: self.recompute_aero()
        self.notify()

    def save(self, path):
        with open(path, "w", encoding="utf-8") as f: json.dump(self.to_dict(), f, ensure_ascii=False, indent=2)

    def load(self, path):
        with open(path, encoding="utf-8") as f: self.load_dict(json.load(f))
