"""Build GHumanizer and its installer.

    python build.py            # app + GHumanizer-Setup.exe
    python build.py --app      # only the app folder (dist/GHumanizer)
    python build.py --installer-only   # reuse dist/GHumanizer, rebuild only the setup

Steps: app icon -> PyInstaller (onedir) -> trim unused files -> self-test ->
zip into build/app_payload.zip -> PyInstaller (onefile) for the installer.
Result: dist/GHumanizer-Setup.exe
"""
from __future__ import annotations

import os
import shutil
import struct
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BUILD = ROOT / "build"
DIST = ROOT / "dist"
APP_DIR = DIST / "GHumanizer"
PAYLOAD = BUILD / "app_payload.zip"
ICON = BUILD / "ghumanizer.ico"
SEP = ";" if os.name == "nt" else ":"

# Qt parts the app never loads (no QML, no WebEngine, no PDF view, no software OpenGL).
QT_DROP = [
    "opengl32sw.dll", "Qt6Quick.dll", "Qt6Qml.dll", "Qt6QmlModels.dll", "Qt6QmlMeta.dll",
    "Qt6QmlWorkerScript.dll", "Qt6Pdf.dll", "Qt6VirtualKeyboard.dll", "Qt6OpenGL.dll",
    "translations",
    "plugins/platforminputcontexts", "plugins/imageformats/qpdf.dll",
    "plugins/imageformats/qtiff.dll", "plugins/imageformats/qwebp.dll",
    "plugins/imageformats/qicns.dll", "plugins/imageformats/qtga.dll",
    "plugins/imageformats/qwbmp.dll", "plugins/generic", "plugins/networkinformation",
    "plugins/tls/qcertonlybackend.dll",
]
WORDFREQ_KEEP = {f"{size}_{lang}.msgpack.gz" for size in ("large", "small") for lang in ("en", "ru", "uk")}
EXCLUDES = ["PIL", "fontTools", "tkinter", "matplotlib", "IPython", "pytest",
            "PySide6.QtQml", "PySide6.QtQuick", "PySide6.QtWebEngineCore", "PySide6.QtPdf",
            "PySide6.QtOpenGL", "PySide6.QtMultimedia", "PySide6.Qt3DCore",
            "cryptography", "pygments"]  # optional for the Anthropic SDK; not used


def log(msg: str) -> None:
    print(f"\n== {msg}", flush=True)


def run(cmd: list[str], **kw) -> None:
    print("  $", " ".join(str(c) for c in cmd), flush=True)
    subprocess.run([str(c) for c in cmd], check=True, cwd=ROOT, **kw)


def make_icon() -> None:
    """Multi-size .ico (PNG entries) drawn by the same code as the in-app icon."""
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtCore import QBuffer, QByteArray, QIODevice
    from PySide6.QtGui import QGuiApplication

    sys.path.insert(0, str(ROOT))
    app = QGuiApplication.instance() or QGuiApplication([])
    from ui.theme import app_icon

    icon = app_icon()
    images = []
    for size in (16, 24, 32, 48, 64, 128, 256):
        data = QByteArray()
        buf = QBuffer(data)
        buf.open(QIODevice.WriteOnly)
        icon.pixmap(size, size).save(buf, "PNG")
        images.append((size, bytes(data)))
    header = struct.pack("<HHH", 0, 1, len(images))
    offset = 6 + 16 * len(images)
    entries, blobs = b"", b""
    for size, png in images:
        dim = 0 if size >= 256 else size
        entries += struct.pack("<BBBBHHII", dim, dim, 0, 0, 1, 32, len(png), offset)
        blobs += png
        offset += len(png)
    ICON.write_bytes(header + entries + blobs)
    del app


def pyinstaller(*args: str) -> None:
    run([sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean",
         "--workpath", BUILD / "pyi", "--specpath", BUILD, *args])


def build_app() -> None:
    log("Building the app (onedir)")
    excl = [x for e in EXCLUDES for x in ("--exclude-module", e)]
    pyinstaller("--onedir", "--windowed", "--name", "GHumanizer", "--icon", ICON,
                "--distpath", DIST,
                "--collect-all", "pymorphy3", "--collect-all", "pymorphy3_dicts_uk",
                "--collect-all", "pymorphy3_dicts_ru", "--collect-all", "lemminflect",
                "--collect-data", "wordfreq",
                "--add-data", f"{ROOT / 'data'}{SEP}data",
                *excl, ROOT / "main.py")


def trim_app() -> None:
    log("Removing unused files")
    internal = APP_DIR / "_internal"
    before = folder_size(APP_DIR)
    qt = internal / "PySide6"
    for rel in QT_DROP:
        p = qt / rel
        if p.is_dir():
            shutil.rmtree(p)
        elif p.exists():
            p.unlink()
    wf = internal / "wordfreq" / "data"
    if wf.is_dir():
        for f in wf.iterdir():
            if f.name not in WORDFREQ_KEEP:
                f.unlink()
    print(f"  {before / 2**20:.0f} MB -> {folder_size(APP_DIR) / 2**20:.0f} MB")


def selftest() -> None:
    log("Self-test of the built app")
    out = BUILD / "selftest.txt"
    out.unlink(missing_ok=True)
    subprocess.run([APP_DIR / "GHumanizer.exe", "--selftest", out], timeout=300, check=False)
    text = out.read_text(encoding="utf-8") if out.exists() else "no output"
    print(text)
    if not text.strip().endswith("OK") or "FAIL" in text:
        sys.exit("Self-test failed: the built app does not work.")


def make_payload() -> None:
    log("Packing the app into app_payload.zip")
    PAYLOAD.unlink(missing_ok=True)
    with zipfile.ZipFile(PAYLOAD, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for f in sorted(APP_DIR.rglob("*")):
            if f.is_file():
                z.write(f, f.relative_to(APP_DIR).as_posix())
    print(f"  {PAYLOAD.stat().st_size / 2**20:.0f} MB")


def build_installer() -> None:
    log("Building the installer (onefile)")
    excl = [x for e in EXCLUDES + ["numpy", "pymorphy3", "lemminflect", "wordfreq", "fitz", "pymupdf", "docx", "lxml"]
            for x in ("--exclude-module", e)]
    pyinstaller("--onefile", "--windowed", "--name", "GHumanizer-Setup", "--icon", ICON,
                "--distpath", DIST, "--paths", ROOT,
                "--add-data", f"{PAYLOAD}{SEP}.",
                *excl, ROOT / "installer" / "setup_app.py")
    exe = DIST / "GHumanizer-Setup.exe"
    print(f"  {exe} ({exe.stat().st_size / 2**20:.0f} MB)")


def folder_size(path: Path) -> int:
    return sum(f.stat().st_size for f in path.rglob("*") if f.is_file())


def main() -> None:
    BUILD.mkdir(exist_ok=True)
    make_icon()
    if "--installer-only" not in sys.argv:  # reuse dist/GHumanizer from an earlier run
        build_app()
        trim_app()
        selftest()
    if "--app" in sys.argv:
        return
    make_payload()
    build_installer()
    log("Done")


if __name__ == "__main__":
    main()
