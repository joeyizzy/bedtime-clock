// Page layout for the author clock: picks a quote and draws it.
// Hardware-free: draws through any object with drawPixel(x, y, color) and
// fillRect(x, y, w, h, color), so it can be tested on a computer.
#pragma once
#include <stdint.h>
#include <string.h>
#include <stdio.h>
#include "fonts.h"
#include "quotes.h"

namespace clk {

const uint16_t INK = 0x0000;    // black, as GxEPD_BLACK
const uint16_t PAPER = 0xFFFF;  // white, as GxEPD_WHITE

inline const GFXglyph* glyph(const GFXfont* f, uint8_t c) {
  if (c < f->first || c > f->last) c = '?';
  return &f->glyph[c - f->first];
}
inline int advance(const GFXfont* f, uint8_t c) { return glyph(f, c)->xAdvance; }

template <class G>
int drawChar(G& g, const GFXfont* f, int x, int y, uint8_t c, uint16_t color) {
  const GFXglyph* gl = glyph(f, c);
  const uint8_t* bm = f->bitmap + gl->bitmapOffset;
  uint8_t bits = 0, bit = 0;
  for (int yy = 0; yy < gl->height; yy++) {
    for (int xx = 0; xx < gl->width; xx++) {
      if (!(bit++ & 7)) bits = *bm++;
      if (bits & 0x80) g.drawPixel(x + gl->xOffset + xx, y + gl->yOffset + yy, color);
      bits <<= 1;
    }
  }
  return gl->xAdvance;
}

template <class G>
int drawText(G& g, const GFXfont* f, int x, int y, const char* s, uint16_t color) {
  int x0 = x;
  for (; *s; s++) x += drawChar(g, f, x, y, (uint8_t)*s, color);
  return x - x0;
}

inline int textWidth(const GFXfont* f, const char* s) {
  int w = 0;
  for (; *s; s++) w += advance(f, (uint8_t)*s);
  return w;
}

// ---- Choosing a quote ------------------------------------------------------

struct Settings {
  const char* const* avoidAuthors;  // shown only when nobody else has the minute
  uint8_t avoidCount;
};

inline bool avoided(const Settings& s, const QuoteRec& q) {
  for (uint8_t i = 0; i < s.avoidCount; i++)
    if (strcmp(q.author, s.avoidAuthors[i]) == 0) return true;
  return false;
}

// Returns a quote index for minute-of-day m, or -1 if none. `rnd` is any
// random number; `previous` is skipped when there is another choice.
inline int pickQuote(const Settings& s, int m, uint32_t rnd, int previous) {
  int a = MINUTE_START[m], b = MINUTE_START[m + 1];
  if (a == b) return -1;
  int pool[64], n = 0;
  for (int pass = 0; pass < 2 && n == 0; pass++)
    for (int i = a; i < b && n < 64; i++)
      if ((pass == 1 || !avoided(s, QUOTES[i])) && i != previous) pool[n++] = i;
  if (n == 0) return previous;  // only one quote and we just showed it
  return pool[rnd % n];
}

// ---- Time in words, for minutes with no quote ------------------------------

inline void timeInWords(int h, int m, char* out, size_t len) {
  static const char* N[] = {"twelve", "one", "two", "three", "four", "five", "six", "seven",
    "eight", "nine", "ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen",
    "seventeen", "eighteen", "nineteen", "twenty", "twenty-one", "twenty-two", "twenty-three",
    "twenty-four", "twenty-five", "twenty-six", "twenty-seven", "twenty-eight", "twenty-nine"};
  char mins[32];
  int k = m <= 30 ? m : 60 - m;
  if (k == 15) strcpy(mins, "quarter");
  else if (k == 30) strcpy(mins, "half");
  else snprintf(mins, sizeof mins, "%s minute%s", N[k], k == 1 ? "" : "s");
  if (m == 0) {
    if (h == 0) snprintf(out, len, "midnight");
    else if (h == 12) snprintf(out, len, "noon");
    else snprintf(out, len, "%s o'clock", N[h % 12]);
  } else if (m <= 30) {
    snprintf(out, len, "%s past %s", mins, N[h % 12]);
  } else {
    snprintf(out, len, "%s to %s", mins, N[(h + 1) % 12]);
  }
}

// ---- Laying out the quote ----------------------------------------------------

struct Line { uint16_t start, end; };  // byte range into the text, trimmed

// Width of text[a..b) where bytes in [ps, pe) use the bold font.
inline int spanWidth(const char* t, int a, int b, int ps, int pe, const FontPair& fp) {
  int w = 0;
  for (int i = a; i < b; i++) {
    uint8_t c = (uint8_t)t[i];
    if (c == '\n') continue;
    w += advance((i >= ps && i < pe && c != ' ') ? fp.b : fp.a, c);
  }
  return w;
}

// Greedy word wrap. Returns number of lines, or maxLines+1 if it overflows.
inline int wrap(const char* t, int ps, int pe, const FontPair& fp, int maxW, Line* lines, int maxLines) {
  int n = 0, len = (int)strlen(t), i = 0;
  while (i < len) {
    if (n >= maxLines) return maxLines + 1;
    int lineStart = i, lastBreak = -1, j = i;
    for (; j < len && t[j] != '\n'; j++) {
      if (t[j] == ' ') lastBreak = j;
      if (spanWidth(t, lineStart, j + 1, ps, pe, fp) > maxW) break;
    }
    int end;
    if (j >= len || t[j] == '\n') end = j;               // the rest fits
    else if (lastBreak > lineStart) end = lastBreak;     // break at a space
    else end = j > lineStart ? j : j + 1;                // one huge word
    lines[n].start = lineStart;
    lines[n].end = end;
    n++;
    i = end;
    if (i < len && (t[i] == ' ' || t[i] == '\n')) i++;
  }
  return n;
}

struct Page {
  int width, height;
  const char* text;       // the quote, cp1252
  int phraseStart, phraseLen;
  const char* title;      // may be empty
  const char* author;     // may be empty
  const char* banner;     // birthday line, may be empty
};

template <class G>
void drawPage(G& g, const Page& p) {
  g.fillRect(0, 0, p.width, p.height, PAPER);
  const int margin = p.height / 14;                    // ~19px on 272
  int top = margin, bottom = p.height - margin / 2;
  const int boxW = p.width - 2 * margin;

  // Banner (birthdays) at the top left.
  if (p.banner && *p.banner) {
    const FontPair& bf = FOOT_FONTS[1];
    drawText(g, bf.b, margin, top + bf.px * 3 / 4, p.banner, INK);
    top += bf.px + bf.px / 3;
  }

  // Footer: italic title, a middle dot, author. Largest size that fits.
  if (*p.title || *p.author) {
    const char* dot = "  \xB7  ";
    int fi = FOOT_FONT_COUNT - 1;
    for (; fi > 0; fi--) {
      const FontPair& ff = FOOT_FONTS[fi];
      if (textWidth(ff.b, p.title) + textWidth(ff.a, dot) + textWidth(ff.a, p.author) <= boxW) break;
    }
    const FontPair& ff = FOOT_FONTS[fi];
    int base = bottom - ff.px / 4;
    bool both = *p.title && *p.author;
    int w = textWidth(ff.b, p.title) + (both ? textWidth(ff.a, dot) : 0) + textWidth(ff.a, p.author);
    int x = p.width - margin - (w < boxW ? w : boxW);
    x += drawText(g, ff.b, x, base, p.title, INK);
    if (both) x += drawText(g, ff.a, x, base, dot, INK);
    drawText(g, ff.a, x, base, p.author, INK);
    bottom = base - ff.px - ff.px / 4;
    g.fillRect(p.width - margin - 90, bottom, 90, 1, INK);  // short rule
    bottom -= ff.px / 3;
  }

  // Body: the biggest font whose wrapped lines fit the box.
  const int boxH = bottom - top;
  const int ps = p.phraseStart, pe = p.phraseStart + p.phraseLen;
  static Line lines[40];
  int n = 0, fi = BODY_FONT_COUNT - 1, lineH = 0;
  for (; fi >= 0; fi--) {
    const FontPair& fp = BODY_FONTS[fi];
    lineH = fp.px * 118 / 100;
    int maxLines = boxH / lineH;
    if (maxLines < 1) continue;
    if (maxLines > 40) maxLines = 40;
    n = wrap(p.text, ps, pe, fp, boxW, lines, maxLines);
    if (n <= maxLines) break;
  }
  if (fi < 0) {  // very long quote: smallest font, cut at the bottom
    fi = 0;
    lineH = BODY_FONTS[0].px * 118 / 100;
    int maxLines = boxH / lineH;
    n = wrap(p.text, ps, pe, BODY_FONTS[0], boxW, lines, maxLines);
    if (n > maxLines) n = maxLines;
  }
  const FontPair& fp = BODY_FONTS[fi];
  int y = top + (boxH - n * lineH) / 2 + fp.px * 3 / 4;
  for (int l = 0; l < n; l++) {
    int x = margin;
    for (int i = lines[l].start; i < lines[l].end; i++) {
      uint8_t c = (uint8_t)p.text[i];
      if (c == '\n') continue;
      bool bold = i >= ps && i < pe && c != ' ';
      x += drawChar(g, bold ? fp.b : fp.a, x, y, c, INK);
    }
    y += lineH;
  }
}

}  // namespace clk
