"""GHumanizer Setup: a wizard in the same style as the app.

Steps: welcome (language + theme) → install folder → AI model → installation with progress → finish.
The program files come from app_payload.zip (bundled into Setup.exe by build.py).
No administrator rights are needed: everything goes into the user's profile.
"""
from __future__ import annotations

import ctypes
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import winreg
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from PySide6.QtCore import QSettings, QSize, Qt, QThread, Signal  # noqa: E402
from PySide6.QtWidgets import (  # noqa: E402
    QApplication, QButtonGroup, QCheckBox, QFileDialog, QFrame, QHBoxLayout, QLabel, QLineEdit, QMessageBox,
    QProgressBar, QPushButton, QStackedWidget, QVBoxLayout, QWidget,
)

from ui.i18n import DEFAULT_LANG, UI_LANGS, tr  # noqa: E402
from ui.theme import DEFAULT_THEME, THEMES, app_icon, full_stylesheet, icon, logo_pixmap, palette  # noqa: E402
from ui.widgets import FramelessWindow, OptionCard, caption  # noqa: E402

APP_NAME = "GHumanizer"
APP_VERSION = "1.0.0"
EXE_NAME = "GHumanizer.exe"
UNINSTALL_KEY = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\GHumanizer"
OLLAMA_API = "http://127.0.0.1:11434"
OLLAMA_URL = "https://ollama.com/download/OllamaSetup.exe"
OLLAMA_EXE = Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Ollama" / "ollama.exe"
MODELS = {"light": "gemma3:4b", "powerful": "gemma3:12b"}
NO_WINDOW = 0x08000000


def payload_path() -> Path:
    base = Path(getattr(sys, "_MEIPASS", ROOT / "build"))
    return base / "app_payload.zip"


def default_dir() -> Path:
    return Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "Programs" / APP_NAME


def ram_gb() -> int:
    class MEMORYSTATUSEX(ctypes.Structure):
        _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("sullAvailExtendedVirtual", ctypes.c_ulonglong)]

    st = MEMORYSTATUSEX()
    st.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(st))
    return round(st.ullTotalPhys / 1024 ** 3)


UNITS = {"en": ("B", "KB", "MB", "GB"), "ru": ("Б", "КБ", "МБ", "ГБ"), "uk": ("Б", "КБ", "МБ", "ГБ")}


def human(n: float, lang: str = "ru") -> str:
    units = UNITS.get(lang, UNITS["en"])
    for i, unit in enumerate(units):
        if n < 1024 or i == 3:
            return f"{n:.1f} {unit}" if i == 3 else f"{n:.0f} {unit}"
        n /= 1024
    return f"{n:.1f} {units[3]}"


def ollama_running() -> bool:
    try:
        with urllib.request.urlopen(OLLAMA_API + "/api/tags", timeout=2):
            return True
    except (urllib.error.URLError, OSError):
        return False


def ollama_installed() -> bool:
    return OLLAMA_EXE.exists() or ollama_running()


class Cancelled(Exception):
    pass


