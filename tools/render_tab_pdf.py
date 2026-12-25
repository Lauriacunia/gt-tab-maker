#!/usr/bin/env python3
"""Render a song source file (*.song.txt) into a compact, black-and-white PDF.

The source format is specified in docs/tab-format.md.

Usage:
    .venv/bin/python tools/render_tab_pdf.py songs/<slug>/<slug>.song.txt [-o out.pdf]
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

from reportlab.lib.pagesizes import A4, LETTER
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    KeepTogether,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)
from reportlab.platypus.flowables import Flowable

# --------------------------------------------------------------------------- #
# Fonts
# --------------------------------------------------------------------------- #

MONO_CANDIDATES = [
    Path("/usr/share/fonts/truetype/dejavu"),
    Path("/usr/share/fonts/dejavu"),
    Path("/Library/Fonts"),
    Path.home() / "Library/Fonts",
]


def register_fonts() -> dict[str, str]:
    """Register DejaVu Sans Mono if present; fall back to built-in Courier."""
    for base in MONO_CANDIDATES:
        regular = base / "DejaVuSansMono.ttf"
        if regular.exists():
            files = {
                "mono": regular,
                "mono-bold": base / "DejaVuSansMono-Bold.ttf",
                "mono-oblique": base / "DejaVuSansMono-Oblique.ttf",
            }
            names = {}
            for key, path in files.items():
                if not path.exists():
                    path = regular
                name = f"GTM-{key}"
                pdfmetrics.registerFont(TTFont(name, str(path)))
                names[key] = name
            return names
    return {"mono": "Courier", "mono-bold": "Courier-Bold", "mono-oblique": "Courier-Oblique"}


# --------------------------------------------------------------------------- #
# Parsing
# --------------------------------------------------------------------------- #

STRING_LINE = re.compile(r"^\s*[A-Ga-g][#b]?\s*[|:]")
SECTION_LINE = re.compile(r"^\s*\[[^\]]+\]\s*$")
CHORD_TOKEN = re.compile(
    r"^\(?[A-G][#b]?"
    r"(?:maj|min|m|M|dim|aug|sus|add|°|ø|\+|-)?"
    r"[0-9]*(?:(?:maj|add|sus|b|#)[0-9]+)*"
    r"(?:/[A-G][#b]?)?\)?$|^N\.?C\.?$|^[x%]\d*$"
)

META_KEYS = ("title", "artist", "album", "tuning", "capo", "key", "tempo", "source", "lang", "translation")


@dataclass
class Song:
    meta: dict[str, str] = field(default_factory=dict)
    tab_lines: list[str] = field(default_factory=list)
    lyrics_lines: list[str] = field(default_factory=list)


def parse_song(text: str) -> Song:
    song = Song()
    section = "meta"
    for raw in text.splitlines():
        line = raw.rstrip("\n").rstrip()
        marker = line.strip().upper()
        if marker == "=== TAB ===":
            section = "tab"
            continue
        if marker == "=== LYRICS ===":
            section = "lyrics"
            continue
        if section == "meta":
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            key, sep, value = line.partition(":")
            if sep and key.strip().lower() in META_KEYS:
                song.meta[key.strip().lower()] = value.strip()
            else:
                raise ValueError(f"Unexpected line in metadata header: {raw!r}")
        elif section == "tab":
            song.tab_lines.append(line.expandtabs(4))
        else:
            song.lyrics_lines.append(line)
    if "title" not in song.meta:
        raise ValueError("Missing required 'title:' in metadata header")
    return song


def is_chord_line(line: str) -> bool:
    tokens = line.split()
    return bool(tokens) and all(CHORD_TOKEN.match(t) for t in tokens)


def classify(line: str) -> str:
    if SECTION_LINE.match(line):
        return "section"
    if STRING_LINE.match(line):
        return "string"
    if is_chord_line(line):
        return "chord"
    return "lyric"


def split_blocks(lines: list[str]) -> list[list[str]]:
    """Split on blank lines; trim leading/trailing blanks."""
    blocks, current = [], []
    for line in lines:
        if line.strip():
            current.append(line)
        elif current:
            blocks.append(current)
            current = []
    if current:
        blocks.append(current)
    return blocks


# --------------------------------------------------------------------------- #
# Flowables
# --------------------------------------------------------------------------- #


class MonoBlock(Flowable):
    """A block of monospaced lines drawn verbatim (alignment preserved)."""

    def __init__(self, lines: list[str], fonts: dict[str, str], size: float, leading: float):
        super().__init__()
        self.lines = lines
        self.fonts = fonts
        self.size = size
        self.leading = leading

    def wrap(self, avail_width, avail_height):
        self.width = avail_width
        self.height = self.leading * len(self.lines)
        return self.width, self.height

    def draw(self):
        c = self.canv
        y = self.height - self.size
        for line in self.lines:
            kind = classify(line)
            if kind == "section":
                font, size = self.fonts["mono-bold"], self.size * 1.05
            elif kind == "chord":
                font, size = self.fonts["mono-bold"], self.size
            elif kind == "lyric":
                font, size = self.fonts["mono-oblique"], self.size
            else:
                font, size = self.fonts["mono"], self.size
            c.setFont(font, size)
            c.drawString(0, y, line)
            y -= self.leading


# --------------------------------------------------------------------------- #
# Layout
# --------------------------------------------------------------------------- #


def fit_font_size(lines: list[str], font: str, width: float, max_size: float, min_size: float) -> float:
    longest = max((len(l) for l in lines), default=1) or 1
    char_w = pdfmetrics.stringWidth("M", font, 10) / 10  # width per point of size
    size = width / (longest * char_w)
    return max(min_size, min(max_size, size))


def build_story(song: Song, fonts: dict[str, str], width: float, args) -> list:
    story: list = []
    title_style = ParagraphStyle("title", fontName="Helvetica-Bold", fontSize=16, leading=18)
    artist_style = ParagraphStyle("artist", fontName="Helvetica", fontSize=11, leading=13)
    meta_style = ParagraphStyle("meta", fontName="Helvetica", fontSize=8, leading=10)
    h2 = ParagraphStyle("h2", fontName="Helvetica-Bold", fontSize=11, leading=13, spaceBefore=4, spaceAfter=3)
    lyr = ParagraphStyle("lyr", fontName="Helvetica", fontSize=args.lyrics_size, leading=args.lyrics_size * 1.22)

    # Header -------------------------------------------------------------- #
    m = song.meta
    story.append(Paragraph(esc(m["title"]), title_style))
    if m.get("artist"):
        story.append(Paragraph(esc(m["artist"]), artist_style))
    extras = [f"{k.capitalize()}: {m[k]}" for k in ("tuning", "capo", "key", "tempo") if m.get(k)]
    if extras:
        story.append(Paragraph(esc("  ·  ".join(extras)), meta_style))
    story.append(Spacer(1, 3 * mm))

    # Tab ----------------------------------------------------------------- #
    tab_blocks = split_blocks(song.tab_lines)
    all_tab = [l for b in tab_blocks for l in b]
    size = fit_font_size(all_tab, fonts["mono"], width, args.max_tab_size, args.min_tab_size)
    leading = size * 1.18
    gap = size * 0.9

    pending_header: list[str] = []
    for block in tab_blocks:
        if len(block) == 1 and classify(block[0]) == "section":
            pending_header = block  # glue header to next block
            continue
        lines = pending_header + block
        pending_header = []
        story.append(KeepTogether([MonoBlock(lines, fonts, size, leading), Spacer(1, gap)]))
    if pending_header:
        story.append(MonoBlock(pending_header, fonts, size, leading))

    # Lyrics -------------------------------------------------------------- #
    lyric_blocks = split_blocks(song.lyrics_lines)
    if lyric_blocks:
        story.append(Spacer(1, 2 * mm))
        two_col = any("||" in l for b in lyric_blocks for l in b)
        heading = "Lyrics / Letra" if two_col else "Lyrics"
        rows, styles = [], [
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (-1, -1), 4 * mm if two_col else 0),
            ("TOPPADDING", (0, 0), (-1, -1), 0),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
        ]
        for bi, block in enumerate(lyric_blocks):
            for li, line in enumerate(block):
                if two_col:
                    left, _, right = line.partition("||")
                    row = [Paragraph(fmt_lyric(left), lyr), Paragraph(fmt_lyric(right), lyr)]
                else:
                    row = [Paragraph(fmt_lyric(line), lyr)]
                rows.append(row)
                if li == len(block) - 1 and bi < len(lyric_blocks) - 1:
                    styles.append(("BOTTOMPADDING", (0, len(rows) - 1), (-1, len(rows) - 1), args.lyrics_size * 0.8))
        col_widths = [width / 2, width / 2] if two_col else [width]
        if two_col:
            styles.append(("LINEAFTER", (0, 0), (0, -1), 0.3, "black"))
            styles.append(("LEFTPADDING", (1, 0), (1, -1), 4 * mm))
        table = Table(rows, colWidths=col_widths, repeatRows=0, splitByRow=1)
        table.setStyle(TableStyle(styles))
        # KeepTogether moves heading+table to a new page only if it fits there;
        # otherwise it lets the table split across pages.
        story.append(KeepTogether([Paragraph(heading, h2), table]))
    return story


def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def fmt_lyric(s: str) -> str:
    s = s.strip()
    if SECTION_LINE.match(s):
        return f"<b>{esc(s)}</b>"
    return esc(s) or "&nbsp;"


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("source", type=Path, help="Path to a *.song.txt file")
    p.add_argument("-o", "--output", type=Path, help="Output PDF (default: next to source, .pdf)")
    p.add_argument("--paper", choices=["a4", "letter"], default="a4")
    p.add_argument("--margin-mm", type=float, default=10)
    p.add_argument("--max-tab-size", type=float, default=10.0, help="Max tab font size (pt)")
    p.add_argument("--min-tab-size", type=float, default=6.5, help="Min tab font size (pt)")
    p.add_argument("--lyrics-size", type=float, default=8.5, help="Lyrics font size (pt)")
    args = p.parse_args(argv)

    song = parse_song(args.source.read_text(encoding="utf-8"))
    out = args.output or args.source.with_name(args.source.name.replace(".song.txt", "") + ".pdf")
    fonts = register_fonts()

    pagesize = A4 if args.paper == "a4" else LETTER
    margin = args.margin_mm * mm
    title = song.meta["title"]
    footer = f"{title}" + (f" — {song.meta['artist']}" if song.meta.get("artist") else "")

    def on_page(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 7)
        canvas.drawRightString(pagesize[0] - margin, margin / 2, f"{footer}  ·  {doc.page}")
        canvas.restoreState()

    doc = SimpleDocTemplate(
        str(out),
        pagesize=pagesize,
        leftMargin=margin,
        rightMargin=margin,
        topMargin=margin,
        bottomMargin=margin,
        title=title,
        author=song.meta.get("artist", ""),
    )
    story = build_story(song, fonts, doc.width, args)
    doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
    print(f"Wrote {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
