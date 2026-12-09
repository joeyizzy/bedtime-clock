// ===== Your settings. Edit these, then upload. =====
#pragma once
#include <stdint.h>

// Wi-Fi is used once at start-up and once a night to set the clock.
#define WIFI_SSID     "your-wifi-name"
#define WIFI_PASSWORD "your-wifi-password"

// UK time, with British Summer Time handled automatically.
#define TIME_ZONE "GMT0BST,M3.5.0/1,M10.5.0"

// Quick refresh every minute; a full (flashing) refresh every N minutes to
// clear ghosting. Lower this if you see faint traces of old quotes.
#define FULL_REFRESH_MINUTES 15

// Stop changing the page overnight (the last page stays on screen).
// Set both to -1 to update all night. Times are minutes past midnight,
// e.g. 23*60+30 for 23:30.
#define QUIET_FROM -1
#define QUIET_UNTIL -1

// Authors shown only when nobody else has a quote for that minute.
static const char* const AVOID_AUTHORS[] = {"Jeffrey Archer"};

// A line across the top of the page on these days.
struct Birthday { uint8_t day, month; uint16_t year; const char* name; };
static const Birthday BIRTHDAYS[] = {
  {24, 3, 2014, "Alex"},  // example: day, month, year born, name. Add a line per person.
};