# =========================================================================== work
class InstallWorker(QThread):
    progress = Signal(int, str)       # overall percent, message (already translated)
    step = Signal(int, int)           # current part percent (-1 = indeterminate)
    finished_ok = Signal(str)         # "" or a non-fatal warning
    failed = Signal(str)

    def __init__(self, target: Path, model: str | None, desktop: bool, ui_lang: str, theme: str):
        super().__init__()
        self.target, self.model, self.desktop = target, model, desktop
        self.ui_lang, self.theme = ui_lang, theme
        self._cancel = False

    def t(self, key, /, **kw):
        return tr(key, self.ui_lang, **kw)

    def cancel(self):
        self._cancel = True

    def check(self):
        if self._cancel:
            raise Cancelled()

    def run(self):
        need_ollama = self.model is not None and not ollama_installed()
        # weights of the parts of the job in the overall bar
        parts = {"copy": 20, "shortcuts": 3, "ollama_dl": 25 if need_ollama else 0,
                 "ollama_setup": 7 if need_ollama else 0, "model": 45 if self.model else 0}
        total = sum(parts.values())
        self._base = 0
        self._parts, self._total = parts, total
        try:
            self._copy()
            self._advance("copy")
            self._shortcuts()
            self._advance("shortcuts")
            warning = ""
            if self.model:
                try:
                    if need_ollama:
                        self._install_ollama()
                    self._pull_model()
                except Cancelled:
                    raise
                except Exception as e:  # the app itself is installed; the model can be fetched later
                    warning = self.t("inst.done.model_warn", err=str(e))
            self._save_settings()
            self.progress.emit(100, self.t("inst.step.done"))
            self.finished_ok.emit(warning)
        except Cancelled:
            self.failed.emit("")
        except Exception as e:
            self.failed.emit(str(e))

    def _advance(self, part):
        self._base += self._parts[part]

    def _report(self, part, frac, msg):
        overall = int(100 * (self._base + self._parts[part] * max(0.0, min(frac, 1.0))) / self._total)
        self.progress.emit(min(overall, 99), msg)
        self.step.emit(int(frac * 100) if frac >= 0 else -1, 0)

    # -------------------------------------------------------------- steps
    def _copy(self):
        msg = self.t("inst.install.copy")
        self._report("copy", 0, msg)
        zpath = payload_path()
        if not zpath.exists():
            raise FileNotFoundError(f"app_payload.zip not found: {zpath}")
        self.target.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(zpath) as z:
            infos = z.infolist()
            size = sum(i.file_size for i in infos) or 1
            done = 0
            for info in infos:
                self.check()
                z.extract(info, self.target)
                done += info.file_size
                self._report("copy", done / size, msg)
        (self.target / "install.json").write_text(json.dumps({"version": APP_VERSION}), encoding="utf-8")

    def _shortcuts(self):
        self._report("shortcuts", 0, self.t("inst.install.shortcuts"))
        exe = self.target / EXE_NAME
        start_menu = Path(os.environ["APPDATA"]) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / f"{APP_NAME}.lnk"
        links = [start_menu]
        if self.desktop:
            links.append(desktop_dir() / f"{APP_NAME}.lnk")
        for link in links:
            make_shortcut(link, exe)
        self._report("shortcuts", 0.6, self.t("inst.install.register"))
        register_uninstall(self.target)

    def _install_ollama(self):
        tmp = Path(tempfile.gettempdir()) / "OllamaSetup.exe"
        req = urllib.request.Request(OLLAMA_URL, headers={"User-Agent": "GHumanizer-Setup"})
        with urllib.request.urlopen(req, timeout=60) as r, open(tmp, "wb") as fh:
            total = int(r.headers.get("Content-Length") or 0)
            done = 0
            while True:
                self.check()
                chunk = r.read(1024 * 256)
                if not chunk:
                    break
                fh.write(chunk)
                done += len(chunk)
                self._report("ollama_dl", done / total if total else 0,
                             self.t("inst.install.ollama_dl", done=human(done, self.ui_lang), total=human(total, self.ui_lang) if total else "?"))
        self._advance("ollama_dl")
        self._report("ollama_setup", -1, self.t("inst.install.ollama_setup"))
        subprocess.run([str(tmp), "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/SP-"], check=True,
                       creationflags=NO_WINDOW)
        try:
            tmp.unlink()
        except OSError:
            pass
        self._advance("ollama_setup")

    def _ensure_ollama_running(self):
        if ollama_running():
            return
        self._report("model", 0, self.t("inst.install.ollama_start"))
        if OLLAMA_EXE.exists():
            subprocess.Popen([str(OLLAMA_EXE), "serve"], creationflags=NO_WINDOW | 0x00000008,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(60):
            self.check()
            if ollama_running():
                return
            time.sleep(1)
        raise RuntimeError("Ollama did not start")

    def _pull_model(self):
        self._ensure_ollama_running()
        name = self.model
        prep = self.t("inst.install.model_prep", name=name)
        self._report("model", 0, prep)
        data = json.dumps({"model": name, "stream": True}).encode()
        req = urllib.request.Request(OLLAMA_API + "/api/pull", data=data, headers={"Content-Type": "application/json"})
        layers: dict[str, tuple[int, int]] = {}  # the model comes in several parts (digests)
        frac = 0.0
        with urllib.request.urlopen(req, timeout=3600) as r:
            for line in r:
                self.check()
                if not line.strip():
                    continue
                msg = json.loads(line)
                if msg.get("error"):
                    raise RuntimeError(msg["error"])
                if msg.get("total") and msg.get("digest"):
                    layers[msg["digest"]] = (msg.get("completed", 0), msg["total"])
                    done = sum(d for d, _ in layers.values())
                    total = sum(t for _, t in layers.values())
                    frac = max(frac, done / total)  # never move backwards when a new part appears
                    self._report("model", frac * 0.97,
                                 self.t("inst.install.model_dl", name=name, done=human(done, self.ui_lang),
                                        total=human(total, self.ui_lang)))
                elif msg.get("status") == "success":
                    self._report("model", 1.0, prep)
                    return
                else:  # "verifying sha256", "writing manifest"...
                    self._report("model", max(frac, 0.97) if layers else 0.0, prep)

    def _save_settings(self):
        s = QSettings("GHumanizer", "GHumanizer")
        s.setValue("ui_lang", self.ui_lang)
        s.setValue("theme", self.theme)
        if self.model:
            s.setValue("engine", "llm")
            s.setValue("model", self.model)
        s.sync()


def desktop_dir() -> Path:
    try:
        out = subprocess.run(["powershell", "-NoProfile", "-Command", "[Environment]::GetFolderPath('Desktop')"],
                             capture_output=True, text=True, creationflags=NO_WINDOW, timeout=20)
        if out.stdout.strip():
            return Path(out.stdout.strip())
    except (OSError, subprocess.SubprocessError):
        pass
    return Path.home() / "Desktop"


def make_shortcut(link: Path, target: Path):
    link.parent.mkdir(parents=True, exist_ok=True)
    ps = (
        "$s=(New-Object -ComObject WScript.Shell).CreateShortcut($env:GH_LINK);"
        "$s.TargetPath=$env:GH_TARGET;$s.WorkingDirectory=$env:GH_DIR;$s.IconLocation=$env:GH_TARGET+',0';"
        "$s.Description='GHumanizer';$s.Save()"
    )
    env = dict(os.environ, GH_LINK=str(link), GH_TARGET=str(target), GH_DIR=str(target.parent))
    subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps], check=True, env=env,
                   creationflags=NO_WINDOW, timeout=60)


