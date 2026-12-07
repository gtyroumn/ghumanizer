"""Interface translations: Russian (default), English, Ukrainian.

Engines report progress with keys such as "msg.llm_chunk|2|5"; tr() turns them into text.
"""
from __future__ import annotations

UI_LANGS = {"ru": "Русский", "en": "English", "uk": "Українська"}
DEFAULT_LANG = "ru"

_T: dict[str, dict[str, str]] = {
    # ------------------------------------------------------------- general
    "app.subtitle": {
        "ru": "Перефразирование и гуманизация текста · украинский · русский · английский · работает офлайн",
        "en": "Paraphrasing and humanizing text · Ukrainian · Russian · English · works offline",
        "uk": "Перефразування та гуманізація тексту · українська · російська · англійська · працює офлайн",
    },
    "lbl.ui_lang": {"ru": "Язык интерфейса", "en": "Interface", "uk": "Мова інтерфейсу"},

    # ------------------------------------------------------------ settings
    "lbl.lang_text": {"ru": "Язык текста", "en": "Text language", "uk": "Мова тексту"},
    "lang.auto": {"ru": "Автоопределение", "en": "Auto-detect", "uk": "Автовизначення"},
    "lang.uk": {"ru": "Украинский", "en": "Ukrainian", "uk": "Українська"},
    "lang.ru": {"ru": "Русский", "en": "Russian", "uk": "Російська"},
    "lang.en": {"ru": "Английский", "en": "English", "uk": "Англійська"},
    "lbl.style": {"ru": "Стиль", "en": "Style", "uk": "Стиль"},
    "style.academic": {"ru": "Академический", "en": "Academic", "uk": "Академічний"},
    "style.official": {"ru": "Официально-деловой", "en": "Official and professional", "uk": "Офіційно-діловий"},
    "style.neutral": {"ru": "Нейтральный и ясный", "en": "Neutral and transparent", "uk": "Нейтральний і прозорий"},
    "style.colloquial": {"ru": "Естественный разговорный", "en": "Natural and colloquial", "uk": "Природний розмовний"},
    "lbl.intensity": {"ru": "Степень изменений", "en": "Amount of change", "uk": "Інтенсивність змін"},
    "int.0": {"ru": "Лёгкая", "en": "Light", "uk": "Легка"},
    "int.1": {"ru": "Средняя", "en": "Medium", "uk": "Середня"},
    "int.2": {"ru": "Сильная", "en": "Strong", "uk": "Сильна"},
    "lbl.engine": {"ru": "Движок", "en": "Engine", "uk": "Рушій"},
    "engine.offline": {"ru": "Встроенный (быстрый)", "en": "Built-in (fast)", "uk": "Вбудований (швидкий)"},
    "engine.llm": {"ru": "Нейросеть (лучшее качество)", "en": "AI model (best quality)",
                   "uk": "Нейромережа (найкраща якість)"},
    "lbl.model": {"ru": "Модель", "en": "Model", "uk": "Модель"},
    "model.light": {"ru": "Стандартная · {name}", "en": "Standard · {name}",
                    "uk": "Стандартна · {name}"},
    "model.powerful": {"ru": "Мощная · {name}", "en": "Powerful · {name}",
                       "uk": "Потужна · {name}"},
    "model.other": {"ru": "{name}", "en": "{name}", "uk": "{name}"},
    "model.missing": {"ru": " (не загружена)", "en": " (not downloaded)", "uk": " (не завантажена)"},
    "model.warn_powerful": {
        "ru": "Нужен мощный ПК: от 16 ГБ ОЗУ, желательно видеокарта. На слабом компьютере работает медленно.",
        "en": "Needs a powerful PC: 16 GB RAM or more, ideally a graphics card. Slow on weaker computers.",
        "uk": "Потрібен потужний ПК: від 16 ГБ ОЗП, бажано відеокарта. На слабкому комп’ютері працює повільно.",
    },
    "model.hint_light": {
        "ru": "Подходит для большинства компьютеров (от 8 ГБ ОЗУ).",
        "en": "Fits most computers (8 GB RAM or more).",
        "uk": "Підходить для більшості комп’ютерів (від 8 ГБ ОЗП).",
    },
    "btn.download": {"ru": "Скачать", "en": "Download", "uk": "Завантажити"},
    "ollama.off": {"ru": "Ollama не запущена", "en": "Ollama is not running", "uk": "Ollama не запущена"},

    # ------------------------------------------------------------- editors
    # ---- new window layout
    "cap.style": {"ru": "Стиль текста", "en": "Text style", "uk": "Стиль тексту"},
    "cap.intensity": {"ru": "Степень изменений", "en": "Amount of change", "uk": "Ступінь змін"},
    "cap.lang": {"ru": "Язык текста", "en": "Text language", "uk": "Мова тексту"},
    "cap.engine": {"ru": "Движок", "en": "Engine", "uk": "Рушій"},
    "cap.model": {"ru": "Модель", "en": "Model", "uk": "Модель"},
    "eng.offline.t": {"ru": "Встроенный", "en": "Built-in", "uk": "Вбудований"},
    "eng.offline.d": {"ru": "Мгновенно, работает на любом ПК", "en": "Instant, works on any PC",
                      "uk": "Миттєво, працює на будь-якому ПК"},
    "eng.llm.t": {"ru": "Нейросеть", "en": "AI model", "uk": "Нейромережа"},
    "eng.llm.d": {"ru": "Лучшее качество · {model}", "en": "Best quality · {model}", "uk": "Найкраща якість · {model}"},
    "page.title": {"ru": "Перефразирование", "en": "Rephrasing", "uk": "Перефразування"},
    "page.lead": {"ru": "Текст обрабатывается на этом компьютере и никуда не отправляется.",
                  "en": "The text is processed on this computer and is never sent anywhere.",
                  "uk": "Текст обробляється на цьому комп’ютері й нікуди не надсилається."},
    "kpi.words": {"ru": "Слов", "en": "Words", "uk": "Слів"},
    "kpi.words.d": {"ru": "в исходном тексте", "en": "in the source text", "uk": "у вхідному тексті"},
    "kpi.changed": {"ru": "Изменено", "en": "Changed", "uk": "Змінено"},
    "kpi.changed.d": {"ru": "фрагментов", "en": "fragments", "uk": "фрагментів"},
    "kpi.lang": {"ru": "Язык", "en": "Language", "uk": "Мова"},
    "kpi.lang.auto": {"ru": "определён автоматически", "en": "detected automatically", "uk": "визначено автоматично"},
    "kpi.lang.manual": {"ru": "выбран вручную", "en": "chosen manually", "uk": "обрано вручну"},
    "kpi.time": {"ru": "Время", "en": "Time", "uk": "Час"},
    "kpi.sec": {"ru": "{s} с", "en": "{s} s", "uk": "{s} с"},
    "kpi.none": {"ru": "ещё не запускалось", "en": "not run yet", "uk": "ще не запускалося"},
    "btn.history": {"ru": "История", "en": "History", "uk": "Історія"},
    "hist.empty": {"ru": "История пуста", "en": "No history yet", "uk": "Історія порожня"},
    "hist.clear": {"ru": "Очистить историю", "en": "Clear history", "uk": "Очистити історію"},
    "hist.loaded": {"ru": "Загружено из истории", "en": "Loaded from history", "uk": "Завантажено з історії"},
    "win.min": {"ru": "Свернуть", "en": "Minimize", "uk": "Згорнути"},
    "win.max": {"ru": "Развернуть", "en": "Maximize", "uk": "Розгорнути"},
    "win.restore": {"ru": "Восстановить", "en": "Restore", "uk": "Відновити"},
    "win.close": {"ru": "Закрыть", "en": "Close", "uk": "Закрити"},
    # ---- own model / cloud API
    "btn.connect": {"ru": "Своя модель или API", "en": "Own model or API", "uk": "Своя модель або API"},
    "conn.title": {"ru": "Подключить модель", "en": "Connect a model", "uk": "Підключити модель"},
    "conn.tab.file": {"ru": "Файл модели", "en": "Model file", "uk": "Файл моделі"},
    "conn.tab.api": {"ru": "Облачный API", "en": "Cloud API", "uk": "Хмарний API"},
    "conn.file.p": {"ru": "Добавьте модель в формате GGUF со своего компьютера. Она подключится к Ollama и появится "
                          "в списке моделей. Лучше всего работают instruct- и chat-версии моделей.",
                    "en": "Add a GGUF model file from your computer. It is registered in Ollama and appears in the "
                          "model list. Instruct and chat versions of models work best.",
                    "uk": "Додайте модель у форматі GGUF зі свого комп’ютера. Вона підключиться до Ollama й з’явиться "
                          "у списку моделей. Найкраще працюють instruct- і chat-версії моделей."},
    "conn.file.path": {"ru": "Файл модели (.gguf)", "en": "Model file (.gguf)", "uk": "Файл моделі (.gguf)"},
    "conn.file.name": {"ru": "Название в списке", "en": "Name in the list", "uk": "Назва у списку"},
    "conn.file.add": {"ru": "Добавить модель", "en": "Add model", "uk": "Додати модель"},
    "conn.file.adding": {"ru": "Подключение модели… Для больших файлов это занимает несколько минут.",
                         "en": "Adding the model… Large files take a few minutes.",
                         "uk": "Підключення моделі… Для великих файлів це триває кілька хвилин."},
    "conn.file.done": {"ru": "Модель «{name}» добавлена и выбрана.", "en": "Model “{name}” added and selected.",
                       "uk": "Модель «{name}» додано й вибрано."},
    "conn.file.filter": {"ru": "Модели GGUF (*.gguf)", "en": "GGUF models (*.gguf)", "uk": "Моделі GGUF (*.gguf)"},
    "conn.api.p": {"ru": "Подключите онлайн-модель по своему API-ключу. Текст будет отправляться выбранному "
                         "провайдеру через интернет; оплата — по его тарифам.",
                   "en": "Connect an online model with your own API key. The text is sent to the chosen provider "
                         "over the internet and billed at its rates.",
                   "uk": "Підключіть онлайн-модель за своїм API-ключем. Текст надсилатиметься вибраному провайдеру "
                         "через інтернет; оплата — за його тарифами."},
    "conn.api.provider": {"ru": "Провайдер", "en": "Provider", "uk": "Провайдер"},
    "conn.api.custom": {"ru": "Другой (OpenAI-совместимый)", "en": "Other (OpenAI-compatible)",
                        "uk": "Інший (OpenAI-сумісний)"},
    "conn.api.base": {"ru": "Адрес API", "en": "API address", "uk": "Адреса API"},
    "conn.api.key": {"ru": "API-ключ", "en": "API key", "uk": "API-ключ"},
    "conn.api.key_ph": {"ru": "Вставьте ключ", "en": "Paste the key", "uk": "Вставте ключ"},
    "conn.api.model": {"ru": "Модель", "en": "Model", "uk": "Модель"},
    "conn.api.load": {"ru": "Загрузить список", "en": "Load list", "uk": "Завантажити список"},
    "conn.api.loaded": {"ru": "Доступно моделей: {n}", "en": "Models available: {n}", "uk": "Доступно моделей: {n}"},
    "conn.api.check": {"ru": "Проверить", "en": "Test", "uk": "Перевірити"},
    "conn.api.checking": {"ru": "Проверка подключения…", "en": "Testing the connection…",
                          "uk": "Перевірка підключення…"},
    "conn.api.ok": {"ru": "Подключение работает.", "en": "The connection works.", "uk": "Підключення працює."},
    "conn.api.save": {"ru": "Сохранить", "en": "Save", "uk": "Зберегти"},
    "conn.api.saved": {"ru": "Подключение сохранено и выбрано.", "en": "Connection saved and selected.",
                       "uk": "Підключення збережено й вибрано."},
    "conn.api.list": {"ru": "Подключено", "en": "Connected", "uk": "Підключено"},
    "conn.api.remove": {"ru": "Удалить", "en": "Remove", "uk": "Видалити"},
    "conn.api.store": {"ru": "Ключ хранится в зашифрованном виде (Windows DPAPI) и доступен только вашей "
                             "учётной записи Windows.",
                       "en": "The key is stored encrypted (Windows DPAPI) and only your Windows account can read it.",
                       "uk": "Ключ зберігається в зашифрованому вигляді (Windows DPAPI) і доступний лише вашому "
                             "обліковому запису Windows."},
    "conn.api.need": {"ru": "Укажите ключ, модель и адрес API.", "en": "Enter the key, the model and the API address.",
                      "uk": "Вкажіть ключ, модель та адресу API."},
    "conn.busy": {"ru": "Подождите…", "en": "Please wait…", "uk": "Зачекайте…"},
    "page.lead_api": {"ru": "Текст отправляется в {provider} через интернет.",
                      "en": "The text is sent to {provider} over the internet.",
                      "uk": "Текст надсилається до {provider} через інтернет."},
    "model.api_note": {"ru": "Через интернет · {provider}. Оплата по тарифу провайдера.",
                       "en": "Over the internet · {provider}. Billed at the provider’s rates.",
                       "uk": "Через інтернет · {provider}. Оплата за тарифом провайдера."},
    "err.api_key": {"ru": "Неверный API-ключ или у ключа нет доступа.", "en": "Invalid API key, or the key has no access.",
                    "uk": "Неправильний API-ключ або ключ не має доступу."},
    "err.api_model": {"ru": "Модель не найдена. Проверьте её название.", "en": "Model not found. Check its name.",
                      "uk": "Модель не знайдено. Перевірте її назву."},
    "err.api_limit": {"ru": "Превышен лимит запросов у провайдера. Попробуйте позже.",
                      "en": "The provider’s rate limit was reached. Try again later.",
                      "uk": "Перевищено ліміт запитів у провайдера. Спробуйте пізніше."},
    "err.api_net": {"ru": "Нет связи с сервером API. Проверьте интернет и адрес API.",
                    "en": "Cannot reach the API server. Check the internet connection and the API address.",
                    "uk": "Немає зв’язку із сервером API. Перевірте інтернет і адресу API."},
    "err.api_refusal": {"ru": "Модель отказалась обрабатывать этот текст.", "en": "The model declined to process this text.",
                        "uk": "Модель відмовилася обробляти цей текст."},
    "err.model_name": {"ru": "Название: строчные латинские буквы, цифры, «-», «_» и «.».",
                       "en": "Name: lowercase Latin letters, digits, “-”, “_” and “.”.",
                       "uk": "Назва: малі латинські літери, цифри, «-», «_» і «.»."},
    "err.model_file": {"ru": "Файл модели не найден.", "en": "Model file not found.", "uk": "Файл моделі не знайдено."},
    "card.input": {"ru": "Исходный текст", "en": "Source text", "uk": "Вхідний текст"},
    "card.output": {"ru": "Результат", "en": "Result", "uk": "Результат"},
    "btn.open": {"ru": "Открыть файл", "en": "Open file", "uk": "Відкрити файл"},
    "btn.paste": {"ru": "Вставить", "en": "Paste", "uk": "Вставити"},
    "btn.clear": {"ru": "Очистить", "en": "Clear", "uk": "Очистити"},
    "btn.highlight": {"ru": "Подсветка", "en": "Highlight", "uk": "Підсвічування"},
    "btn.to_input": {"ru": "В исходный", "en": "To source", "uk": "У вхідний"},
    "btn.copy": {"ru": "Копировать", "en": "Copy", "uk": "Копіювати"},
    "btn.save": {"ru": "Сохранить", "en": "Save", "uk": "Зберегти"},
    "tip.open": {"ru": "PDF, DOCX или TXT (Ctrl+O)", "en": "PDF, DOCX or TXT (Ctrl+O)", "uk": "PDF, DOCX або TXT (Ctrl+O)"},
    "tip.paste": {"ru": "Вставить из буфера обмена", "en": "Paste from clipboard", "uk": "Вставити з буфера обміну"},
    "tip.clear": {"ru": "Очистить поле", "en": "Clear the field", "uk": "Очистити поле"},
    "tip.highlight": {"ru": "Показать или скрыть подсветку изменённых слов", "en": "Show or hide highlighting of changed words",
                      "uk": "Показати або сховати підсвічування змінених слів"},
    "tip.to_input": {"ru": "Перенести результат в исходное поле для ещё одного прохода",
                     "en": "Move the result to the source field for another pass",
                     "uk": "Перенести результат у вхідне поле для ще одного проходу"},
    "tip.copy": {"ru": "Скопировать весь результат", "en": "Copy the whole result", "uk": "Копіювати весь результат"},
    "tip.save": {"ru": "Сохранить как DOCX или TXT (Ctrl+S)", "en": "Save as DOCX or TXT (Ctrl+S)",
                 "uk": "Зберегти як DOCX або TXT (Ctrl+S)"},
    "tip.refresh": {"ru": "Обновить список моделей", "en": "Refresh the model list", "uk": "Оновити список моделей"},
    "tip.help": {"ru": "Как работает локальная нейросеть", "en": "How the local AI model works",
                 "uk": "Як працює локальна нейромережа"},
    "ph.input": {"ru": "Вставьте текст сюда или перетащите файл .pdf, .docx или .txt",
                 "en": "Paste text here or drop a .pdf, .docx or .txt file",
                 "uk": "Вставте текст сюди або перетягніть файл .pdf, .docx чи .txt"},
    "ph.output": {
        "ru": "Здесь появится перефразированный текст.\n\nИзменённые слова подсвечены: нажмите на любое из них, чтобы выбрать "
              "другой синоним или вернуть оригинал. Правый клик по любому слову тоже предлагает синонимы. "
              "Выделите фрагмент и нажмите правую кнопку, чтобы перефразировать только его.",
        "en": "The paraphrased text will appear here.\n\nChanged words are highlighted: click one to pick another synonym "
              "or restore the original. Right-click any word for synonyms. Select a fragment and right-click to "
              "rephrase only that part.",
        "uk": "Тут з’явиться перефразований текст.\n\nЗмінені слова підсвічено: клацніть на будь-якому з них, щоб вибрати "
              "інший синонім або повернути оригінал. Правий клік на будь-якому слові теж пропонує синоніми. "
              "Виділіть фрагмент і натисніть праву кнопку, щоб перефразувати лише його.",
    },
    "btn.go": {"ru": "Перефразировать", "en": "Humanize", "uk": "Перефразувати"},
    "btn.cancel": {"ru": "Отмена", "en": "Cancel", "uk": "Скасувати"},

    # ------------------------------------------------------------- status
    "st.ready": {"ru": "Готово к работе", "en": "Ready", "uk": "Готово до роботи"},
    "st.need_text": {"ru": "Сначала вставьте текст или откройте файл", "en": "Paste text or open a file first",
                     "uk": "Спершу вставте текст або відкрийте файл"},
    "st.loaded": {"ru": "Загружено: {name}", "en": "Loaded: {name}", "uk": "Завантажено: {name}"},
    "st.saved": {"ru": "Сохранено: {name}", "en": "Saved: {name}", "uk": "Збережено: {name}"},
    "st.copied": {"ru": "Результат скопирован в буфер обмена", "en": "Result copied to the clipboard",
                  "uk": "Результат скопійовано в буфер обміну"},
    "st.processing": {"ru": "Обработка ({lang}, {style})…", "en": "Processing ({lang}, {style})…",
                      "uk": "Обробка ({lang}, {style})…"},
    "st.cancelling": {"ru": "Отмена…", "en": "Cancelling…", "uk": "Скасування…"},
    "st.cancelled": {"ru": "Отменено", "en": "Cancelled", "uk": "Скасовано"},
    "st.error": {"ru": "Ошибка", "en": "Error", "uk": "Помилка"},
    "st.done": {"ru": "Готово · {lang} · {engine} · изменённых фрагментов: {n}",
                "en": "Done · {lang} · {engine} · changed fragments: {n}",
                "uk": "Готово · {lang} · {engine} · змінених фрагментів: {n}"},
    "st.engine_offline": {"ru": "встроенный движок", "en": "built-in engine", "uk": "вбудований рушій"},
    "st.engine_model": {"ru": "модель {name}", "en": "model {name}", "uk": "модель {name}"},
    "st.fragment_done": {"ru": "Фрагмент перефразирован (нажмите на него, чтобы вернуть оригинал)",
                         "en": "Fragment rephrased (click it to restore the original)",
                         "uk": "Фрагмент перефразовано (клацніть на ньому, щоб повернути оригінал)"},
    "st.text_changed": {"ru": "Текст изменился во время обработки — фрагмент не заменён",
                        "en": "The text changed during processing — fragment not replaced",
                        "uk": "Текст змінився під час обробки — фрагмент не замінено"},
    "st.ai_syn": {"ru": "Нейросеть подбирает синонимы для «{word}»…", "en": "The AI is finding synonyms for “{word}”…",
                  "uk": "Нейромережа добирає синоніми для «{word}»…"},
    "st.downloading": {"ru": "Загрузка модели {name}: {done} из {total}", "en": "Downloading {name}: {done} of {total}",
                       "uk": "Завантаження моделі {name}: {done} з {total}"},
    "st.download_done": {"ru": "Модель {name} загружена", "en": "Model {name} downloaded", "uk": "Модель {name} завантажено"},
    "stats.in": {"ru": "{w} слов · {c} символов", "en": "{w} words · {c} characters", "uk": "{w} слів · {c} символів"},
    "stats.lang": {"ru": " · язык: {lang}", "en": " · language: {lang}", "uk": " · мова: {lang}"},
    "stats.out": {"ru": "{w} слов · {c} символов · изменённых фрагментов: {n}",
                  "en": "{w} words · {c} characters · changed fragments: {n}",
                  "uk": "{w} слів · {c} символів · змінених фрагментів: {n}"},

    # ------------------------------------------------------------- dialogs
    "dlg.open": {"ru": "Открыть файл", "en": "Open file", "uk": "Відкрити файл"},
    "dlg.save": {"ru": "Сохранить результат", "en": "Save result", "uk": "Зберегти результат"},
    "dlg.save_name": {"ru": "результат.docx", "en": "result.docx", "uk": "результат.docx"},
    "dlg.filter_open": {"ru": "Документы (*.pdf *.docx *.txt *.md)", "en": "Documents (*.pdf *.docx *.txt *.md)",
                        "uk": "Документи (*.pdf *.docx *.txt *.md)"},
    "dlg.filter_save": {"ru": "Word (*.docx);;Текст (*.txt)", "en": "Word (*.docx);;Text (*.txt)",
                        "uk": "Word (*.docx);;Текст (*.txt)"},
    "dlg.open_failed": {"ru": "Не удалось открыть файл", "en": "Could not open the file", "uk": "Не вдалося відкрити файл"},
    "dlg.save_failed": {"ru": "Не удалось сохранить", "en": "Could not save", "uk": "Не вдалося зберегти"},
    "dlg.err_title": {"ru": "Ошибка обработки", "en": "Processing error", "uk": "Помилка обробки"},
    "dlg.notes": {"ru": "Замечания", "en": "Notes", "uk": "Зауваження"},
    "dlg.llm_off_title": {"ru": "Нейросеть недоступна", "en": "AI model unavailable", "uk": "Нейромережа недоступна"},
    "dlg.llm_off": {
        "ru": "Ollama не запущена или выбранная модель не загружена.\n\nИспользовать встроенный движок?",
        "en": "Ollama is not running or the selected model is not downloaded.\n\nUse the built-in engine instead?",
        "uk": "Ollama не запущена або вибрану модель не завантажено.\n\nСкористатися вбудованим рушієм?",
    },
    "dlg.dl_title": {"ru": "Загрузка модели", "en": "Download model", "uk": "Завантаження моделі"},
    "dlg.dl_confirm": {
        "ru": "Скачать модель {name} ({size})?\n\nЗагрузка выполняется один раз, затем модель работает без интернета.",
        "en": "Download model {name} ({size})?\n\nThis happens once; afterwards the model works without internet.",
        "uk": "Завантажити модель {name} ({size})?\n\nЗавантаження виконується один раз, далі модель працює без інтернету.",
    },
    "dlg.dl_confirm_powerful": {
        "ru": "\n\nВнимание: этой модели нужен мощный ПК (от 16 ГБ ОЗУ, желательно видеокарта).",
        "en": "\n\nNote: this model needs a powerful PC (16 GB RAM or more, ideally a graphics card).",
        "uk": "\n\nУвага: цій моделі потрібен потужний ПК (від 16 ГБ ОЗП, бажано відеокарта).",
    },
    "dlg.no_ollama": {
        "ru": "Ollama не найдена. Установите её заново через установщик GHumanizer или с сайта ollama.com.",
        "en": "Ollama was not found. Reinstall it with the GHumanizer setup or from ollama.com.",
        "uk": "Ollama не знайдено. Встановіть її через інсталятор GHumanizer або з сайту ollama.com.",
    },
    "dlg.help_title": {"ru": "Локальная нейросеть", "en": "Local AI model", "uk": "Локальна нейромережа"},
    "dlg.help": {
        "ru": "<b>Лучшее качество перефразирования — бесплатно и без интернета во время работы.</b><br><br>"
              "Нейросеть работает на вашем компьютере через программу Ollama: текст никуда не отправляется.<br><br>"
              "<b>Стандартная модель</b> (gemma3:4b, ≈3,3 ГБ) — для большинства компьютеров.<br>"
              "<b>Мощная модель</b> (gemma3:12b, ≈8 ГБ) — точнее, но нужен мощный ПК: от 16 ГБ ОЗУ, желательно видеокарта.<br><br>"
              "Выберите модель в списке и нажмите «Скачать», если она ещё не загружена. "
              "Без нейросети работает встроенный движок: словари синонимов, морфология и правила стиля.",
        "en": "<b>The best paraphrasing quality — free and without internet while working.</b><br><br>"
              "The model runs on your computer through Ollama: your text is never sent anywhere.<br><br>"
              "<b>Standard model</b> (gemma3:4b, ≈3.3 GB) — for most computers.<br>"
              "<b>Powerful model</b> (gemma3:12b, ≈8 GB) — more accurate, but needs a powerful PC: 16 GB RAM or more, ideally a graphics card.<br><br>"
              "Pick a model in the list and press “Download” if it is not downloaded yet. "
              "Without a model, the built-in engine works: synonym dictionaries, morphology and style rules.",
        "uk": "<b>Найкраща якість перефразування — безкоштовно і без інтернету під час роботи.</b><br><br>"
              "Нейромережа працює на вашому комп’ютері через програму Ollama: текст нікуди не надсилається.<br><br>"
              "<b>Стандартна модель</b> (gemma3:4b, ≈3,3 ГБ) — для більшості комп’ютерів.<br>"
              "<b>Потужна модель</b> (gemma3:12b, ≈8 ГБ) — точніша, але потрібен потужний ПК: від 16 ГБ ОЗП, бажано відеокарта.<br><br>"
              "Виберіть модель у списку й натисніть «Завантажити», якщо її ще не завантажено. "
              "Без нейромережі працює вбудований рушій: словники синонімів, морфологія та правила стилю.",
    },

    # ---------------------------------------------------------------- menus
    "menu.restore": {"ru": "Вернуть оригинал: «{w}»", "en": "Restore original: “{w}”", "uk": "Повернути оригінал: «{w}»"},
    "menu.syn_for": {"ru": "Синонимы для «{w}»", "en": "Synonyms for “{w}”", "uk": "Синоніми для «{w}»"},
    "menu.none": {"ru": "Синонимов в словаре не найдено", "en": "No synonyms in the dictionary",
                  "uk": "Синонімів у словнику не знайдено"},
    "menu.ai": {"ru": "Подобрать по контексту (нейросеть)…", "en": "Suggest from context (AI)…",
                "uk": "Дібрати за контекстом (нейромережа)…"},
    "menu.ai_title": {"ru": "Варианты нейросети для «{w}»", "en": "AI suggestions for “{w}”",
                      "uk": "Варіанти нейромережі для «{w}»"},
    "menu.nothing": {"ru": "Ничего не найдено", "en": "Nothing found", "uk": "Нічого не знайдено"},
    "menu.keep": {"ru": "Оставить как есть (убрать подсветку)", "en": "Keep as is (remove highlight)",
                  "uk": "Залишити як є (прибрати підсвічування)"},
    "menu.edit": {"ru": "Правка", "en": "Edit", "uk": "Редагування"},
    "menu.rephrase_sel": {"ru": "Перефразировать выделенное", "en": "Rephrase selection", "uk": "Перефразувати виділене"},

    # ------------------------------------------------------ engine messages
    "msg.analyze": {"ru": "Анализ текста…", "en": "Analyzing text…", "uk": "Аналіз тексту…"},
    "msg.paraphrase": {"ru": "Перефразирование…", "en": "Paraphrasing…", "uk": "Перефразування…"},
    "msg.loading_model": {"ru": "Загрузка модели в память…", "en": "Loading the model into memory…",
                          "uk": "Завантаження моделі в пам’ять…"},
    "msg.llm_chunk": {"ru": "Нейросеть: фрагмент {0} из {1}…", "en": "AI model: part {0} of {1}…",
                      "uk": "Нейромережа: фрагмент {0} з {1}…"},
    "warn.fallback_mixed": {"ru": "Фрагмент {0} обработан встроенным движком (модель смешала языки: {1}).",
                            "en": "Part {0} was processed by the built-in engine (the model mixed languages: {1}).",
                            "uk": "Фрагмент {0} оброблено вбудованим рушієм (модель змішала мови: {1})."},
    "warn.fallback": {"ru": "Фрагмент {0} обработан встроенным движком.", "en": "Part {0} was processed by the built-in engine.",
                      "uk": "Фрагмент {0} оброблено вбудованим рушієм."},
    "err.ollama_connect": {"ru": "Не удалось подключиться к Ollama. Убедитесь, что Ollama запущена.",
                           "en": "Could not connect to Ollama. Make sure Ollama is running.",
                           "uk": "Не вдалося підключитися до Ollama. Переконайтеся, що Ollama запущена."},
    "err.doc_old": {"ru": "Старый формат .doc не поддерживается. Сохраните файл в Word как .docx.",
                    "en": "The old .doc format is not supported. Save the file as .docx in Word.",
                    "uk": "Старий формат .doc не підтримується. Збережіть файл у Word як .docx."},
    "err.unsupported": {"ru": "Неподдерживаемый формат файла: {0}", "en": "Unsupported file format: {0}",
                        "uk": "Непідтримуваний формат файлу: {0}"},
    "err.pdf_scan": {"ru": "В PDF нет текстового слоя (вероятно, это скан). Распознайте текст (OCR) и попробуйте снова.",
                     "en": "The PDF has no text layer (probably a scan). Run OCR on it and try again.",
                     "uk": "У PDF немає текстового шару (ймовірно, це скан). Розпізнайте текст (OCR) і спробуйте знову."},

    # ------------------------------------------------------------ installer
    "inst.title": {"ru": "Установка GHumanizer", "en": "GHumanizer Setup", "uk": "Встановлення GHumanizer"},
    "inst.setup": {"ru": "Установка", "en": "Setup", "uk": "Встановлення"},
    "inst.steps": {"ru": "Шаги", "en": "Steps", "uk": "Кроки"},
    "inst.f1.c": {"ru": "Языка", "en": "Languages", "uk": "Мови"},
    "inst.f1.d": {"ru": "украинский, русский, английский", "en": "Ukrainian, Russian, English",
                  "uk": "українська, російська, англійська"},
    "inst.f2.c": {"ru": "Стиля", "en": "Styles", "uk": "Стилі"},
    "inst.f2.d": {"ru": "от академического до разговорного", "en": "from academic to colloquial",
                  "uk": "від академічного до розмовного"},
    "inst.f3.c": {"ru": "Локально", "en": "Local", "uk": "Локально"},
    "inst.f3.d": {"ru": "текст не покидает компьютер", "en": "the text never leaves this PC",
                  "uk": "текст не залишає комп’ютер"},
    "inst.step.welcome": {"ru": "Приветствие", "en": "Welcome", "uk": "Вітання"},
    "inst.step.folder": {"ru": "Папка установки", "en": "Install folder", "uk": "Папка встановлення"},
    "inst.step.model": {"ru": "Нейросеть", "en": "AI model", "uk": "Нейромережа"},
    "inst.step.install": {"ru": "Установка", "en": "Installing", "uk": "Встановлення"},
    "inst.step.done": {"ru": "Готово", "en": "Finish", "uk": "Готово"},
    "inst.welcome.h": {"ru": "Добро пожаловать в GHumanizer", "en": "Welcome to GHumanizer", "uk": "Ласкаво просимо до GHumanizer"},
    "inst.welcome.p": {
        "ru": "Программа перефразирует и «очеловечивает» тексты на украинском, русском и английском языках. "
              "Она работает на вашем компьютере, бесплатно и без облачных сервисов.\n\n"
              "Мастер установит программу, создаст ярлыки и, по желанию, загрузит локальную нейросеть "
              "для самого качественного перефразирования.",
        "en": "The app paraphrases and humanizes texts in Ukrainian, Russian and English. "
              "It runs on your computer, for free and without cloud services.\n\n"
              "This wizard installs the app, creates shortcuts and, if you like, downloads a local AI model "
              "for the best paraphrasing quality.",
        "uk": "Програма перефразовує та «олюднює» тексти українською, російською та англійською мовами. "
              "Вона працює на вашому комп’ютері, безкоштовно і без хмарних сервісів.\n\n"
              "Майстер встановить програму, створить ярлики та, за бажанням, завантажить локальну нейромережу "
              "для найякіснішого перефразування.",
    },
    "inst.folder.h": {"ru": "Куда установить программу?", "en": "Where should the app be installed?",
                      "uk": "Куди встановити програму?"},
    "inst.folder.p": {"ru": "Права администратора не нужны. Можно выбрать любую папку.",
                      "en": "No administrator rights needed. You can choose any folder.",
                      "uk": "Права адміністратора не потрібні. Можна вибрати будь-яку папку."},
    "inst.folder.browse": {"ru": "Обзор…", "en": "Browse…", "uk": "Огляд…"},
    "inst.folder.space": {"ru": "Нужно места: {need} · свободно на диске: {free}",
                          "en": "Space required: {need} · free on disk: {free}",
                          "uk": "Потрібно місця: {need} · вільно на диску: {free}"},
    "inst.folder.desktop": {"ru": "Создать ярлык на рабочем столе", "en": "Create a desktop shortcut",
                            "uk": "Створити ярлик на робочому столі"},
    "inst.folder.pick": {"ru": "Выберите папку установки", "en": "Choose the install folder", "uk": "Виберіть папку встановлення"},
    "inst.model.h": {"ru": "Какую нейросеть установить?", "en": "Which AI model to install?",
                     "uk": "Яку нейромережу встановити?"},
    "inst.model.p": {"ru": "Нейросеть работает локально через Ollama. Её можно сменить позже в самой программе.",
                     "en": "The model runs locally through Ollama. You can change it later in the app.",
                     "uk": "Нейромережа працює локально через Ollama. Її можна змінити пізніше в самій програмі."},
    "inst.model.light": {"ru": "Стандартная — gemma3:4b", "en": "Standard — gemma3:4b", "uk": "Стандартна — gemma3:4b"},
    "inst.model.light.d": {"ru": "≈3,3 ГБ · для большинства компьютеров (от 8 ГБ ОЗУ)",
                           "en": "≈3.3 GB · for most computers (8 GB RAM or more)",
                           "uk": "≈3,3 ГБ · для більшості комп’ютерів (від 8 ГБ ОЗП)"},
    "inst.model.powerful": {"ru": "Мощная — gemma3:12b", "en": "Powerful — gemma3:12b", "uk": "Потужна — gemma3:12b"},
    "inst.model.powerful.d": {"ru": "≈8 ГБ · точнее, но нужен мощный ПК: от 16 ГБ ОЗУ, желательно видеокарта",
                              "en": "≈8 GB · more accurate, but needs a powerful PC: 16 GB RAM or more, ideally a graphics card",
                              "uk": "≈8 ГБ · точніша, але потрібен потужний ПК: від 16 ГБ ОЗП, бажано відеокарта"},
    "inst.model.none": {"ru": "Без нейросети", "en": "No AI model", "uk": "Без нейромережі"},
    "inst.model.none.d": {"ru": "Только встроенный движок. Нейросеть можно скачать позже.",
                          "en": "Built-in engine only. You can download a model later.",
                          "uk": "Лише вбудований рушій. Нейромережу можна завантажити пізніше."},
    "inst.model.ram": {"ru": "В этом компьютере {ram} ГБ ОЗУ.", "en": "This computer has {ram} GB of RAM.",
                       "uk": "У цьому комп’ютері {ram} ГБ ОЗП."},
    "inst.model.ollama_ok": {"ru": "Ollama уже установлена.", "en": "Ollama is already installed.",
                             "uk": "Ollama вже встановлена."},
    "inst.model.ollama_need": {"ru": "Будет также установлена Ollama (≈2 ГБ загрузки).",
                               "en": "Ollama will also be installed (≈2 GB download).",
                               "uk": "Також буде встановлено Ollama (≈2 ГБ завантаження)."},
    "inst.install.h": {"ru": "Установка", "en": "Installing", "uk": "Встановлення"},
    "inst.install.copy": {"ru": "Копирование файлов программы…", "en": "Copying program files…",
                          "uk": "Копіювання файлів програми…"},
    "inst.install.shortcuts": {"ru": "Создание ярлыков…", "en": "Creating shortcuts…", "uk": "Створення ярликів…"},
    "inst.install.register": {"ru": "Регистрация в Windows…", "en": "Registering with Windows…", "uk": "Реєстрація у Windows…"},
    "inst.install.ollama_dl": {"ru": "Загрузка Ollama: {done} из {total}", "en": "Downloading Ollama: {done} of {total}",
                               "uk": "Завантаження Ollama: {done} з {total}"},
    "inst.install.ollama_setup": {"ru": "Установка Ollama…", "en": "Installing Ollama…", "uk": "Встановлення Ollama…"},
    "inst.install.ollama_start": {"ru": "Запуск Ollama…", "en": "Starting Ollama…", "uk": "Запуск Ollama…"},
    "inst.install.model_dl": {"ru": "Загрузка нейросети {name}: {done} из {total}",
                              "en": "Downloading model {name}: {done} of {total}",
                              "uk": "Завантаження нейромережі {name}: {done} з {total}"},
    "inst.install.model_prep": {"ru": "Подготовка нейросети {name}…", "en": "Preparing model {name}…",
                                "uk": "Підготовка нейромережі {name}…"},
    "inst.install.overall": {"ru": "Общий прогресс", "en": "Overall progress", "uk": "Загальний прогрес"},
    "inst.done.h": {"ru": "GHumanizer установлен", "en": "GHumanizer is installed", "uk": "GHumanizer встановлено"},
    "inst.done.p": {"ru": "Программа готова к работе. Ярлык есть в меню «Пуск».",
                    "en": "The app is ready. You will find it in the Start menu.",
                    "uk": "Програма готова до роботи. Ярлик є в меню «Пуск»."},
    "inst.done.model_warn": {"ru": "Нейросеть не установлена: {err}\nЕё можно скачать позже в программе.",
                             "en": "The AI model was not installed: {err}\nYou can download it later in the app.",
                             "uk": "Нейромережу не встановлено: {err}\nЇї можна завантажити пізніше в програмі."},
    "inst.done.launch": {"ru": "Запустить GHumanizer", "en": "Launch GHumanizer", "uk": "Запустити GHumanizer"},
    "inst.btn.next": {"ru": "Далее", "en": "Next", "uk": "Далі"},
    "inst.btn.back": {"ru": "Назад", "en": "Back", "uk": "Назад"},
    "inst.btn.install": {"ru": "Установить", "en": "Install", "uk": "Встановити"},
    "inst.btn.finish": {"ru": "Готово", "en": "Finish", "uk": "Готово"},
    "inst.btn.cancel": {"ru": "Отмена", "en": "Cancel", "uk": "Скасувати"},
    "inst.cancel.q": {"ru": "Прервать установку?", "en": "Cancel the installation?", "uk": "Перервати встановлення?"},
    "inst.error": {"ru": "Ошибка установки", "en": "Installation error", "uk": "Помилка встановлення"},
    "inst.uninstall.title": {"ru": "Удаление GHumanizer", "en": "Uninstall GHumanizer", "uk": "Видалення GHumanizer"},
    "inst.uninstall.q": {
        "ru": "Удалить GHumanizer с этого компьютера?\n\nOllama и загруженные нейросети останутся — их можно удалить отдельно.",
        "en": "Remove GHumanizer from this computer?\n\nOllama and downloaded models stay — you can remove them separately.",
        "uk": "Видалити GHumanizer з цього комп’ютера?\n\nOllama та завантажені нейромережі залишаться — їх можна видалити окремо.",
    },
    "inst.uninstall.done": {"ru": "GHumanizer удалён.", "en": "GHumanizer has been removed.", "uk": "GHumanizer видалено."},
}


def tr(key: str, ui_lang: str, /, *args, **kw) -> str:
    """Translate `key`. Keys may carry positional arguments: "msg.llm_chunk|2|5"."""
    if "|" in key and not args:
        key, *args = key.split("|")
    entry = _T.get(key)
    if entry is None:
        return key
    text = entry.get(ui_lang) or entry.get(DEFAULT_LANG) or key
    try:
        return text.format(*args, **kw)
    except (IndexError, KeyError):
        return text


def is_key(text: str) -> bool:
    return text.split("|", 1)[0] in _T
