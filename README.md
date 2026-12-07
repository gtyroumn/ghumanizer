<p align="center">
  <img src="docs/logo.png" width="96" alt="GHumanizer logo">
</p>

<h1 align="center">GHumanizer</h1>

<p align="center">
  A desktop application for paraphrasing text in Ukrainian, Russian and English.<br>
  It runs offline by default, with optional local or cloud language models.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/platform-Windows%2010%20%7C%2011-5D45A3" alt="Platform">
  <img src="https://img.shields.io/badge/python-3.11%2B-5D45A3" alt="Python">
  <img src="https://img.shields.io/badge/UI-PySide6%20(Qt%206)-5D45A3" alt="UI">
  <img src="https://img.shields.io/badge/languages-UK%20%7C%20RU%20%7C%20EN-5D45A3" alt="Languages">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-GPL--3.0-5D45A3" alt="License: GPL-3.0"></a>
</p>

<p align="center">
  <a href="https://github.com/gtyroumn/ghumanizer/releases/latest/download/GHumanizer-Setup.exe"><img src="https://img.shields.io/badge/Download-GHumanizer--Setup.exe-7653D6?style=for-the-badge&logo=windows&logoColor=white" alt="Download GHumanizer-Setup.exe"></a>
</p>

<p align="center">
  <img src="screenshots/app.png" width="860" alt="Main window">
</p>

## Overview

GHumanizer rewrites a text in the same language and keeps its meaning, while changing the wording and style.
It accepts typed or pasted text and `.pdf`, `.docx` and `.txt` files. The result is shown next to the source,
and every changed fragment can be reviewed and adjusted by hand.

