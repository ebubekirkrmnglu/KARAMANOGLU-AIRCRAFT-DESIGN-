import os, sys
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))


import pytest


@pytest.fixture(autouse=True)
def _no_modal_close_dialog(monkeypatch):
    """Çıkış sorusu testleri kilitlemesin: varsayılan olarak kutu açılmaz (kapatma iptal sayılır)."""
    from PyQt6.QtWidgets import QMessageBox
    monkeypatch.setattr(QMessageBox, "exec", lambda self: 0)
    monkeypatch.setattr(QMessageBox, "question", staticmethod(lambda *a, **k: QMessageBox.StandardButton.Yes))
