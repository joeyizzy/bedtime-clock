"""Lay out a quote on a canvas with Pillow. Display-agnostic: returns a PIL image."""

import os
from functools import lru_cache

from PIL import Image, ImageDraw, ImageFont

# First file that exists wins. EB Garamond comes from the fonts-ebgaramond
# package that install.sh adds; the rest are fallbacks found on most systems.
FONT_CANDIDATES = {
    "regular": [
        "/usr/share/fonts/opentype/ebgaramond/EBGaramond12-Regular.otf",
        "/usr/share/fonts/opentype/ebgaramond/EBGaramond-Regular.otf",
        "/usr/share/fonts/truetype/ebgaramond/EBGaramond12-Regular.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
    ],
    "bold": [
        "/usr/share/fonts/opentype/ebgaramond/EBGaramond12-Bold.otf",
        "/usr/share/fonts/opentype/ebgaramond/EBGaramond-Bold.otf",
        "/usr/share/fonts/opentype/ebgaramond/EBGaramondSC12-Regular.otf",
        "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
    ],
    "italic": [
        "/usr/share/fonts/opentype/ebgaramond/EBGaramond12-Italic.otf",
        "/usr/share/fonts/opentype/ebgaramond/EBGaramond-Italic.otf",
        "/usr/share/fonts/truetype/liberation/LiberationSerif-Italic.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Italic.ttf",
    ],
}


def resolve_font(style, override=None):
    if override and os.path.exists(override):
        return override
    for path in FONT_CANDIDATES[style]:
        if os.path.exists(path):
            return path
    return None


@lru_cache(maxsize=256)
def _font(path, size):
    if path is None:
        return ImageFont.load_default(size=size)
    return ImageFont.truetype(path, size)


def _bold_mask(text, phrase):
    """True for each character of text that belongs to the time phrase."""
    mask = [False] * len(text)
    if phrase:
        i = text.lower().find(phrase.lower())
        if i >= 0:
            for k in range(i, i + len(phrase)):
                mask[k] = True
    return mask


def _tokenize(text, mask):
    """Split into paragraphs -> words -> runs of (string, bold)."""
    paragraphs, words, word, run, run_bold = [], [], [], "", None

    def end_run():
        nonlocal run, run_bold
        if run:
            word.append((run, run_bold))
        run, run_bold = "", None

    def end_word():
        nonlocal word
        end_run()
        if word:
            words.append(word)
        word = []

    for ch, b in zip(text, mask):
        if ch == "\n":
            end_word()
            paragraphs.append(words)
            words = []
        elif ch.isspace():
            end_word()
        else:
            if run_bold is not None and b != run_bold:
                end_run()
            run += ch
            run_bold = b
    end_word()
    paragraphs.append(words)
    return paragraphs


class Renderer:
    def __init__(self, width, height, cfg):
        self.w, self.h = width, height
        self.margin = int(cfg.get("margin", round(min(width, height) * 0.06)))
        self.max_size = int(cfg.get("max_font_size", round(height * 0.11)))
        self.min_size = int(cfg.get("min_font_size", 14))
        self.line_spacing = float(cfg.get("line_spacing", 1.18))
        self.dark = bool(cfg.get("dark_mode", False))
        self.show_digital = bool(cfg.get("show_digital_time", False))
        self.regular = resolve_font("regular", cfg.get("font_regular"))
        self.bold = resolve_font("bold", cfg.get("font_bold"))
        self.italic = resolve_font("italic", cfg.get("font_italic"))

    # ----- colours ---------------------------------------------------------
    @property
    def fg(self):
        return 255 if self.dark else 0

    @property
    def bg(self):
        return 0 if self.dark else 255

    @property
    def dim(self):
        return 150 if self.dark else 90

    # ----- layout ----------------------------------------------------------
    def _wrap(self, paragraphs, size, max_w):
        reg, bold = _font(self.regular, size), _font(self.bold, size)
        space = reg.getlength(" ")
        lines = []
        for words in paragraphs:
            line, line_w = [], 0.0
            for word in words:
                ww = sum((bold if b else reg).getlength(s) for s, b in word)
                needed = ww if not line else line_w + space + ww
                if line and needed > max_w:
                    lines.append(line)
                    line, line_w = [word], ww
                else:
                    line.append(word)
                    line_w = needed
            lines.append(line)
        return lines

    def _fit(self, paragraphs, box_w, box_h):
        lo, hi, best = self.min_size, self.max_size, None
        while lo <= hi:
            mid = (lo + hi) // 2
            lines = self._wrap(paragraphs, mid, box_w)
            if len(lines) * mid * self.line_spacing <= box_h:
                best = (mid, lines)
                lo = mid + 1
            else:
                hi = mid - 1
        if best is None:  # very long quote: smallest size, cut off the overflow
            lines = self._wrap(paragraphs, self.min_size, box_w)
            keep = max(1, int(box_h // (self.min_size * self.line_spacing)))
            lines = lines[:keep]
            if lines and lines[-1]:
                s, b = lines[-1][-1][-1]
                lines[-1][-1][-1] = (s + "…", b)
            best = (self.min_size, lines)
        return best

    def render(self, text, phrase, attribution, now, banner=None):
        img = Image.new("L", (self.w, self.h), self.bg)
        d = ImageDraw.Draw(img)
        m = self.margin
        box_w = self.w - 2 * m

        # Header: optional banner (birthdays etc.) and digital time.
        top = m
        small = max(14, int(self.h * 0.045))
        if banner or self.show_digital:
            f = _font(self.italic, small)
            if banner:
                d.text((m, top), banner, font=f, fill=self.fg)
            if self.show_digital:
                t = now.strftime("%H:%M")
                d.text((self.w - m - f.getlength(t), top), t, font=f, fill=self.dim)
            top += int(small * 1.6)

        # Footer: title and author, right-aligned.
        foot_size = max(14, int(self.h * 0.045))
        foot_font = _font(self.italic, foot_size)
        foot = attribution or ""
        while foot and foot_font.getlength(foot) > box_w:
            foot = foot[:-2] + "…"
        foot_y = self.h - m - foot_size
        d.text((self.w - m - foot_font.getlength(foot), foot_y), foot,
               font=foot_font, fill=self.dim)
        rule_y = foot_y - int(foot_size * 0.6)
        d.line([(self.w - m - min(box_w, 120), rule_y), (self.w - m, rule_y)],
               fill=self.dim, width=1)

        # Body: the quote, as large as fits, vertically centred.
        box_h = rule_y - top - int(foot_size * 0.6)
        paragraphs = _tokenize(text, _bold_mask(text, phrase))
        size, lines = self._fit(paragraphs, box_w, box_h)
        reg, bold = _font(self.regular, size), _font(self.bold, size)
        space = reg.getlength(" ")
        lh = size * self.line_spacing
        y = top + max(0, (box_h - len(lines) * lh) / 2)
        for line in lines:
            x = m
            for i, word in enumerate(line):
                if i:
                    x += space
                for s, b in word:
                    f = bold if b else reg
                    d.text((x, y), s, font=f, fill=self.fg)
                    x += f.getlength(s)
            y += lh
        return img
