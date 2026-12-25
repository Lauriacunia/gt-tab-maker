<div align="center">

# 🎸 gt-tab-maker

**Turn messy guitar tabs into clean, print-ready sheets, with AI agents doing the work.**

[![Built with Claude Code](https://img.shields.io/badge/built%20with-Claude%20Code-d97757?logo=anthropic&logoColor=white)](https://claude.com/claude-code)
[![Python](https://img.shields.io/badge/python-3.9%2B-3776ab?logo=python&logoColor=white)](https://www.python.org/)
[![PDF: ReportLab](https://img.shields.io/badge/PDF-ReportLab-333333)](https://www.reportlab.com/)
[![Output: B&W A4](https://img.shields.io/badge/output-B%26W%20%C2%B7%20A4-black)](docs/tab-format.md)

</div>

---

Guitar tabs on the internet come in every shape: blurry screenshots, PDFs with a
broken layout, inconsistent string names, chords that drift away from their notes.
**gt-tab-maker** turns them into **one consistent, easy-to-read format** and
produces a compact black-and-white PDF that is ready to print and put on a music
stand.

The work is done by **AI agents**. You give them screenshots or a PDF and they
read the tab, transcribe it note by note, lay it out and check the result by eye
against the source. You get the finished PDF.

<div align="center">
  <img src="docs/images/sample-preview.png" alt="Sample output: title, tab with chords and lyric cues, and bilingual lyrics" width="720">
  <br>
  <sub><i>Sample output, rendered from <a href="examples/sample-song/sample-song.song.txt">examples/sample-song</a>.</i></sub>
</div>

## ✨ What you get

- **One readable format.** Six-line ASCII staffs, with string names normalized
  to `e B G D A E` and chords in bold above the exact notes they belong to.
- **Lyric cues under the tab.** Sung passages have the words aligned under the
  notes, so you always know which part of the song you are in.
- **Bilingual lyrics.** When the song is not in Spanish, the full lyrics come at
  the end in two columns: the original on the left, a Spanish translation on the
  right.
- **Made for printing.** Black and white, small margins and auto-fitted
  monospaced type. Tab blocks never split across pages, so you print fewer
  sheets.
- **Editable source.** Every song is also saved as a plain-text `*.song.txt`
  file. Fix a note by hand, re-render, and you are done.

## 🤖 AI agents

This project is designed **agent-first**. The repository describes its own
conventions for AI coding agents ([`AGENTS.md`](AGENTS.md)), and the work is done
by specialized subagents defined in [`.claude/agents/`](.claude/agents/). Each
subagent has a single job, a clear procedure and a defined set of tools.

| Agent | Input | What it does | Status |
|-------|-------|--------------|--------|
| [`tab-from-document`](.claude/agents/tab-from-document.md) | Screenshots or a PDF | Reads, transcribes, renders, checks the output by eye and reports | ✅ Available |
| `tab-from-audio` | `.mp3`, `.wav`, `.flac` | Transcribes a tab from a recording | 🧭 Planned |
| `tab-from-youtube` | YouTube URL | Transcribes a tab from a video | 🧭 Planned |

### How an agent works

```mermaid
flowchart LR
    A[📷 Screenshots / PDF] --> B[🤖 Agent reads the source]
    B --> C[📝 Transcribes to<br/>*.song.txt]
    C --> D[⚙️ Deterministic renderer<br/>tools/render_tab_pdf.py]
    D --> E[📄 PDF]
    E --> F{👀 Agent checks the<br/>render by eye}
    F -- issue found --> C
    F -- looks right --> G[✅ Report:<br/>pages, assumptions, uncertain spots]
```

The design separates the two kinds of work:

- **The AI handles perception and judgment.** It reads noisy images, works out
  the song's structure, aligns lyric cues and translates.
- **The code handles layout.** A plain Python renderer turns the text file into
  the PDF, so the same input always gives the same output.

Because the agent renders the PDF, opens it and compares it with the source
before it reports back, you don't get a transcription that is quietly wrong.
Anything it can't read is marked `?` and listed in its report. It never fills in
notes by guessing.

## 🚀 Getting started

### Prerequisites

- [Claude Code](https://claude.com/claude-code), to run the agents
- Python 3.9+
- `poppler-utils`, which provides `pdftotext` and `pdftoppm` for reading input
  PDFs and checking the output

### Setup

```bash
git clone https://github.com/Lauriacunia/gt-tab-maker.git
cd gt-tab-maker
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

### Make a tab

Open the project in Claude Code and ask the agent, attaching your screenshots or
PDF:

```text
@agent-tab-from-document transcribe this tab: "Song Title" by Artist
```

To include the full lyrics, paste them in the same message or save them to
`songs/<slug>/lyrics.txt`. The agent adds the Spanish translation.

The result is written to `songs/<artist>-<title>/`.

### Render by hand

Edited a `.song.txt` yourself? Re-render it directly:

```bash
.venv/bin/python tools/render_tab_pdf.py songs/<slug>/<slug>.song.txt
```

Options: `--paper letter`, `--margin-mm`, `--max-tab-size`, `--min-tab-size`
and `--lyrics-size`.

## 📐 The format

Songs are stored as plain text that both people and agents can read and edit:

```text
title: Morning Coffee
artist: gt-tab-maker
tuning: Standard (EADGBe)

=== TAB ===
[Verse 1]

   C               Am              F         G
e|---0-0-0-------0-0-0-------1-1-1-----3-3-3----|
B|---1-1-1-------1-1-1-------1-1-1-----0-0-0----|
G|---0-0-0-------2-2-2-------2-2-2-----0-0-0----|
D|---2-----------2-----------3---------0--------|
A|-3-----------0--------------------------------|
E|-------------------------1---------3----------|
   Sunlight on the table,    steam is in the air

=== LYRICS ===
[Verse 1] || [Estrofa 1]
Sunlight on the table, steam is in the air || Luz de sol en la mesa, vapor en el aire
```

The full specification is in [`docs/tab-format.md`](docs/tab-format.md). It is
the single source of truth that every agent and converter follows.

## 🗂️ Project structure

```
.
├── AGENTS.md                 # Conventions for AI agents working in this repo
├── CLAUDE.md                 # Claude Code entry point (imports AGENTS.md)
├── .claude/agents/           # Subagent definitions
├── docs/tab-format.md        # Format specification
├── tools/render_tab_pdf.py   # *.song.txt → PDF renderer
├── examples/sample-song/     # Original sample song
└── songs/<artist>-<title>/   # Generated tabs (.song.txt + .pdf)
```

## ⚖️ Respecting copyright

- **No third-party sources are published.** The original screenshots and PDFs an
  agent works from stay on your machine, in `songs/*/source/`, which git
  ignores.
- **Lyrics come from you.** Agents never write lyrics from memory and never copy
  them from the web. The full lyrics are included only when you supply them.

## 🧭 Roadmap

- [x] Tab from screenshots and PDFs
- [x] Bilingual lyrics (original + Spanish)
- [ ] Tab from audio files
- [ ] Tab from YouTube videos
- [ ] Two-column tab layout for narrow blocks, to save even more paper
- [ ] Guitar Pro import

---

<div align="center">
<sub>Built with 🎸 and 🤖. Developed together with <a href="https://claude.com/claude-code">Claude Code</a>.</sub>
</div>
