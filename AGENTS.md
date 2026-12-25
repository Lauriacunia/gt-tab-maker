# AGENTS.md

Guidance for AI agents (Claude Code and others) working in this repository.

## Project overview

**gt-tab-maker** produces guitar tablatures that are easy to read, written in a
single, well-defined output format (the *target format*).

Tabs are generated from these sources:

1. **Existing tabs in other formats**: plain-text ASCII tabs, Guitar Pro files,
   tabs copied from websites, chord sheets, and similar.
2. **Audio files** (e.g. `.mp3`, `.wav`, `.flac`).
3. **YouTube videos**, given by URL.

Every source gets converted into the same target format.

## Target tab format

The full spec is in **[docs/tab-format.md](docs/tab-format.md)**. In short:

- Agents write a plain-text **song source file** (`*.song.txt`), and the
  renderer `tools/render_tab_pdf.py` turns it into the **PDF**.
- The PDF contains, in order:
  1. The title and artist.
  2. The tab, with ASCII six-line staffs, chords above, and a lyric cue line
     below the sung passages.
  3. The complete lyrics. When the original is not in Spanish, they are in two
     columns: the original on the left, the Spanish translation on the right.
- The PDF is black and white and compact, to keep the number of printed pages
  low.

## Lyrics policy

Lyrics come only from material the user supplies:

- the lyric text visible in their tab;
- lyrics they paste in the conversation;
- a `songs/<slug>/lyrics.txt` file they save.

Agents never write lyrics from memory and never copy them from the web. When the
full lyrics are missing, an agent may search the web for a link to them, give
the link to the user, and ask the user to paste them in. The Spanish translation
is made from the supplied lyrics.

## Agents

| Agent | File | Input | Output |
|-------|------|-------|--------|
| `tab-from-document` | [.claude/agents/tab-from-document.md](.claude/agents/tab-from-document.md) | Tab PDF or screenshots | `songs/<slug>/<slug>.song.txt` + `.pdf` |

Planned: agents for audio files and YouTube videos.

## Setup and commands

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python tools/render_tab_pdf.py songs/<slug>/<slug>.song.txt   # -> songs/<slug>/<slug>.pdf
```

The PDF tools `pdftotext` and `pdftoppm` (poppler-utils) are used to read input
PDFs and to check output visually.

## Conventions

- **Language**: all code, comments, documentation, commit messages and file names
  are written in **English**, even when the conversation with the user is in
  another language.
- Keep the target format specification as the single source of truth. Every
  converter must produce output that conforms to it.
- Prefer small, focused modules: one converter per input source.

## Repository layout

The project is just starting. Keep this section updated as the structure grows.

```
.
├── AGENTS.md                 # This file: agent guidance
├── CLAUDE.md                 # Claude Code entry point (imports AGENTS.md)
├── .claude/
│   ├── settings.json         # Claude Code project settings
│   └── agents/               # Subagent definitions
├── docs/tab-format.md        # Output format spec (source of truth)
├── tools/render_tab_pdf.py   # *.song.txt -> PDF renderer
├── examples/sample-song/     # Original sample song for testing the renderer
├── songs/<slug>/             # All outputs, committed to the repo
│   ├── source/               #   copies of the input files (git-ignored, local only)
│   ├── <slug>.song.txt       #   transcription (editable)
│   └── <slug>.pdf            #   print-ready PDF
└── requirements.txt
```

All generated outputs live in `songs/` and are committed to the repository.
Exception: `songs/*/source/` holds the original third-party material. It is
git-ignored and must never be committed.
