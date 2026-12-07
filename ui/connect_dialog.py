"""Dialog for connecting a model: a local .gguf file (registered in Ollama) or a cloud API."""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtWidgets import (
    QComboBox, QDialog, QFileDialog, QFrame, QHBoxLayout, QLabel, QLineEdit, QProgressBar, QPushButton,
    QStackedWidget, QStyledItemDelegate, QVBoxLayout, QWidget,
)

from humanizer.engine_api import PROVIDERS, ApiConnection, check_connection, list_remote_models
from humanizer.engine_llm import create_from_gguf, model_name_from_file

from . import keystore
from .theme import DEFAULT_THEME, THEMES, icon
from .widgets import caption
from .workers import CallWorker


class ConnectDialog(QDialog):
    """Emits `connected(data)`: an Ollama model name or "api:<id>" to select in the app."""

    connected = Signal(str)
    removed = Signal(str)

    def __init__(self, parent, t, start_tab: str = "file"):
        super().__init__(parent, Qt.Dialog | Qt.FramelessWindowHint)
        self.t = t
        self.tk = THEMES[DEFAULT_THEME]
        self.worker: CallWorker | None = None
        self.setModal(True)
        self.setFixedWidth(600)
        self._build()
        self._tab("api" if start_tab == "api" else "file")
        self._provider_changed()
        self._fill_list()

    # ------------------------------------------------------------------ build
    def _build(self):
        frame = QFrame(self)
        frame.setObjectName("Dialog")
        frame.setStyleSheet(f"#Dialog {{ background: {self.tk['bg']}; border: 1px solid {self.tk['border']}; }}")
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(frame)
        v = QVBoxLayout(frame)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(0)

        head = QFrame()
        head.setObjectName("Header")
        head.setFixedHeight(54)
        h = QHBoxLayout(head)
        h.setContentsMargins(22, 0, 10, 0)
        title = QLabel(self.t("conn.title"))
        title.setObjectName("OptionTitle")
        h.addWidget(title)
        h.addStretch(1)
        close = QPushButton()
        close.setObjectName("Close")
        close.setIcon(icon("close", self.tk["muted"], 18))
        close.setIconSize(QSize(18, 18))
        close.setToolTip(self.t("win.close"))
        close.clicked.connect(self.reject)
        h.addWidget(close)
        head.mousePressEvent = self._drag
        v.addWidget(head)

        body = QVBoxLayout()
        body.setContentsMargins(24, 18, 24, 22)
        body.setSpacing(12)
        tabs = QHBoxLayout()
        tabs.setSpacing(6)
        self.tab_btns = {}
        for key in ("file", "api"):
            b = QPushButton(self.t(f"conn.tab.{key}"))
            b.setObjectName("Toggle")
            b.setCheckable(True)
            b.setCursor(Qt.PointingHandCursor)
            b.clicked.connect(lambda _=False, k=key: self._tab(k))
            tabs.addWidget(b)
            self.tab_btns[key] = b
        tabs.addStretch(1)
        body.addLayout(tabs)
        self.stack = QStackedWidget()
        self.stack.addWidget(self._file_page())
        self.stack.addWidget(self._api_page())
        body.addWidget(self.stack)

        self.busy = QProgressBar()
        self.busy.setRange(0, 0)
        self.busy.setTextVisible(False)
        self.busy.hide()
        body.addWidget(self.busy)
        self.status = QLabel()
        self.status.setObjectName("Message")
        self.status.setWordWrap(True)
        body.addWidget(self.status)
        v.addLayout(body)

        for box in self.findChildren(QComboBox):
            box.setItemDelegate(QStyledItemDelegate(box))

    def _drag(self, e):
        if e.button() == Qt.LeftButton and self.windowHandle():
            self.windowHandle().startSystemMove()

    def _lead(self, key):
        lbl = QLabel(self.t(key))
        lbl.setObjectName("Lead")
        lbl.setWordWrap(True)
        return lbl

    def _file_page(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 4, 0, 0)
        lay.setSpacing(8)
        lay.addWidget(self._lead("conn.file.p"))
        lay.addSpacing(4)
        lay.addWidget(caption(self.t("conn.file.path").upper()))
        row = QHBoxLayout()
        self.path_edit = QLineEdit()
        self.path_edit.textChanged.connect(self._path_changed)
        row.addWidget(self.path_edit, 1)
        browse = QPushButton(self.t("inst.folder.browse"))
        browse.setIcon(icon("folder", self.tk["muted"], 16))
        browse.clicked.connect(self._browse)
        row.addWidget(browse)
        lay.addLayout(row)
        lay.addWidget(caption(self.t("conn.file.name").upper()))
        self.name_edit = QLineEdit()
        lay.addWidget(self.name_edit)
        lay.addSpacing(6)
        row = QHBoxLayout()
        row.addStretch(1)
        self.add_btn = QPushButton(self.t("conn.file.add"))
        self.add_btn.setObjectName("Primary")
        self.add_btn.clicked.connect(self._add_file)
        row.addWidget(self.add_btn)
        lay.addLayout(row)
        lay.addStretch(1)
        return w

    def _api_page(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 4, 0, 0)
        lay.setSpacing(8)
        lay.addWidget(self._lead("conn.api.p"))
        lay.addSpacing(4)
        lay.addWidget(caption(self.t("conn.api.provider").upper()))
        self.provider_box = QComboBox()
        for pid, p in PROVIDERS.items():
            self.provider_box.addItem(p["label"] or self.t("conn.api.custom"), pid)
        self.provider_box.currentIndexChanged.connect(self._provider_changed)
        lay.addWidget(self.provider_box)
        self.base_cap = caption(self.t("conn.api.base").upper())
        lay.addWidget(self.base_cap)
        self.base_edit = QLineEdit()
        self.base_edit.setPlaceholderText("http://localhost:1234/v1")
        lay.addWidget(self.base_edit)
        lay.addWidget(caption(self.t("conn.api.key").upper()))
        self.key_edit = QLineEdit()
        self.key_edit.setEchoMode(QLineEdit.Password)
        self.key_edit.setPlaceholderText(self.t("conn.api.key_ph"))
        lay.addWidget(self.key_edit)
        lay.addWidget(caption(self.t("conn.api.model").upper()))
        row = QHBoxLayout()
        self.model_combo = QComboBox()
        self.model_combo.setEditable(True)
        self.model_combo.setInsertPolicy(QComboBox.NoInsert)
        row.addWidget(self.model_combo, 1)
        self.load_btn = QPushButton(self.t("conn.api.load"))
        self.load_btn.setIcon(icon("refresh", self.tk["muted"], 16))
        self.load_btn.clicked.connect(self._load_models)
        row.addWidget(self.load_btn)
        lay.addLayout(row)
        store = QLabel(self.t("conn.api.store"))
        store.setObjectName("MonoSmall")
        store.setWordWrap(True)
        lay.addWidget(store)
        lay.addSpacing(4)
        row = QHBoxLayout()
        row.addStretch(1)
        self.check_btn = QPushButton(self.t("conn.api.check"))
        self.check_btn.setObjectName("Secondary")
        self.check_btn.clicked.connect(self._check)
        row.addWidget(self.check_btn)
        self.save_btn = QPushButton(self.t("conn.api.save"))
        self.save_btn.setObjectName("Primary")
        self.save_btn.clicked.connect(self._save)
        row.addWidget(self.save_btn)
        lay.addLayout(row)
        self.list_cap = caption(self.t("conn.api.list").upper())
        lay.addWidget(self.list_cap)
        self.list_box = QVBoxLayout()
        self.list_box.setSpacing(4)
        lay.addLayout(self.list_box)
        return w

    # --------------------------------------------------------------- behaviour
    def _tab(self, key):
        for k, b in self.tab_btns.items():
            b.setChecked(k == key)
        self.stack.setCurrentIndex(0 if key == "file" else 1)
        self._say("")
        self.adjustSize()

    def _say(self, text, error=False):
        self.status.setText(text)
        self.status.setProperty("kind", "error" if error else "")
        self.status.style().unpolish(self.status)
        self.status.style().polish(self.status)
        self.status.setVisible(bool(text))

    def _msg(self, text):
        key, *args = text.split("|")
        translated = self.t(key, *args)
        return translated if translated != key else text

    def _run(self, fn, *args, on_done):
        if self.worker and self.worker.isRunning():
            return
        self.worker = CallWorker(fn, *args)
        self.worker.done.connect(on_done)
        self.worker.failed.connect(lambda m: self._say(self._msg(m), error=True))
        self.worker.finished.connect(lambda: self._set_busy(False))
        self._set_busy(True)
        self.worker.start()

    def _set_busy(self, busy):
        self.busy.setVisible(busy)
        for b in (self.add_btn, self.check_btn, self.save_btn, self.load_btn, *self.tab_btns.values()):
            b.setEnabled(not busy)

    def reject(self):
        if self.worker and self.worker.isRunning():
            return  # let the running step finish (ollama create / network call)
        super().reject()

    # file page
    def _browse(self):
        path, _ = QFileDialog.getOpenFileName(self, self.t("conn.file.path"), "", self.t("conn.file.filter"))
        if path:
            self.path_edit.setText(path)

    def _path_changed(self, path):
        if path.strip():
            self.name_edit.setText(model_name_from_file(path.strip()))

    def _add_file(self):
        path, name = self.path_edit.text().strip(), self.name_edit.text().strip().lower()
        if not path or not Path(path).is_file():
            self._say(self.t("err.model_file"), error=True)
            return
        self._say(self.t("conn.file.adding"))

        def done(model):
            self._say(self.t("conn.file.done", name=model))
            self.connected.emit(model)

        self._run(create_from_gguf, path, name, on_done=done)

    # api page
    def _provider_changed(self):
        pid = self.provider_box.currentData()
        p = PROVIDERS[pid]
        custom = pid == "custom"
        self.base_cap.setVisible(custom)
        self.base_edit.setVisible(custom)
        self.model_combo.clear()
        if p["model"]:
            self.model_combo.addItem(p["model"])
        self.model_combo.setEditText(p["model"])
        self._say("")
        self.adjustSize()

    def _conn(self) -> ApiConnection | None:
        pid = self.provider_box.currentData()
        conn = ApiConnection(id="", provider=pid, model=self.model_combo.currentText().strip(),
                             base=self.base_edit.text().strip() if pid == "custom" else "",
                             key=self.key_edit.text().strip())
        if (not conn.key and pid != "custom") or (pid == "custom" and not conn.base):
            self._say(self.t("conn.api.need"), error=True)
            return None
        return conn

    def _load_models(self):
        conn = self._conn()
        if not conn:
            return
        self._say(self.t("conn.busy"))

        def done(models):
            current = self.model_combo.currentText()
            self.model_combo.clear()
            self.model_combo.addItems(models)
            self.model_combo.setEditText(current if current in models or not models else models[0])
            self._say(self.t("conn.api.loaded", n=len(models)))

        self._run(list_remote_models, conn, on_done=done)

    def _check(self):
        conn = self._conn()
        if not conn or not conn.model:
            self._say(self.t("conn.api.need"), error=True)
            return
        self._say(self.t("conn.api.checking"))
        self._run(check_connection, conn, on_done=lambda _: self._say(self.t("conn.api.ok")))

    def _save(self):
        conn = self._conn()
        if not conn or not conn.model:
            self._say(self.t("conn.api.need"), error=True)
            return
        conn = keystore.add_connection(conn)
        self.key_edit.clear()
        self._fill_list()
        self._say(self.t("conn.api.saved"))
        self.connected.emit(f"api:{conn.id}")

    def _fill_list(self):
        while self.list_box.count():
            item = self.list_box.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        conns = keystore.load_connections()
        self.list_cap.setVisible(bool(conns))
        for c in conns:
            row = QFrame()
            row.setObjectName("Option")
            rl = QHBoxLayout(row)
            rl.setContentsMargins(12, 6, 6, 6)
            lbl = QLabel(c.label())
            rl.addWidget(lbl, 1)
            rm = QPushButton(self.t("conn.api.remove"))
            rm.setObjectName("Ghost")
            rm.clicked.connect(lambda _=False, cid=c.id: self._remove(cid))
            rl.addWidget(rm)
            self.list_box.addWidget(row)
        self.adjustSize()

    def _remove(self, cid):
        keystore.remove_connection(cid)
        self._fill_list()
        self.removed.emit(f"api:{cid}")
