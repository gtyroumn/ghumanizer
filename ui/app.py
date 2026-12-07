"""Main window of GHumanizer."""
from __future__ import annotations

import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QSettings, QSize, Qt, QTimer
from PySide6.QtGui import QAction, QGuiApplication, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QApplication, QButtonGroup, QComboBox, QFileDialog, QFrame, QHBoxLayout, QLabel, QMenu, QMessageBox,
    QProgressBar, QPushButton, QScrollArea, QStyledItemDelegate, QVBoxLayout, QWidget,
)

from humanizer.engine_api import ApiEngine
from humanizer.engine_llm import MODEL_PRESETS, LlmEngine, human_size, list_models, offline_alternatives
from humanizer.engine_offline import OfflineEngine
from humanizer.files import read_file, save_text
from humanizer.result import Change, HumanizeResult
from humanizer.styles import STYLES
from humanizer.textutils import count_words, detect_language

from . import history, keystore
from .connect_dialog import ConnectDialog
from .editors import InputEdit, OutputEdit
from .i18n import DEFAULT_LANG, UI_LANGS, is_key, tr
from .stepslider import StepSlider
from .theme import DEFAULT_THEME, THEMES, app_icon, full_stylesheet, icon, logo_pixmap, palette
from .widgets import FramelessWindow, OptionCard, caption
from .workers import CallWorker, HumanizeWorker, PullWorker

APP_NAME = "GHumanizer"
AUX_DIR = Path(tempfile.gettempdir()) / "ghumanizer_ui"
LANG_BUTTONS = (("RU", "ru"), ("UA", "uk"), ("EN", "en"))
MESSAGE_MS = 5000      # how long a message stays next to the progress bar when nothing is running


