#pragma once
#include "Arduino.h"
#define WIFI_STA 1
#define WIFI_OFF 0
#define WL_CONNECTED 3
struct WiFiT { void mode(int) {} void begin(const char*, const char*) {} int status() { return 3; } void disconnect(bool) {} };
extern WiFiT WiFi;
