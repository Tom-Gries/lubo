#pragma once
#include <Arduino.h>
struct HostWire
{
  bool begin(int, int, uint32_t) { return true; }
  void end() {}
  void setTimeOut(uint16_t) {}
  void beginTransmission(uint8_t) {}
  void write(uint8_t) {}
  uint8_t endTransmission(bool) { return 0; }
  size_t requestFrom(uint8_t, size_t count, bool) { return count; }
  int read() { return 0; }
};
inline HostWire Wire;