class MainWindow(FramelessWindow):
    def __init__(self):
        super().__init__(resizable=True)
        self.settings = QSettings("GHumanizer", "GHumanizer")
        self.ui_lang = self.settings.value("ui_lang", DEFAULT_LANG)
        if self.ui_lang not in UI_LANGS:
            self.ui_lang = DEFAULT_LANG
        self.theme = DEFAULT_THEME
        self.tk = THEMES[self.theme]
        self.style_code = "neutral"
        self.engine = "offline"
        self.worker: HumanizeWorker | None = None
        self.pull_worker: PullWorker | None = None
        self.bg_workers: list = []
        self.models: list[str] | None = None
        self.result_lang = "uk"
        self.last_run: dict | None = None      # seconds, engine label, lang, manual
        self._busy = False
        self._started = 0.0
        self._texts: list = []                 # (widget, setter, key, upper) for live re-translation
        self._want_model: str | None = None    # model to select once the list is refreshed

        self.setWindowIcon(app_icon())
        self.resize(1360, 860)
        self.setMinimumSize(QSize(1120, 700))
        self._build()
        self._restore()
        self.apply_theme()
        self.retranslate()
        self.refresh_models()

    # ----------------------------------------------------------- helpers
    def t(self, key: str, /, *a, **kw) -> str:
        return tr(key, self.ui_lang, *a, **kw)

    def _bind(self, widget, setter: str, key: str, upper: bool = False):
        self._texts.append((widget, setter, key, upper))
        return widget

    def _label(self, key: str, name: str | None = None) -> QLabel:
        lbl = QLabel()
        if name:
            lbl.setObjectName(name)
        return self._bind(lbl, "setText", key)

    def _caption(self, key: str) -> QLabel:
        return self._bind(caption(), "setText", key, upper=True)

    def _button(self, key: str | None, icon_name: str | None, slot, tip: str | None = None, obj: str | None = None,
                color: str | None = None):
        b = QPushButton()
        if obj:
            b.setObjectName(obj)
        if key:
            self._bind(b, "setText", key)
        if tip:
            self._bind(b, "setToolTip", tip)
        if icon_name:
            b.setIcon(icon(icon_name, color or self.tk["muted"], 16))
            b.setIconSize(QSize(16, 16))
        b.setCursor(Qt.PointingHandCursor)
        b.clicked.connect(slot)
        return b

    # ---------------------------------------------------------------- UI
    def _build(self):
        root = QWidget()
        root.setObjectName("Root")
        self.setCentralWidget(root)
        outer = QVBoxLayout(root)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        outer.addWidget(self._build_header())
        body = QHBoxLayout()
        body.setSpacing(0)
        body.addWidget(self._build_sidebar())
        body.addWidget(self._build_main(), 1)
        outer.addLayout(body, 1)
        outer.addWidget(self._build_bottom())

        # Fusion draws combo pop-ups with a delegate that ignores style sheets; use a styled one
        for box in self.findChildren(QComboBox):
            box.setItemDelegate(QStyledItemDelegate(box))

        self.stats_timer = QTimer(self)
        self.stats_timer.setSingleShot(True)
        self.stats_timer.timeout.connect(self.update_stats)
        self.msg_timer = QTimer(self)
        self.msg_timer.setSingleShot(True)
        self.msg_timer.timeout.connect(self._clear_message)

        QShortcut(QKeySequence("Ctrl+Return"), self, self.start)
        QShortcut(QKeySequence("Ctrl+Enter"), self, self.start)
        QShortcut(QKeySequence("Ctrl+O"), self, self.open_file)
        QShortcut(QKeySequence("Ctrl+S"), self, self.save_output)
        QShortcut(QKeySequence("Escape"), self, self.cancel)
        self._status_key = None

    def _build_header(self):
        head = QFrame()
        head.setObjectName("Header")
        head.setFixedHeight(60)
        h = QHBoxLayout(head)
        h.setContentsMargins(22, 0, 12, 0)
        h.setSpacing(12)
        self.logo = QLabel()
        self.logo.setPixmap(logo_pixmap(32))
        h.addWidget(self.logo)
        word = QLabel(APP_NAME.upper())
        word.setObjectName("Word")
        h.addWidget(word)
        h.addStretch(1)
        self.hist_btn = self._button("btn.history", "history", self.show_history)
        h.addWidget(self.hist_btn)
        h.addSpacing(8)
        self.lang_group = QButtonGroup(self)
        self.lang_group.setExclusive(True)
        self.lang_btns = {}
        for text, code in LANG_BUTTONS:
            b = QPushButton(text)
            b.setObjectName("Lang")
            b.setCheckable(True)
            b.setCursor(Qt.PointingHandCursor)
            b.setToolTip(UI_LANGS[code])
            b.setChecked(code == self.ui_lang)
            b.clicked.connect(lambda _=False, c=code: self._ui_lang_changed(c))
            self.lang_group.addButton(b)
            self.lang_btns[code] = b
            h.addWidget(b)
        h.addSpacing(10)
        h.addWidget(self.window_buttons(self.t))
        self.make_draggable(head)
        return head

    def _build_sidebar(self):
        side = QFrame()
        side.setObjectName("Side")
        side.setFixedWidth(292)
        sv = QVBoxLayout(side)
        sv.setContentsMargins(0, 0, 1, 0)  # keep the dividing line visible
        scroll = QScrollArea()
        scroll.setObjectName("SideScroll")
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        inner = QWidget()
        inner.setObjectName("SideInner")
        scroll.setWidget(inner)
        sv.addWidget(scroll)
        s = QVBoxLayout(inner)
        s.setContentsMargins(18, 20, 18, 16)
        s.setSpacing(3)

        s.addWidget(self._caption("cap.style"))
        s.addSpacing(6)
        self.style_group = QButtonGroup(self)
        self.style_group.setExclusive(True)
        self.style_btns = {}
        for code in STYLES:
            b = QPushButton()
            b.setObjectName("Nav")
            b.setCheckable(True)
            b.setCursor(Qt.PointingHandCursor)
            b.setIconSize(QSize(20, 20))
            self._bind(b, "setText", f"style.{code}")
            b.toggled.connect(lambda on, c=code: self._style_toggled(c, on))
            self.style_group.addButton(b)
            self.style_btns[code] = b
            s.addWidget(b)

        s.addSpacing(14)
        s.addWidget(self._caption("cap.intensity"))
        s.addSpacing(2)
        row = QHBoxLayout()
        row.setSpacing(10)
        self.intensity = StepSlider(3)
        self.intensity.setValue(1)
        self.intensity.setFixedWidth(150)
        self.intensity_lbl = QLabel()
        self.intensity.valueChanged.connect(lambda v: self.intensity_lbl.setText(self.t(f"int.{v}")))
        row.addWidget(self.intensity)
        row.addWidget(self.intensity_lbl)
        row.addStretch(1)
        s.addLayout(row)

        s.addSpacing(10)
        s.addWidget(self._caption("cap.lang"))
        s.addSpacing(4)
        self.lang_box = QComboBox()
        for code in ("auto", "uk", "ru", "en"):
            self.lang_box.addItem(code, code)
        self.lang_box.currentIndexChanged.connect(lambda: self.stats_timer.start(50))
        s.addWidget(self.lang_box)

        s.addSpacing(16)
        s.addWidget(self._caption("cap.engine"))
        s.addSpacing(4)
        self.engine_cards = {"offline": OptionCard(bars=1), "llm": OptionCard(bars=3)}
        for code, card in self.engine_cards.items():
            self._bind(card.title, "setText", f"eng.{code}.t")
            card.clicked.connect(lambda c=code: self.set_engine(c))
            s.addWidget(card)
            s.addSpacing(4)
        self._bind(self.engine_cards["offline"].desc, "setText", "eng.offline.d")

        # model choice, shown only for the AI engine
        self.model_panel = QWidget()
        mp = QVBoxLayout(self.model_panel)
        mp.setContentsMargins(0, 10, 0, 0)
        mp.setSpacing(6)
        mh = QHBoxLayout()
        mh.setSpacing(4)
        mh.addWidget(self._caption("cap.model"))
        mh.addStretch(1)
        self.refresh_btn = self._button(None, "refresh", self.refresh_models, "tip.refresh", "Icon")
        self.help_btn = self._button(None, "help", self.show_llm_help, "tip.help", "Icon")
        for b in (self.refresh_btn, self.help_btn):
            b.setIconSize(QSize(14, 14))
            mh.addWidget(b)
        mp.addLayout(mh)
        self.model_box = QComboBox()
        self.model_box.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.model_box.setMinimumContentsLength(10)
        self.model_box.view().setMinimumWidth(320)
        self.model_box.currentIndexChanged.connect(self._model_changed)
        mp.addWidget(self.model_box)
        self.model_note = QLabel()
        self.model_note.setWordWrap(True)
        mp.addWidget(self.model_note)
        self.dl_btn = self._button("btn.download", "download", self.download_model, None, "Soft",
                                   self.tk["accent_light"])
        mp.addWidget(self.dl_btn)
        self.connect_btn = self._button("btn.connect", "plus", self.open_connect)
        mp.addWidget(self.connect_btn)
        s.addWidget(self.model_panel)
        s.addStretch(1)
        return side

    def _build_main(self):
        main = QWidget()
        m = QVBoxLayout(main)
        m.setContentsMargins(28, 20, 28, 20)
        m.setSpacing(16)
        title = QHBoxLayout()
        title.setSpacing(16)
        title.addWidget(self._label("page.title", "Title"))
        self.lead = QLabel()
        self.lead.setObjectName("Muted")
        title.addWidget(self.lead, 0, Qt.AlignBottom)
        title.addStretch(1)
        m.addLayout(title)

        eds = QHBoxLayout()
        eds.setSpacing(16)
        in_card, in_lay, in_head = self._card("card.input")
        in_head.addWidget(self._button("btn.open", "open", self.open_file, "tip.open"))
        in_head.addWidget(self._button("btn.paste", "paste", self.paste_input, "tip.paste"))
        in_head.addWidget(self._button("btn.clear", "clear", lambda: self.input.clear(), "tip.clear"))
        self.input = InputEdit()
        self._bind(self.input, "setPlaceholderText", "ph.input")
        self.input.fileDropped.connect(self.load_file)
        self.input.textChanged.connect(lambda: self.stats_timer.start(250))
        in_lay.addWidget(self.input, 1)
        self.in_stats = QLabel()
        self.in_stats.setObjectName("MonoSmall")
        in_lay.addWidget(self.in_stats)
        eds.addWidget(in_card, 1)

        out_card, out_lay, out_head = self._card("card.output")
        self.hl_btn = self._button("btn.highlight", "highlight", lambda: None, "tip.highlight", "Toggle")
        self.hl_btn.setCheckable(True)
        self.hl_btn.setChecked(True)
        self.hl_btn.toggled.connect(self._highlight_toggled)
        out_head.addWidget(self.hl_btn)
        out_head.addWidget(self._button("btn.copy", "copy", self.copy_output, "tip.copy"))
        out_head.addWidget(self._button("btn.save", "save", self.save_output, "tip.save"))
        self.output = OutputEdit()
        self.output.tr_fn = self.t
        self._bind(self.output, "setPlaceholderText", "ph.output")
        self.output.wordMenuRequested.connect(self.show_word_menu)
        self.output.rephraseSelectionRequested.connect(self.rephrase_selection)
        self.output.textChanged.connect(lambda: self.stats_timer.start(250))
        out_lay.addWidget(self.output, 1)
        self.out_stats = QLabel()
        self.out_stats.setObjectName("MonoSmall")
        out_lay.addWidget(self.out_stats)
        eds.addWidget(out_card, 1)
        m.addLayout(eds, 1)

        kpi = QFrame()
        kpi.setObjectName("Card")
        kl = QHBoxLayout(kpi)
        kl.setContentsMargins(22, 14, 22, 14)
        kl.setSpacing(0)
        self.kpi = {}
        for key in ("words", "changed", "lang", "time"):
            col = QVBoxLayout()
            col.setSpacing(0)
            col.addWidget(self._caption(f"kpi.{key}"))
            val = QLabel("—")
            val.setObjectName("BigAccent" if key == "changed" else "Big")
            note = QLabel()
            note.setObjectName("MonoSmall")
            col.addWidget(val)
            col.addWidget(note)
            kl.addLayout(col, 1)
            self.kpi[key] = (val, note)
        m.addWidget(kpi)
        return main

    def _build_bottom(self):
        bot = QFrame()
        bot.setObjectName("Bottom")
        bot.setFixedHeight(74)
        b = QHBoxLayout(bot)
        b.setContentsMargins(24, 0, 16, 0)
        b.setSpacing(12)
        self.percent = QLabel("0%")
        self.percent.setObjectName("MonoVal")
        self.percent.setMinimumWidth(36)
        b.addWidget(self.percent)
        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        self.progress.setTextVisible(False)
        self.progress.setFixedWidth(320)
        b.addWidget(self.progress)
        b.addSpacing(6)
        self.message = QLabel()
        self.message.setObjectName("Message")
        b.addWidget(self.message, 1)
        self.cancel_btn = self._button("btn.cancel", None, self.cancel, None, "Secondary")
        self.cancel_btn.setEnabled(False)
        b.addWidget(self.cancel_btn)
        self.go_btn = self._button("btn.go", None, self.start, None, "Primary")
        self.go_btn.setToolTip("Ctrl+Enter")
        b.addWidget(self.go_btn)
        return bot

    def _card(self, key: str):
        frame = QFrame()
        frame.setObjectName("Card")
        lay = QVBoxLayout(frame)
        lay.setContentsMargins(18, 14, 18, 12)
        lay.setSpacing(10)
        head = QHBoxLayout()
        head.setSpacing(6)
        head.addWidget(self._caption(key))
        head.addStretch(1)
        lay.addLayout(head)
        return frame, lay, head

    # --------------------------------------------------- language & theme
    def retranslate(self):
        self.setWindowTitle(APP_NAME)
        for widget, setter, key, upper in self._texts:
            text = self.t(key)
            getattr(widget, setter)(text.upper() if upper else text)
        for i in range(self.lang_box.count()):
            self.lang_box.setItemText(i, self.t(f"lang.{self.lang_box.itemData(i)}"))
        self.intensity_lbl.setText(self.t(f"int.{self.intensity.value()}"))
        self.retranslate_window_buttons()
        self._fill_models()
        if self._status_key:
            key, a, kw = self._status_key
            self.message.setText(self.t(key, *a, **kw))
        self.update_stats()

    def _ui_lang_changed(self, code: str):
        self.ui_lang = code
        self.settings.setValue("ui_lang", code)
        self.lang_btns[code].setChecked(True)
        if not self._busy:  # a finished message would keep words of the old language
            self._clear_message()
        self.retranslate()

    def apply_theme(self):
        app = QApplication.instance()
        AUX_DIR.mkdir(parents=True, exist_ok=True)
        app.setPalette(palette(self.theme))
        app.setStyleSheet(full_stylesheet(self.theme, AUX_DIR))
        self.output.set_colors(self.tk["changed"], self.tk["chosen"])
        self.intensity.set_theme(self.tk)
        self._style_icons()

    def _style_icons(self):
        for code, b in self.style_btns.items():
            b.setIcon(icon(code, self.tk["accent_light"] if b.isChecked() else self.tk["muted"], 20))

    def _highlight_toggled(self, on: bool):
        self.output.set_highlight(on)
        self.hl_btn.setIcon(icon("highlight", self.tk["accent_light"] if on else self.tk["muted"], 16))

    # ---------------------------------------------------------- messages
    def set_status(self, key: str, /, *a, **kw):
        """Show a message next to the progress bar. While nothing runs it disappears after a while."""
        self._status_key = (key, a, kw)
        self.message.setText(self.t(key, *a, **kw))
        error = key == "st.error"
        if self.message.property("kind") != ("error" if error else ""):
            self.message.setProperty("kind", "error" if error else "")
            self.message.style().unpolish(self.message)
            self.message.style().polish(self.message)
        if self._busy:
            self.msg_timer.stop()
        else:
            self.msg_timer.start(MESSAGE_MS * (2 if error else 1))

    def _clear_message(self):
        if not self._busy:
            self._status_key = None
            self.message.clear()

    # ---------------------------------------------------------- settings
    def _restore(self):
        geo = self.settings.value("geometry")
        if geo:
            self.restoreGeometry(geo)
        style = self.settings.value("style", "neutral")
        self.style_btns.get(style, self.style_btns["neutral"]).setChecked(True)
        val = self.settings.value("lang")
        idx = self.lang_box.findData(val) if val else -1
        if idx >= 0:
            self.lang_box.setCurrentIndex(idx)
        self.intensity.setValue(int(self.settings.value("intensity", 1)))
        self.set_engine(self.settings.value("engine", "offline"))

    def closeEvent(self, e):
        self.settings.setValue("geometry", self.saveGeometry())
        self.settings.setValue("style", self.style_code)
        self.settings.setValue("lang", self.lang_box.currentData())
        self.settings.setValue("engine", self.engine)
        self.settings.setValue("intensity", self.intensity.value())
        if self.model_box.currentData():
            self.settings.setValue("model", self.model_box.currentData())
        for w in (self.worker, self.pull_worker):
            if w and w.isRunning():
                w.cancel()
                w.wait(3000)
        super().closeEvent(e)

    def _style_toggled(self, code: str, on: bool):
        if on:
            self.style_code = code
        self._style_icons()

    def set_engine(self, code: str):
        if code not in self.engine_cards:
            code = "offline"
        self.engine = code
        for c, card in self.engine_cards.items():
            card.set_selected(c == code)
        self._model_changed()

    # ------------------------------------------------------------ models
    def refresh_models(self):
        w = CallWorker(list_models)
        w.done.connect(self._models_loaded)
        self._keep(w)
        w.start()

    def _models_loaded(self, models):
        self.models = models
        self._fill_models()

    def _fill_models(self):
        current = (self._want_model or self.model_box.currentData() or self.settings.value("model")
                   or MODEL_PRESETS[0]["name"])
        installed = set(self.models or [])
        self.model_box.blockSignals(True)
        self.model_box.clear()
        for m in MODEL_PRESETS:
            text = self.t(f"model.{m['tier']}", name=m["name"], size=m["size"])
            if self.models is not None and m["name"] not in installed:
                text += self.t("model.missing")
            self.model_box.addItem(text, m["name"])
        for name in sorted(installed - {m["name"] for m in MODEL_PRESETS}):
            self.model_box.addItem(name, name)
        for conn in keystore.load_connections():
            self.model_box.addItem(f"API · {conn.label()}", f"api:{conn.id}")
        idx = self.model_box.findData(current)
        if idx >= 0 and self._want_model == current:
            self._want_model = None
        self.model_box.setCurrentIndex(max(idx, 0))
        self.model_box.blockSignals(False)
        self._model_changed()

    def selected_model(self) -> str:
        return self.model_box.currentData() or MODEL_PRESETS[0]["name"]

    def selected_api(self):
        data = self.selected_model()
        return keystore.get_connection(data[4:]) if data.startswith("api:") else None

    def model_installed(self) -> bool:
        if self.selected_model().startswith("api:"):
            return self.selected_api() is not None
        return bool(self.models) and self.selected_model() in self.models

    def model_label(self) -> str:
        conn = self.selected_api()
        return conn.model if conn else self.selected_model()

    def ai_engine(self):
        conn = self.selected_api()
        return ApiEngine(conn) if conn else LlmEngine(self.selected_model())

    def _update_lead(self):
        conn = self.selected_api() if self.engine == "llm" else None
        if conn and not conn.is_local:
            self.lead.setText(self.t("page.lead_api", provider=conn.provider_name))
        else:
            self.lead.setText(self.t("page.lead"))

    def open_connect(self):
        dlg = ConnectDialog(self, self.t, "api" if self.models is None else "file")
        dlg.connected.connect(self._on_connected)
        dlg.removed.connect(lambda _: self._fill_models())
        dlg.exec()

    def _on_connected(self, data: str):
        self._want_model = data
        self.settings.setValue("model", data)
        self.set_engine("llm")
        if data.startswith("api:"):
            self._fill_models()
        else:
            self.refresh_models()

    def _model_changed(self):
        if not hasattr(self, "model_note"):
            return
        llm = self.engine == "llm"
        name = self.selected_model()
        conn = self.selected_api()
        self.engine_cards["llm"].desc.setText(self.t("eng.llm.d", model=self.model_label()))
        preset = next((m for m in MODEL_PRESETS if m["name"] == name), None)
        self.model_panel.setVisible(llm)
        self.dl_btn.setVisible(llm and not conn and self.models is not None and not self.model_installed())
        self._update_lead()
        if not llm:
            return
        if conn:
            self.model_note.setObjectName("Hint")
            self.model_note.setText(conn.base_url if conn.is_local
                                    else self.t("model.api_note", provider=conn.provider_name))
        elif self.models is None:
            self.model_note.setObjectName("Warn")
            self.model_note.setText(self.t("ollama.off"))
        elif preset and preset["tier"] == "powerful":
            self.model_note.setObjectName("Warn")
            self.model_note.setText(self.t("model.warn_powerful"))
        else:
            self.model_note.setObjectName("Hint")
            self.model_note.setText(self.t("model.hint_light") if preset else "")
        self.model_note.setVisible(bool(self.model_note.text()))
        self.model_note.style().unpolish(self.model_note)
        self.model_note.style().polish(self.model_note)

    def download_model(self):
        name = self.selected_model()
        if self.models is None:
            QMessageBox.warning(self, self.t("dlg.dl_title"), self.t("dlg.no_ollama"))
            return
        preset = next((m for m in MODEL_PRESETS if m["name"] == name), None)
        msg = self.t("dlg.dl_confirm", name=name, size=preset["size"] if preset else "?")
        if preset and preset["tier"] == "powerful":
            msg += self.t("dlg.dl_confirm_powerful")
        if QMessageBox.question(self, self.t("dlg.dl_title"), msg) != QMessageBox.Yes:
            return
        self.pull_worker = PullWorker(name)
        self.pull_worker.progress.connect(lambda d, tot: self._pull_progress(name, d, tot))
        self.pull_worker.done.connect(lambda: self._pull_done(name))
        self.pull_worker.failed.connect(self._on_failed)
        self.pull_worker.finished.connect(lambda: self._set_busy(False))
        self._set_busy(True)
        self.pull_worker.start()

    def _pull_progress(self, name, done, total):
        if total:
            pct = int(100 * done / total)
            self.progress.setValue(pct)
            self.percent.setText(f"{pct}%")
            self.set_status("st.downloading", name=name, done=human_size(done, self.ui_lang),
                            total=human_size(total, self.ui_lang))

    def _pull_done(self, name):
        self.progress.setValue(100)
        self.percent.setText("100%")
        self._busy = False
        self.set_status("st.download_done", name=name)
        self.refresh_models()

    def show_llm_help(self):
        box = QMessageBox(self)
        box.setWindowTitle(self.t("dlg.help_title"))
        box.setTextFormat(Qt.RichText)
        box.setText(self.t("dlg.help"))
        box.exec()

    def _keep(self, w):
        self.bg_workers.append(w)
        w.finished.connect(lambda: self.bg_workers.remove(w) if w in self.bg_workers else None)

    # ----------------------------------------------------------- history
    def show_history(self):
        items = history.load()
        menu = QMenu(self)
        if not items:
            a = QAction(self.t("hist.empty"), menu)
            a.setEnabled(False)
            menu.addAction(a)
        for item in items:
            when = datetime.fromtimestamp(item.get("time", 0)).strftime("%d.%m %H:%M")
            snippet = " ".join(item["src"].split())[:60]
            if len(item["src"]) > 60:
                snippet += "…"
            lang = (item.get("lang") or "").upper()
            a = QAction(f"{when}  ·  {lang}  ·  {snippet}", menu)
            a.triggered.connect(lambda _=False, it=item: self._load_history(it))
            menu.addAction(a)
        if items:
            menu.addSeparator()
            c = QAction(self.t("hist.clear"), menu)
            c.triggered.connect(history.clear)
            menu.addAction(c)
        menu.exec(self.hist_btn.mapToGlobal(self.hist_btn.rect().bottomLeft()))

    def _load_history(self, item: dict):
        self.input.setPlainText(item["src"])
        self.output.set_result(item["out"], [])
        self.result_lang = item.get("lang") or detect_language(item["out"])
        self.last_run = None
        self.update_stats()
        self.set_status("hist.loaded")

    # ------------------------------------------------------------- files
    def open_file(self):
        path, _ = QFileDialog.getOpenFileName(self, self.t("dlg.open"), self.settings.value("dir", ""),
                                              self.t("dlg.filter_open"))
        if path:
            self.load_file(path)

    def load_file(self, path: str):
        self.settings.setValue("dir", str(Path(path).parent))
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            text = read_file(path)
        except Exception as e:
            QApplication.restoreOverrideCursor()
            QMessageBox.warning(self, self.t("dlg.open_failed"), self._msg(str(e)))
            return
        QApplication.restoreOverrideCursor()
        self.input.setPlainText(text)
        self.set_status("st.loaded", name=Path(path).name)

    def save_output(self):
        text = self.output.toPlainText()
        if not text.strip():
            return
        start = str(Path(self.settings.value("dir", "")) / self.t("dlg.save_name"))
        path, _ = QFileDialog.getSaveFileName(self, self.t("dlg.save"), start, self.t("dlg.filter_save"))
        if not path:
            return
        try:
            save_text(path, text)
            self.set_status("st.saved", name=Path(path).name)
        except Exception as e:
            QMessageBox.warning(self, self.t("dlg.save_failed"), str(e))

    def paste_input(self):
        text = QGuiApplication.clipboard().text()
        if text:
            self.input.setPlainText(text)

    def copy_output(self):
        text = self.output.toPlainText()
        if text:
            QGuiApplication.clipboard().setText(text)
            self.set_status("st.copied")

    def _msg(self, text: str) -> str:
        return self.t(text) if is_key(text) else text

    # ------------------------------------------------------------- stats
    def update_stats(self):
        if not hasattr(self, "kpi"):
            return
        text = self.input.toPlainText()
        words = count_words(text)
        self.in_stats.setText(self.t("stats.in", w=words, c=len(text))
                              + (self.t("stats.lang", lang=self.t(f"lang.{self.current_lang(text)}"))
                                 if text.strip() else ""))
        out = self.output.toPlainText()
        n = len(self.output.changes)
        self.out_stats.setText(self.t("stats.out", w=count_words(out), c=len(out), n=n) if out.strip() else "")

        val, note = self.kpi["words"]
        val.setText(str(words) if text.strip() else "—")
        note.setText(self.t("kpi.words.d"))
        val, note = self.kpi["changed"]
        val.setText(str(n) if out.strip() else "—")
        note.setText(self.t("kpi.changed.d"))
        val, note = self.kpi["lang"]
        manual = self.lang_box.currentData() != "auto"
        val.setText(self.current_lang(text).upper() if text.strip() else "—")
        note.setText(self.t("kpi.lang.manual" if manual else "kpi.lang.auto"))
        val, note = self.kpi["time"]
        if self.last_run:
            secs = f"{self.last_run['seconds']:.1f}"
            if self.ui_lang != "en":
                secs = secs.replace(".", ",")
            val.setText(self.t("kpi.sec", s=secs))
            note.setText(self.t("st.engine_offline") if self.last_run["engine"] == "offline"
                         else self.t("st.engine_model", name=self.last_run["model"]))
        else:
            val.setText("—")
            note.setText(self.t("kpi.none"))

    def current_lang(self, text: str) -> str:
        sel = self.lang_box.currentData()
        return detect_language(text) if sel == "auto" else sel

    # ---------------------------------------------------------- humanize
    def make_engine(self):
        if self.engine == "llm":
            if not self.model_installed():
                ans = QMessageBox.question(self, self.t("dlg.llm_off_title"), self.t("dlg.llm_off"),
                                           QMessageBox.Yes | QMessageBox.Cancel)
                return OfflineEngine() if ans == QMessageBox.Yes else None
            return self.ai_engine()
        return OfflineEngine()

    def start(self):
        if (self.worker and self.worker.isRunning()) or (self.pull_worker and self.pull_worker.isRunning()):
            return
        text = self.input.toPlainText()
        if not text.strip():
            self.set_status("st.need_text")
            return
        engine = self.make_engine()
        if engine is None:
            return
        lang = self.current_lang(text)
        self.result_lang = lang
        self._run(engine, text, lang, self.style_code, self._show_result)

    def _run(self, engine, text, lang, style, on_done):
        self.worker = HumanizeWorker(engine, text, lang, style, self.intensity.value())
        self.worker.progress.connect(self._on_progress)
        self.worker.done.connect(on_done)
        self.worker.failed.connect(self._on_failed)
        self.worker.cancelled_sig.connect(self._on_cancelled)
        self.worker.finished.connect(lambda: self._set_busy(False))
        self._set_busy(True)
        self._started = time.monotonic()
        self.progress.setValue(0)
        self.percent.setText("0%")
        self.set_status("st.processing", lang=self.t(f"lang.{lang}"), style=self.t(f"style.{style}").lower())
        self.worker.start()

    def _set_busy(self, busy: bool):
        self._busy = busy
        self.go_btn.setEnabled(not busy)
        self.cancel_btn.setEnabled(busy)
        for w in (self.lang_box, self.model_box, self.intensity, self.dl_btn, self.refresh_btn, self.connect_btn,
                  *self.style_btns.values(), *self.engine_cards.values()):
            w.setEnabled(not busy)
        if not busy and self.message.text():
            self.msg_timer.start(MESSAGE_MS)

    def cancel(self):
        for w in (self.worker, self.pull_worker):
            if w and w.isRunning():
                w.cancel()
                self.set_status("st.cancelling")

    def _on_progress(self, pct: int, msg: str):
        self.progress.setValue(pct)
        self.percent.setText(f"{pct}%")
        if msg:
            self.set_status(msg)

    def _on_failed(self, msg: str):
        self.progress.setValue(0)
        self.percent.setText("0%")
        self._busy = False
        self.set_status("st.error")
        QMessageBox.warning(self, self.t("dlg.err_title"), self._msg(msg))

    def _on_cancelled(self):
        self.progress.setValue(0)
        self.percent.setText("0%")
        self._busy = False
        self.set_status("st.cancelled")

    def _show_result(self, result: HumanizeResult):
        self.output.set_result(result.text, result.changes)
        self.progress.setValue(100)
        self.percent.setText("100%")
        self.last_run = {"seconds": time.monotonic() - self._started, "engine": result.engine,
                         "model": self.model_label()}
        engine = (self.t("st.engine_offline") if result.engine == "offline"
                  else self.t("st.engine_model", name=self.model_label()))
        self._busy = False
        self.set_status("st.done", lang=self.t(f"lang.{result.lang}"), engine=engine, n=len(result.changes))
        self.update_stats()
        history.add(self.input.toPlainText(), result.text, result.lang, self.style_code,
                    "offline" if result.engine == "offline" else self.model_label())
        if result.warnings:
            QMessageBox.information(self, self.t("dlg.notes"), "\n".join(self._msg(w) for w in result.warnings))

    # ------------------------------------------------- selective rephrase
    def rephrase_selection(self, text: str, start: int, end: int):
        if self.worker and self.worker.isRunning():
            return
        engine = self.make_engine()
        if engine is None:
            return
        lang = detect_language(text) if self.lang_box.currentData() == "auto" else self.lang_box.currentData()
        if self.output.toPlainText()[start:end] != text:
            return

        def done(result: HumanizeResult):
            if self.output.toPlainText()[start:end] != text:
                self._busy = False
                self.set_status("st.text_changed")
                return
            cid = self.output.new_change_id(Change(start, end, text, [], "phrase"))
            self.output.replace_span(start, end, result.text, cid, 2)
            self.progress.setValue(100)
            self.percent.setText("100%")
            self._busy = False
            self.set_status("st.fragment_done")
            self.update_stats()

        self._run(engine, text, lang, self.style_code, done)

    # --------------------------------------------------------- word menu
    def show_word_menu(self, word: str, sentence: str, start: int, gpos, cid: int):
        lang = self.result_lang if self.output.changes else detect_language(sentence or word)
        style = self.style_code
        change = self.output.changes.get(cid) if cid >= 0 else None
        end = start + len(word)

        menu = QMenu(self)
        if change and change.original and change.original != word:
            act = QAction(self.t("menu.restore", w=change.original), menu)
            act.triggered.connect(lambda: self.output.replace_span(start, end, change.original, cid, 2))
            menu.addAction(act)
            menu.addSeparator()

        alts = list(change.alternatives) if change and change.alternatives else []
        if not alts and len(word.split()) <= 2:
            QApplication.setOverrideCursor(Qt.WaitCursor)
            try:
                alts = offline_alternatives(word, lang, style, sentence)
            finally:
                QApplication.restoreOverrideCursor()
        alts = [a for a in alts if a.lower() != word.lower()]
        if change and change.original:
            alts = [a for a in alts if a.lower() != change.original.lower()]

        title = QAction(self.t("menu.syn_for", w=word), menu)
        title.setEnabled(False)
        menu.addAction(title)
        if alts:
            for alt in alts[:10]:
                a = QAction(alt, menu)
                a.triggered.connect(lambda _=False, alt=alt: self._apply_alt(start, end, word, alt, cid, alts))
                menu.addAction(a)
        else:
            none = QAction(self.t("menu.none"), menu)
            none.setEnabled(False)
            menu.addAction(none)

        if self.model_installed():
            menu.addSeparator()
            ai = QAction(self.t("menu.ai"), menu)
            ai.triggered.connect(lambda: self._ai_synonyms(word, sentence, start, gpos, cid, lang))
            menu.addAction(ai)

        if cid >= 0:
            menu.addSeparator()
            keep = QAction(self.t("menu.keep"), menu)
            keep.triggered.connect(lambda: self._unmark(start, end, cid))
            menu.addAction(keep)

        menu.addSeparator()
        std = self.output.standard_actions_menu()
        std.setTitle(self.t("menu.edit"))
        menu.addMenu(std)
        menu.exec(gpos)

    def _apply_alt(self, start, end, word, alt, cid, alts):
        if cid < 0:
            cid = self.output.new_change_id(Change(start, end, word, alts, "word"))
        self.output.replace_span(start, end, alt, cid, 2)
        self.update_stats()

    def _unmark(self, start, end, cid):
        self.output.clear_span_format(start, end)
        self.output.changes.pop(cid, None)
        self.update_stats()

    def _ai_synonyms(self, word, sentence, start, gpos, cid, lang):
        engine = self.ai_engine()
        self.set_status("st.ai_syn", word=word)
        QApplication.setOverrideCursor(Qt.BusyCursor)
        w = CallWorker(engine.suggest, word, sentence, lang)

        def done(words):
            QApplication.restoreOverrideCursor()
            self._clear_message()
            if self.output.toPlainText()[start:start + len(word)] != word:
                return
            menu = QMenu(self)
            t = QAction(self.t("menu.ai_title", w=word), menu)
            t.setEnabled(False)
            menu.addAction(t)
            if not words:
                n = QAction(self.t("menu.nothing"), menu)
                n.setEnabled(False)
                menu.addAction(n)
            for alt in words:
                a = QAction(alt, menu)
                a.triggered.connect(lambda _=False, alt=alt: self._apply_alt(start, start + len(word), word, alt, cid,
                                                                             words))
                menu.addAction(a)
            menu.exec(gpos)

        def failed(msg):
            QApplication.restoreOverrideCursor()
            self._on_failed(msg)

        w.done.connect(done)
        w.failed.connect(failed)
        self._keep(w)
        w.start()


def run():
    QApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
    app = QApplication(sys.argv)
    app.setStyle("Fusion")   # consistent drawing: the style sheet applies fully, drop-down lists stay readable
    app.setApplicationName(APP_NAME)
    app.setWindowIcon(app_icon())
    win = MainWindow()
    win.show()
    warm = CallWorker(_warm_up)   # load dictionaries in the background so the first run is fast
    win._keep(warm)
    warm.start()
    return app.exec()


def _warm_up():
    from humanizer.morph import get_morph
    from humanizer.synonyms import load_thesaurus

    for lang in ("uk", "ru", "en"):
        get_morph(lang)
        load_thesaurus(lang)
