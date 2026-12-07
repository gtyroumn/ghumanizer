"""Uninstall GHumanizer (started by Windows "Apps" settings as: GHumanizer.exe --uninstall)."""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import winreg
from pathlib import Path

UNINSTALL_KEY = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\GHumanizer"
NO_WINDOW = 0x08000000


def _desktop() -> Path:
    try:
        out = subprocess.run(["powershell", "-NoProfile", "-Command", "[Environment]::GetFolderPath('Desktop')"],
                             capture_output=True, text=True, creationflags=NO_WINDOW, timeout=20)
        if out.stdout.strip():
            return Path(out.stdout.strip())
    except (OSError, subprocess.SubprocessError):
        pass
    return Path.home() / "Desktop"


def remove_everything(install_dir: Path):
    links = [Path(os.environ["APPDATA"]) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "GHumanizer.lnk",
             _desktop() / "GHumanizer.lnk"]
    for link in links:
        try:
            link.unlink()
        except OSError:
            pass
    try:
        winreg.DeleteKey(winreg.HKEY_CURRENT_USER, UNINSTALL_KEY)
    except OSError:
        pass
    from PySide6.QtCore import QSettings

    s = QSettings("GHumanizer", "GHumanizer")
    s.clear()
    s.sync()
    del s
    for key in (r"Software\GHumanizer\GHumanizer", r"Software\GHumanizer"):  # the now empty keys
        try:
            winreg.DeleteKey(winreg.HKEY_CURRENT_USER, key)
        except OSError:
            pass
    from .history import data_dir  # history of results kept on this computer

    shutil.rmtree(data_dir(), ignore_errors=True)
    # the running exe cannot delete its own folder: let cmd do it a moment after we exit
    if (install_dir / "install.json").exists():
        subprocess.Popen(f'cmd /c ping 127.0.0.1 -n 3 > nul & rmdir /s /q "{install_dir}"',
                         creationflags=NO_WINDOW | 0x00000008, cwd=str(install_dir.parent))


def run_uninstall(quiet: bool = False) -> int:
    install_dir = Path(sys.executable).resolve().parent
    if quiet:
        remove_everything(install_dir)
        return 0
    from PySide6.QtCore import QSettings
    from PySide6.QtWidgets import QApplication, QMessageBox

    from .i18n import DEFAULT_LANG, tr
    from .theme import DEFAULT_THEME, THEMES, app_icon, full_stylesheet, palette

    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    s = QSettings("GHumanizer", "GHumanizer")
    lang = s.value("ui_lang", DEFAULT_LANG)
    theme = s.value("theme", DEFAULT_THEME)
    theme = theme if theme in THEMES else DEFAULT_THEME
    import tempfile

    aux = Path(tempfile.gettempdir()) / "ghumanizer_ui"
    aux.mkdir(parents=True, exist_ok=True)
    app.setPalette(palette(theme))
    app.setStyleSheet(full_stylesheet(theme, aux))
    app.setWindowIcon(app_icon(theme))
    title = tr("inst.uninstall.title", lang)
    if QMessageBox.question(None, title, tr("inst.uninstall.q", lang)) != QMessageBox.Yes:
        return 1
    remove_everything(install_dir)
    QMessageBox.information(None, title, tr("inst.uninstall.done", lang))
    return 0


def selftest(out_path: str) -> int:
    """Used by build.py: check that the packaged engine and dictionaries work."""
    from humanizer.engine_offline import OfflineEngine
    from humanizer.files import read_file  # noqa: F401  (import check)
    import anthropic
    anthropic.Anthropic(api_key="selftest")  # cloud API client is bundled and builds
    from humanizer.purity import foreign_words

    lines = []
    samples = {
        "uk": "Слід зазначити, що штучний інтелект відіграє важливу роль у сучасному світі. Крім того, нейронні мережі значно покращують ефективність роботи.",
        "ru": "Следует отметить, что искусственный интеллект играет важную роль в современном мире. Кроме того, нейронные сети значительно улучшают эффективность работы.",
        "en": "It is important to note that artificial intelligence plays a crucial role in today's world. Moreover, neural networks significantly improve efficiency.",
    }
    ok = True
    for lang, text in samples.items():
        r = OfflineEngine(seed=1).humanize(text, lang, "neutral", 2)
        bad = foreign_words(r.text, text, lang)
        ok &= bool(r.changes) and not bad
        lines.append(f"{lang}: {len(r.changes)} changes, foreign={bad}: {r.text}")
    lines.append("OK" if ok else "FAIL")
    Path(out_path).write_text("\n".join(lines), encoding="utf-8")
    return 0 if ok else 1