def dir_size(path: Path) -> int:
    return sum(f.stat().st_size for f in path.rglob("*") if f.is_file())


def register_uninstall(target: Path):
    exe = target / EXE_NAME
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, UNINSTALL_KEY) as k:
        values = {
            "DisplayName": APP_NAME, "DisplayVersion": APP_VERSION, "Publisher": APP_NAME,
            "DisplayIcon": f'"{exe}",0', "InstallLocation": str(target),
            "UninstallString": f'"{exe}" --uninstall', "QuietUninstallString": f'"{exe}" --uninstall --quiet',
        }
        for name, val in values.items():
            winreg.SetValueEx(k, name, 0, winreg.REG_SZ, val)
        winreg.SetValueEx(k, "NoModify", 0, winreg.REG_DWORD, 1)
        winreg.SetValueEx(k, "NoRepair", 0, winreg.REG_DWORD, 1)
        winreg.SetValueEx(k, "EstimatedSize", 0, winreg.REG_DWORD, dir_size(target) // 1024)


# ============================================================================= UI
EXTRA_QSS = """
#StepDot {{ min-width: 26px; max-width: 26px; min-height: 26px; max-height: 26px; border-radius: 13px;
           border: 1px solid {btn_border}; color: {faint}; font-family: Consolas; font-size: 9pt; font-weight: 700;
           qproperty-alignment: AlignCenter; }}
#StepDot[state="current"] {{ border-color: {accent_border}; color: {accent_light}; background: {accent_soft}; }}
#StepDot[state="done"] {{ border-color: {accent}; background: {accent}; color: {accent_text}; }}
#StepText {{ color: {faint}; font-size: 10.5pt; }}
#StepText[state="current"] {{ color: {text}; font-weight: 600; }}
#StepText[state="done"] {{ color: {muted}; }}
#CheckCircle {{ min-width: 64px; max-width: 64px; min-height: 64px; max-height: 64px; border-radius: 32px;
               background: {accent_soft}; border: 1px solid {accent_border}; }}
"""


def installer_qss(theme: str, aux) -> str:
    return full_stylesheet(theme, aux) + EXTRA_QSS.format(**THEMES[theme])


class StepItem(QWidget):
    def __init__(self, number: int):
        super().__init__()
        lay = QHBoxLayout(self)
        lay.setContentsMargins(4, 5, 0, 5)
        lay.setSpacing(12)
        self.dot = QLabel(str(number))
        self.dot.setObjectName("StepDot")
        self.text = QLabel()
        self.text.setObjectName("StepText")
        lay.addWidget(self.dot)
        lay.addWidget(self.text, 1)
        self.number = number

    def set_state(self, state: str):
        for w in (self.dot, self.text):
            w.setProperty("state", state)
            w.style().unpolish(w)
            w.style().polish(w)
        self.dot.setText("✓" if state == "done" else str(self.number))


class SetupWindow(FramelessWindow):
    PAGES = ["welcome", "folder", "model", "install", "done"]

    def __init__(self):
        super().__init__(resizable=False)
        self.ui_lang = DEFAULT_LANG
        self.theme = DEFAULT_THEME
        self.tk = THEMES[self.theme]
        self.worker: InstallWorker | None = None
        self.installed_ok = False
        self.model_choice = "light"
        self.aux = Path(tempfile.gettempdir()) / "ghumanizer_setup_ui"
        self.aux.mkdir(parents=True, exist_ok=True)
        self.setWindowIcon(app_icon())
        self.setFixedSize(QSize(960, 620))
        self._texts: list = []
        self._build()
        self.apply_theme()
        self.retranslate()
        self.go(0)

    def t(self, key, /, *a, **kw):
        return tr(key, self.ui_lang, *a, **kw)

    def _bind(self, w, setter, key, upper=False):
        self._texts.append((w, setter, key, upper))
        return w

    def _lbl(self, key, obj=None, wrap=False, upper=False):
        l = QLabel()
        if obj:
            l.setObjectName(obj)
        l.setWordWrap(wrap)
        return self._bind(l, "setText", key, upper)

    # ---------------------------------------------------------------- build
    def _build(self):
        root = QWidget()
        root.setObjectName("Root")
        self.setCentralWidget(root)
        outer = QVBoxLayout(root)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        head = QFrame()
        head.setObjectName("Header")
        head.setFixedHeight(60)
        h = QHBoxLayout(head)
        h.setContentsMargins(22, 0, 12, 0)
        h.setSpacing(12)
        logo = QLabel()
        logo.setPixmap(logo_pixmap(32))
        h.addWidget(logo)
        word = QLabel(APP_NAME.upper())
        word.setObjectName("Word")
        h.addWidget(word)
        self.setup_lbl = QLabel()
        self.setup_lbl.setObjectName("MonoSmall")
        h.addWidget(self.setup_lbl, 0, Qt.AlignVCenter)
        h.addStretch(1)
        self.lang_btns = {}
        group = QButtonGroup(self)
        for text, code in (("RU", "ru"), ("UA", "uk"), ("EN", "en")):
            b = QPushButton(text)
            b.setObjectName("Lang")
            b.setCheckable(True)
            b.setChecked(code == self.ui_lang)
            b.setToolTip(UI_LANGS[code])
            b.clicked.connect(lambda _=False, c=code: self._lang_changed(c))
            group.addButton(b)
            self.lang_btns[code] = b
            h.addWidget(b)
        h.addSpacing(10)
        h.addWidget(self.window_buttons(self.t, maximize=False))
        self.make_draggable(head)
        outer.addWidget(head)

        body = QHBoxLayout()
        body.setSpacing(0)
        side = QFrame()
        side.setObjectName("Side")
        side.setFixedWidth(240)
        sl = QVBoxLayout(side)
        sl.setContentsMargins(20, 24, 20, 20)
        sl.setSpacing(4)
        sl.addWidget(self._bind(caption(), "setText", "inst.steps", True))
        sl.addSpacing(8)
        self.steps = []
        for i, key in enumerate(self.PAGES):
            item = StepItem(i + 1)
            self._bind(item.text, "setText", f"inst.step.{key}")
            self.steps.append(item)
            sl.addWidget(item)
        sl.addStretch(1)
        ver = QLabel(f"v{APP_VERSION}")
        ver.setObjectName("MonoSmall")
        sl.addWidget(ver)
        body.addWidget(side)

        content = QWidget()
        cl = QVBoxLayout(content)
        cl.setContentsMargins(36, 30, 36, 24)
        self.stack = QStackedWidget()
        self.stack.addWidget(self._page_welcome())
        self.stack.addWidget(self._page_folder())
        self.stack.addWidget(self._page_model())
        self.stack.addWidget(self._page_install())
        self.stack.addWidget(self._page_done())
        cl.addWidget(self.stack, 1)
        body.addWidget(content, 1)
        outer.addLayout(body, 1)

        bot = QFrame()
        bot.setObjectName("Bottom")
        bot.setFixedHeight(74)
        nav = QHBoxLayout(bot)
        nav.setContentsMargins(24, 0, 16, 0)
        nav.setSpacing(10)
        self.cancel_btn = QPushButton()
        self.cancel_btn.setObjectName("Secondary")
        self._bind(self.cancel_btn, "setText", "inst.btn.cancel")
        self.cancel_btn.clicked.connect(self.close)
        nav.addWidget(self.cancel_btn)
        nav.addStretch(1)
        self.back_btn = QPushButton()
        self.back_btn.setObjectName("Secondary")
        self._bind(self.back_btn, "setText", "inst.btn.back")
        self.back_btn.clicked.connect(lambda: self.go(self.stack.currentIndex() - 1))
        nav.addWidget(self.back_btn)
        self.next_btn = QPushButton()
        self.next_btn.setObjectName("Primary")
        self.next_btn.setMinimumWidth(150)
        self.next_btn.clicked.connect(self.next)
        nav.addWidget(self.next_btn)
        outer.addWidget(bot)

        for w in self.findChildren(QPushButton):
            w.setCursor(Qt.PointingHandCursor)

    def _page(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(12)
        return w, lay

    def _page_welcome(self):
        w, lay = self._page()
        lay.addWidget(self._lbl("inst.welcome.h", "H1"))
        lay.addWidget(self._lbl("inst.welcome.p", "Lead", wrap=True))
        lay.addSpacing(14)
        facts = QFrame()
        facts.setObjectName("Card")
        fl = QHBoxLayout(facts)
        fl.setContentsMargins(22, 16, 22, 16)
        for big, key, accent in (("3", "inst.f1", False), ("4", "inst.f2", False), ("100%", "inst.f3", True)):
            col = QVBoxLayout()
            col.setSpacing(0)
            col.addWidget(self._bind(caption(), "setText", f"{key}.c", True))
            v = QLabel(big)
            v.setObjectName("BigAccent" if accent else "Big")
            col.addWidget(v)
            col.addWidget(self._lbl(f"{key}.d", "MonoSmall", wrap=True))
            col.addStretch(1)
            fl.addLayout(col, 1)
        lay.addWidget(facts)
        lay.addStretch(1)
        return w

    def _page_folder(self):
        w, lay = self._page()
        lay.addWidget(self._lbl("inst.folder.h", "H1"))
        lay.addWidget(self._lbl("inst.folder.p", "Lead", wrap=True))
        lay.addSpacing(10)
        row = QHBoxLayout()
        row.setSpacing(8)
        self.dir_edit = QLineEdit(str(default_dir()))
        self.dir_edit.textChanged.connect(self._update_space)
        row.addWidget(self.dir_edit, 1)
        self.browse_btn = QPushButton()
        self.browse_btn.setIcon(icon("folder", self.tk["muted"], 16))
        self._bind(self.browse_btn, "setText", "inst.folder.browse")
        self.browse_btn.clicked.connect(self._browse)
        row.addWidget(self.browse_btn)
        lay.addLayout(row)
        self.space_lbl = QLabel()
        self.space_lbl.setObjectName("MonoSmall")
        lay.addWidget(self.space_lbl)
        lay.addSpacing(8)
        self.desktop_chk = QCheckBox()
        self.desktop_chk.setChecked(True)
        self._bind(self.desktop_chk, "setText", "inst.folder.desktop")
        lay.addWidget(self.desktop_chk)
        lay.addStretch(1)
        return w

    def _page_model(self):
        w, lay = self._page()
        lay.addWidget(self._lbl("inst.model.h", "H1"))
        lay.addWidget(self._lbl("inst.model.p", "Lead", wrap=True))
        lay.addSpacing(4)
        self.opts = {}
        for value, bars in (("light", 2), ("powerful", 4), ("none", 1)):
            card = OptionCard(bars=bars)
            self._bind(card.title, "setText", f"inst.model.{value}")
            self._bind(card.desc, "setText", f"inst.model.{value}.d")
            card.clicked.connect(lambda v=value: self._select_model(v))
            self.opts[value] = card
            lay.addWidget(card)
        self._bind(self.opts["powerful"].warn, "setText", "model.warn_powerful")
        self.sys_lbl = QLabel()
        self.sys_lbl.setObjectName("MonoSmall")
        self.sys_lbl.setWordWrap(True)
        lay.addSpacing(2)
        lay.addWidget(self.sys_lbl)
        lay.addStretch(1)
        self._select_model("light")
        return w

    def _page_install(self):
        w, lay = self._page()
        lay.addWidget(self._lbl("inst.install.h", "H1"))
        lay.addSpacing(36)
        self.big_pct = QLabel("0%")
        self.big_pct.setObjectName("BigPercent")
        lay.addWidget(self.big_pct)
        self.inst_msg = QLabel()
        self.inst_msg.setObjectName("Lead")
        lay.addWidget(self.inst_msg)
        lay.addSpacing(4)
        self.bar = QProgressBar()
        self.bar.setRange(0, 100)
        self.bar.setTextVisible(False)
        lay.addWidget(self.bar)
        lay.addSpacing(2)
        lay.addWidget(self._lbl("inst.install.overall", "MonoSmall"))
        lay.addStretch(1)
        return w

    def _page_done(self):
        w, lay = self._page()
        self.check_icon = QLabel()
        self.check_icon.setObjectName("CheckCircle")
        self.check_icon.setAlignment(Qt.AlignCenter)
        lay.addWidget(self.check_icon)
        lay.addSpacing(6)
        lay.addWidget(self._lbl("inst.done.h", "H1"))
        lay.addWidget(self._lbl("inst.done.p", "Lead", wrap=True))
        self.done_warn = QLabel()
        self.done_warn.setObjectName("Warn")
        self.done_warn.setWordWrap(True)
        self.done_warn.hide()
        lay.addWidget(self.done_warn)
        lay.addSpacing(8)
        self.launch_chk = QCheckBox()
        self.launch_chk.setChecked(True)
        self._bind(self.launch_chk, "setText", "inst.done.launch")
        lay.addWidget(self.launch_chk)
        lay.addStretch(1)
        return w

    # ---------------------------------------------------------- behaviour
    def retranslate(self):
        self.setWindowTitle(self.t("inst.title"))
        for w, setter, key, upper in self._texts:
            text = self.t(key)
            getattr(w, setter)(text.upper() if upper else text)
        self.setup_lbl.setText(self.t("inst.setup").upper())
        self.retranslate_window_buttons()
        self._update_space()
        self._model_changed()
        self._update_nav()

    def apply_theme(self):
        app = QApplication.instance()
        app.setPalette(palette(self.theme))
        app.setStyleSheet(installer_qss(self.theme, self.aux))
        self.check_icon.setPixmap(icon("check", self.tk["accent_light"], 30).pixmap(30, 30))

    def _lang_changed(self, code):
        self.ui_lang = code
        self.lang_btns[code].setChecked(True)
        self.retranslate()

    def _browse(self):
        path = QFileDialog.getExistingDirectory(self, self.t("inst.folder.pick"), self.dir_edit.text())
        if path:
            p = Path(path)
            if p.name.lower() != APP_NAME.lower():
                p = p / APP_NAME
            self.dir_edit.setText(str(p))

    def _update_space(self):
        if not hasattr(self, "space_lbl"):
            return
        need = 0
        if payload_path().exists():
            with zipfile.ZipFile(payload_path()) as z:
                need = sum(i.file_size for i in z.infolist())
        if self.selected_model() == "gemma3:4b":
            need += 3.4e9
        elif self.selected_model() == "gemma3:12b":
            need += 8.2e9
        anchor = Path(self.dir_edit.text() or default_dir())
        while not anchor.exists() and anchor.parent != anchor:
            anchor = anchor.parent
        try:
            free = shutil.disk_usage(anchor).free
            self.space_lbl.setText(self.t("inst.folder.space", need=human(need, self.ui_lang),
                                          free=human(free, self.ui_lang)))
        except OSError:
            self.space_lbl.setText("")

    def _select_model(self, value):
        self.model_choice = value
        for v, card in self.opts.items():
            card.set_selected(v == value)
        self._model_changed()

    def selected_model(self) -> str | None:
        return MODELS.get(self.model_choice)

    def _model_changed(self):
        if not hasattr(self, "sys_lbl"):
            return
        self.opts["powerful"].warn.setVisible(self.model_choice == "powerful")
        info = self.t("inst.model.ram", ram=ram_gb())
        if self.selected_model():
            info += " " + self.t("inst.model.ollama_ok" if ollama_installed() else "inst.model.ollama_need")
        self.sys_lbl.setText(info)
        self._update_space()

    def go(self, index: int):
        index = max(0, min(index, len(self.PAGES) - 1))
        self.stack.setCurrentIndex(index)
        for i, item in enumerate(self.steps):
            item.set_state("done" if i < index else "current" if i == index else "pending")
        self._update_nav()

    def _update_nav(self):
        page = self.PAGES[self.stack.currentIndex()]
        self.back_btn.setVisible(page in ("folder", "model"))
        self.cancel_btn.setVisible(page != "done")
        self.next_btn.setEnabled(page != "install")
        for b in self.lang_btns.values():
            b.setEnabled(page not in ("install",))
        key = {"model": "inst.btn.install", "install": "inst.btn.install", "done": "inst.btn.finish"}.get(
            page, "inst.btn.next")
        self.next_btn.setText(self.t(key))

    def next(self):
        page = self.PAGES[self.stack.currentIndex()]
        if page == "model":
            self.go(3)
            self.start_install()
        elif page == "done":
            if self.launch_chk.isChecked():
                exe = Path(self.dir_edit.text()) / EXE_NAME
                if exe.exists():
                    subprocess.Popen([str(exe)], cwd=str(exe.parent), creationflags=0x00000008)
            self.installed_ok = True
            self.close()
        else:
            self.go(self.stack.currentIndex() + 1)

    def start_install(self):
        target = Path(self.dir_edit.text()).expanduser()
        self.worker = InstallWorker(target, self.selected_model(), self.desktop_chk.isChecked(), self.ui_lang,
                                    self.theme)
        self.worker.progress.connect(self._on_progress)
        self.worker.finished_ok.connect(self._on_done)
        self.worker.failed.connect(self._on_failed)
        self.worker.start()

    def _on_progress(self, pct, msg):
        self.bar.setValue(pct)
        self.big_pct.setText(f"{pct}%")
        self.inst_msg.setText(msg)

    def _on_done(self, warning):
        self.bar.setValue(100)
        self.big_pct.setText("100%")
        if warning:
            self.done_warn.setText(warning)
            self.done_warn.show()
        self.go(4)

    def _on_failed(self, msg):
        if msg:
            QMessageBox.critical(self, self.t("inst.error"), msg)
        self.go(2)

    def closeEvent(self, e):
        page = self.PAGES[self.stack.currentIndex()]
        if page != "done" and not self.installed_ok:
            if QMessageBox.question(self, self.t("inst.title"), self.t("inst.cancel.q")) != QMessageBox.Yes:
                e.ignore()
                return
            if self.worker and self.worker.isRunning():
                self.worker.cancel()
                self.worker.wait(5000)
        super().closeEvent(e)


def silent_install(args: list[str]) -> int:
    """GHumanizer-Setup.exe /S [/D=folder] [/MODEL=light|powerful|none] [/NODESKTOP]
    Installs without a window and writes a log to %TEMP%\\GHumanizer-setup.log."""
    from PySide6.QtCore import QCoreApplication

    QCoreApplication.instance() or QCoreApplication(sys.argv)
    target, model, desktop = default_dir(), MODELS["light"], True
    for a in args:
        up = a.upper()
        if up.startswith("/D="):
            target = Path(a[3:].strip('"'))
        elif up.startswith("/MODEL="):
            model = MODELS.get(a[7:].lower())
        elif up == "/NODESKTOP":
            desktop = False
    log = Path(tempfile.gettempdir()) / "GHumanizer-setup.log"
    result = {"code": 1}
    with open(log, "w", encoding="utf-8") as f:
        w = InstallWorker(target, model, desktop, DEFAULT_LANG, DEFAULT_THEME)
        last = {"line": ""}

        def progress(p, m):
            line = f"{p:3d}% {m}"
            if line != last["line"]:
                last["line"] = line
                f.write(line + "\n")
                f.flush()

        w.progress.connect(progress)

        def ok(warning):
            f.write(f"OK {warning}\n")
            result["code"] = 0

        w.finished_ok.connect(ok)
        w.failed.connect(lambda err: f.write(f"FAILED {err}\n"))
        w.run()  # synchronously, in this thread
    return result["code"]


def main():
    if any(a.upper() == "/S" for a in sys.argv[1:]):
        return silent_install(sys.argv[1:])
    QApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    win = SetupWindow()
    win.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
