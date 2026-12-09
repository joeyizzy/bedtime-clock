// Host test: draws pages with the real layout code into images.
#include <cstdio>
#include <vector>
#include <cstring>
#include "../AuthorClock/clock_layout.h"

struct Canvas {
  int w, h; std::vector<uint8_t> px; long outside = 0;
  Canvas(int w_, int h_) : w(w_), h(h_), px(w_ * h_, 1) {}
  void drawPixel(int x, int y, uint16_t c) {
    if (x < 0 || y < 0 || x >= w || y >= h) { outside++; return; }
    px[y * w + x] = c ? 1 : 0;
  }
  void fillRect(int x, int y, int ww, int hh, uint16_t c) {
    for (int j = y; j < y + hh; j++) for (int i = x; i < x + ww; i++) drawPixel(i, j, c);
  }
  void save(const char* path) {
    FILE* f = fopen(path, "wb"); fprintf(f, "P5 %d %d 255\n", w, h);
    for (auto v : px) fputc(v ? 255 : 0, f); fclose(f);
  }
};

static const char* AVOID[] = {"Jeffrey Archer"};
static const clk::Settings S = {AVOID, 1};

int render(int qi, int minute, const char* banner, const char* path, Canvas& c) {
  clk::Page p{792, 272, nullptr, 0, 0, "", "", banner};
  char words[96], line[128];
  if (qi >= 0) {
    const QuoteRec& q = QUOTES[qi];
    p.text = q.text; p.phraseStart = q.phraseStart; p.phraseLen = q.phraseLen;
    p.title = q.title; p.author = q.author;
  } else {
    clk::timeInWords(minute / 60, minute % 60, words, sizeof words);
    snprintf(line, sizeof line, "It was %s.", words);
    p.text = line; p.phraseStart = 7; p.phraseLen = strlen(words);
    p.title = "No book has claimed this minute yet";
  }
  clk::drawPage(c, p);
  if (path) c.save(path);
  return 0;
}

int main() {
  int minutes[] = {0, 7 * 60 + 20, 13 * 60 + 47, 21 * 60 + 30, 88};  // 88 = 01:28, no quote
  for (int m : minutes) {
    Canvas c(792, 272); char path[64]; snprintf(path, sizeof path, "out_%04d.pgm", m);
    render(clk::pickQuote(S, m, 12345, -1), m, "", path, c);
  }
  { Canvas c(792, 272); render(clk::pickQuote(S, 7 * 60 + 20, 7, -1), 440, "Happy 12th birthday, Alex!", "out_bday.pgm", c); }
  // Longest quote, and a sweep over every quote for drawing outside the panel.
  int longest = 0; long outside = 0; int archer = 0;
  for (int i = 0; i < QUOTE_COUNT; i++) {
    if (strlen(QUOTES[i].text) > strlen(QUOTES[longest].text)) longest = i;
    Canvas c(792, 272); render(i, QUOTES[i].minute, "", nullptr, c); outside += c.outside;
  }
  { Canvas c(792, 272); render(longest, 0, "", "out_long.pgm", c); }
  for (int m = 0; m < 1440; m++) { int q = clk::pickQuote(S, m, m * 2654435761u, -1); if (q >= 0 && !strcmp(QUOTES[q].author, "Jeffrey Archer")) archer++; }
  printf("quotes %d, pixels drawn outside panel %ld, Archer minutes %d\n", QUOTE_COUNT, outside, archer);
}
