// Author clock for the Elecrow CrowPanel ESP32 5.79" e-paper display.
// Every minute: a line from a book that mentions the time.
//
// Buttons: MENU = another quote for this minute, EXIT = full refresh.
// Settings are in config.h.

#include <WiFi.h>
#include <SPI.h>
#include <time.h>
#include <GxEPD2_BW.h>
#include "config.h"
#include "clock_layout.h"

// CrowPanel 5.79" wiring
#define EPD_POWER 7
#define EPD_SCK   12
#define EPD_MOSI  11
#define EPD_CS    45
#define EPD_DC    46
#define EPD_RST   47
#define EPD_BUSY  48
#define BTN_MENU  2
#define BTN_EXIT  1

GxEPD2_BW<GxEPD2_579_GDEY0579T93, GxEPD2_579_GDEY0579T93::HEIGHT>
    display(GxEPD2_579_GDEY0579T93(EPD_CS, EPD_DC, EPD_RST, EPD_BUSY));

static const clk::Settings SETTINGS = {
    AVOID_AUTHORS, (uint8_t)(sizeof(AVOID_AUTHORS) / sizeof(AVOID_AUTHORS[0]))};

static int lastMinute = -1;     // minute of day last shown
static int lastQuote = -1;      // quote index last shown
static int lastSyncDay = -1;    // day of year the clock was last set
static int updatesSinceFull = 0;

// ---------------------------------------------------------------- display --

static void show(const clk::Page& page, bool full) {
  if (full) display.setFullWindow();
  else display.setPartialWindow(0, 0, display.width(), display.height());
  display.firstPage();
  do {
    clk::drawPage(display, page);
  } while (display.nextPage());
  display.powerOff();
  updatesSinceFull = full ? 0 : updatesSinceFull + 1;
}

static void showMessage(const char* text, const char* detail) {
  clk::Page p = {display.width(), display.height(), text, 0, 0, "", detail, ""};
  show(p, true);
}

// ------------------------------------------------------------------- time --

static bool setClock() {
  Serial.printf("Connecting to %s\n", WIFI_SSID);
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  for (int i = 0; i < 40 && WiFi.status() != WL_CONNECTED; i++) delay(500);
  bool ok = false;
  if (WiFi.status() == WL_CONNECTED) {
    configTzTime(TIME_ZONE, "pool.ntp.org", "time.google.com");
    struct tm t;
    ok = getLocalTime(&t, 15000) && t.tm_year > 120;
    if (ok) lastSyncDay = t.tm_yday;
  }
  WiFi.disconnect(true);
  WiFi.mode(WIFI_OFF);  // radio off between syncs
  Serial.println(ok ? "Clock set" : "Could not set the clock");
  return ok;
}

// ------------------------------------------------------------------- page --

static void birthdayLine(const struct tm& t, char* out, size_t len) {
  out[0] = 0;
  for (const Birthday& b : BIRTHDAYS) {
    if (b.day == t.tm_mday && b.month == t.tm_mon + 1) {
      int age = t.tm_year + 1900 - b.year;
      const char* suf = (age % 100 >= 11 && age % 100 <= 13) ? "th"
                      : age % 10 == 1 ? "st" : age % 10 == 2 ? "nd" : age % 10 == 3 ? "rd" : "th";
      snprintf(out, len, "Happy %d%s birthday, %s!", age, suf, b.name);
      return;
    }
  }
}

static void showTime(const struct tm& t, bool full) {
  int m = t.tm_hour * 60 + t.tm_min;
  static char words[96], line[128], banner[64];
  birthdayLine(t, banner, sizeof banner);
  clk::Page p = {display.width(), display.height(), nullptr, 0, 0, "", "", banner};
  int qi = clk::pickQuote(SETTINGS, m, esp_random(), lastQuote);
  if (qi >= 0) {
    const QuoteRec& q = QUOTES[qi];
    p.text = q.text;
    p.phraseStart = q.phraseStart;
    p.phraseLen = q.phraseLen;
    p.title = q.title;
    p.author = q.author;
  } else {
    clk::timeInWords(t.tm_hour, t.tm_min, words, sizeof words);
    snprintf(line, sizeof line, "It was %s.", words);
    p.text = line;
    p.phraseStart = 7;
    p.phraseLen = strlen(words);
    p.title = "No book has claimed this minute yet";
  }
  lastQuote = qi;
  bool timeForFull = updatesSinceFull >= FULL_REFRESH_MINUTES - 1;
  show(p, full || timeForFull);
  Serial.printf("%02d:%02d %s\n", t.tm_hour, t.tm_min, qi >= 0 ? QUOTES[qi].title : "(in words)");
}

static bool quiet(int m) {
  if (QUIET_FROM < 0 || QUIET_UNTIL < 0) return false;
  return QUIET_FROM < QUIET_UNTIL ? (m >= QUIET_FROM && m < QUIET_UNTIL)
                                  : (m >= QUIET_FROM || m < QUIET_UNTIL);
}

// ------------------------------------------------------------ setup/loop --

void setup() {
  Serial.begin(115200);
  pinMode(EPD_POWER, OUTPUT);
  digitalWrite(EPD_POWER, HIGH);  // power the panel
  delay(50);
  pinMode(BTN_MENU, INPUT_PULLUP);
  pinMode(BTN_EXIT, INPUT_PULLUP);

  SPI.begin(EPD_SCK, -1, EPD_MOSI, EPD_CS);
  display.init(115200, true, 2, false);
  display.setRotation(0);

  showMessage("Setting the time\x85", "Author Clock");
  while (!setClock()) {
    showMessage("Can't reach the Wi-Fi to set the time. Check the name and password in config.h. "
                "Trying again in a minute.", WIFI_SSID);
    delay(60000);
  }
}

void loop() {
  time_t now = time(nullptr);
  struct tm t;
  localtime_r(&now, &t);
  int m = t.tm_hour * 60 + t.tm_min;

  if (m != lastMinute) {
    lastMinute = m;
    if (!quiet(m)) showTime(t, false);
    // Re-set the clock once a night (the chip's own clock drifts a little).
    if (t.tm_hour == 3 && t.tm_min == 17 && t.tm_yday != lastSyncDay) setClock();
  }

  if (digitalRead(BTN_MENU) == LOW) {          // another quote
    showTime(t, false);
    while (digitalRead(BTN_MENU) == LOW) delay(20);
  }
  if (digitalRead(BTN_EXIT) == LOW) {          // clean full refresh
    showTime(t, true);
    while (digitalRead(BTN_EXIT) == LOW) delay(20);
  }
  delay(50);
}
