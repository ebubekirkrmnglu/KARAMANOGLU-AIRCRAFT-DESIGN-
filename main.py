import sys, os, traceback


def _install_hook():
    """Hata olursa pencere açıp hata_kaydi.txt dosyasına yazar (konsolsuz çalışırken de görülsün)."""
    base = os.path.dirname(sys.executable) if getattr(sys, "frozen", False) else os.path.dirname(os.path.abspath(__file__))

    def hook(t, v, tb):
        txt = "".join(traceback.format_exception(t, v, tb))
        try:
            with open(os.path.join(base, "hata_kaydi.txt"), "a", encoding="utf-8") as f: f.write(txt + "\n")
        except OSError: pass
        try:
            from PyQt6.QtWidgets import QApplication, QMessageBox
            if QApplication.instance(): QMessageBox.critical(None, "Beklenmeyen hata", "Bir hata oluştu (hata_kaydi.txt dosyasına yazıldı):\n\n" + str(v))
        except Exception: pass
        sys.__excepthook__(t, v, tb)
    sys.excepthook = hook


if __name__ == "__main__":
    _install_hook()
    if "--selftest" in sys.argv:            # paketlenmiş uygulamanın çalıştığını doğrular (arayüzsüz)
        import tempfile
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from PyQt6.QtWidgets import QApplication
        from main_window import MainWindow
        import report
        app = QApplication([]); w = MainWindow(); w.show(); w.demo(); w.refresh_all()
        d = tempfile.mkdtemp(); report.export_pdf(os.path.join(d, "t.pdf"), w.p); report.export_excel(os.path.join(d, "t.xlsx"), w.p)
        for i in range(w.tabs.count()): w.tabs.setCurrentIndex(i); app.processEvents()
        w._force_close = True; w.close(); print("SELFTEST OK", w.nav.count(), "sekme"); sys.exit(0)
    from main_window import main
    main()