The default mode needs no internet connection, account or API key. A local AI model (through
[Ollama](https://ollama.com)) or a cloud API can be connected for full sentence-level rewriting.

## Features

| Area | Details |
|---|---|
| Languages | Ukrainian, Russian, English. The language is detected automatically or set by hand. |
| Language purity | The output contains no words from another language. Every replacement is checked, and names or terms already present in the source are kept. |
| Styles | Academic, Official, Neutral, Colloquial. |
| Intensity | Light, medium or strong changes (step slider). |
| Review | Changed words are highlighted. Click a word to pick another synonym, already in the correct case, number and tense, or to restore the original. |
| Partial rewriting | Right-click a word for synonyms; select a fragment and choose *Rephrase selection* to rewrite only that part. |
| Input and output | Keyboard, clipboard, drag-and-drop, `.pdf` / `.docx` / `.txt`. Save as `.docx` or `.txt`, or copy to the clipboard. |
| Progress | Percentage and progress bar; long runs can be cancelled. |
| Statistics | Word count, changed fragments, detected language, processing time. |
| History | The last 30 results are stored locally and can be reopened or cleared. |
| Interface | Russian (default), Ukrainian, English, switchable at any time. |

<p align="center">
  <img src="screenshots/app_en.png" width="860" alt="English interface, academic style">
</p>

## Engines

| Engine | How it works | Requirements | Data leaves the computer |
|---|---|---|---|
| **Built-in** | Thesauri, morphological inflection, word frequency ranking and style rules | None | No |
| **Ollama** (default AI engine) | A local language model rewrites each sentence in the selected style | [Ollama](https://ollama.com/download) and a model (`gemma3:4b`, about 3.3 GB) | No |
| **Own model file** | Any `.gguf` model imported into Ollama from the app | Ollama | No |
| **Cloud API** | Claude (Anthropic), OpenAI, DeepSeek, Google Gemini, OpenRouter or any OpenAI-compatible endpoint | An API key from the provider | Yes, to the chosen provider |

### Built-in engine

- Thesauri for all three languages (LibreOffice dictionaries: Derkach / Karavansky for Ukrainian,
  AOT and Abramov for Russian, WordNet for English), plus curated synonym groups in `data/extra_synonyms.json`.
- Morphology: `pymorphy3` for Ukrainian and Russian, `lemminflect` for English. A synonym is inflected to match
  the original word. It is skipped when the grammatical form is ambiguous or agreement would break.
- `wordfreq` ranking, so the more common words are preferred.
- Style rules: connectors, typical machine-sounding phrases, English contractions, splitting of overlong sentences.

### AI models

Ollama is the default AI back end. The model list offers:

- **Standard:** `gemma3:4b` (about 3.3 GB). Runs on most computers with 8 GB of RAM or more.
- **Powerful:** `gemma3:12b` (about 8 GB). More accurate; needs 16 GB of RAM or more, preferably a dedicated GPU.

Models can be downloaded from inside the app. If a model's output contains words from another language,
the app asks the model to correct it. If that fails, the built-in engine processes that fragment.

### Own model or API

The **Own model or API** button below the model list opens the connection dialog.

<p align="center">
  <img src="screenshots/connect_file.png" width="420" alt="Import a GGUF model">
  &nbsp;
  <img src="screenshots/connect_api.png" width="420" alt="Connect a cloud API">
</p>

- **Model file:** select a `.gguf` file. The app registers it in Ollama (`ollama create`) and adds it to the model list.
  Instruct and chat variants of models give the best results.
- **Cloud API:** choose a provider, enter an API key, then load the provider's model list or type a model name.
  The **Test** button sends a minimal request. Claude is accessed through the official
  [Anthropic Python SDK](https://github.com/anthropics/anthropic-sdk-python); the other providers use the
  OpenAI-compatible Chat Completions API. A custom base URL also works with local servers such as LM Studio or llama.cpp.
- API keys are encrypted with Windows DPAPI and can only be decrypted by the current Windows user account.
  Saved connections appear in the model list and can be removed from the same dialog.
- When a cloud model is selected, the interface states that the text is sent to that provider.
  Usage is billed by the provider.

## Installation

Download [`GHumanizer-Setup.exe`](https://github.com/gtyroumn/ghumanizer/releases/latest/download/GHumanizer-Setup.exe) from the [latest release](https://github.com/gtyroumn/ghumanizer/releases/latest) and run it. Windows SmartScreen may show a warning because the installer is not code-signed: choose *More info → Run anyway*. Administrator rights are not required.

<p align="center">
  <img src="screenshots/setup_1_welcome.png" width="420" alt="Installer: welcome">
  &nbsp;
  <img src="screenshots/setup_2_model.png" width="420" alt="Installer: model choice">
</p>

The installer:

1. lets you choose the installer language (RU / UA / EN);
2. asks for an installation folder;
3. offers a model: standard, powerful or none;
4. installs the application and Start menu and desktop shortcuts and, if a model was chosen, Ollama and the model.

Silent installation:

```powershell
GHumanizer-Setup.exe /S /D=C:\Apps\GHumanizer /MODEL=light /NODESKTOP
```

`/MODEL` accepts `light`, `powerful` or `none`; `/D` and `/NODESKTOP` are optional.

**Uninstalling:** *Settings → Apps → GHumanizer → Uninstall*. This removes the application, shortcuts, settings,
saved API connections and history. Ollama models are kept; remove them with `ollama rm <model>`.

## Running from source

Requirements: Windows 10 or 11, Python 3.11 or newer.

```powershell
python -m pip install -r requirements.txt
python main.py
```

## Building

```powershell
python -m pip install -r requirements.txt pyinstaller
python build.py
```

| Command | Output |
|---|---|
| `python build.py` | `dist/GHumanizer-Setup.exe` (application, self-test, installer) |
| `python build.py --app` | Application folder only |
| `python build.py --installer-only` | Installer from an existing application build |

The build runs a self-test of the packaged application (engine, dictionaries, file readers, API client)
before the installer is created.

## Project structure

```
main.py                   entry point
build.py                  builds the application and the installer
humanizer/
  engine_offline.py       built-in engine
  engine_llm.py           Ollama engine, prompts, model download and GGUF import
  engine_api.py           cloud API engine (Anthropic SDK, OpenAI-compatible)
  synonyms.py             thesaurus lookup, inflection, ranking
  morph.py                morphology for UK / RU / EN
  purity.py               language purity checks
  styles.py               style rules and phrase lists
  files.py                PDF / DOCX / TXT input and output
ui/
  app.py                  main window
  connect_dialog.py       own model / API dialog
  keystore.py             DPAPI-encrypted API key storage
  theme.py                design tokens, icons, logo
  i18n.py                 interface translations
  history.py              local result history
  uninstall.py            uninstaller and build self-test
installer/setup_app.py    setup wizard
data/                     compiled thesauri, curated synonyms, licenses
tools/                    scripts that rebuild the thesauri from source dictionaries
```

## Third-party data

| Component | Source | License |
|---|---|---|
| Ukrainian thesaurus | LibreOffice dictionaries (A. Rysin; based on Derkach, Karavansky) | GPL / LGPL / MPL |
| Russian thesaurus | LibreOffice dictionaries (AOT; Abramov) | LGPL |
| English thesaurus | LibreOffice dictionaries, generated from WordNet 3.0 | WordNet License |

Full notices are in [`data/licenses`](data/licenses).

## License

GHumanizer is free software, distributed under the [GNU General Public License v3.0](LICENSE).
You may use, study, modify and redistribute it; modified versions must be distributed under the same license.
