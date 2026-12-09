#pragma once
#include "Arduino.h"
struct GxEPD2_579_GDEY0579T93 { static const uint16_t WIDTH = 792, HEIGHT = 272; GxEPD2_579_GDEY0579T93(int16_t, int16_t, int16_t, int16_t) {} };
template <class D, uint16_t PH> struct GxEPD2_BW {
  GxEPD2_BW(D) {}
  void init(uint32_t, bool, uint16_t, bool) {}
  void setRotation(uint8_t) {}
  int16_t width() { return 792; } int16_t height() { return 272; }
  void setFullWindow() {} void setPartialWindow(uint16_t, uint16_t, uint16_t, uint16_t) {}
  void firstPage() {} bool nextPage() { return false; } void powerOff() {}
  void drawPixel(int16_t, int16_t, uint16_t) {} void fillRect(int16_t, int16_t, int16_t, int16_t, uint16_t) {}
};
