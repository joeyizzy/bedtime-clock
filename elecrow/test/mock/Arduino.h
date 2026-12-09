#pragma once
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <time.h>
#define HIGH 1
#define LOW 0
#define OUTPUT 1
#define INPUT_PULLUP 2
inline void pinMode(int, int) {}
inline void digitalWrite(int, int) {}
inline int digitalRead(int) { return 1; }
inline void delay(unsigned long) {}
inline uint32_t esp_random() { return 4; }
struct SerialT { void begin(long) {} template <class... A> void printf(const char*, A...) {} void println(const char*) {} };
extern SerialT Serial;
inline bool getLocalTime(struct tm* t, uint32_t) { time_t n = time(nullptr); localtime_r(&n, t); return true; }
inline void configTzTime(const char*, const char*, const char*) {}
