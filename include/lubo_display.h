#pragma once

#include <gdey/GxEPD2_420_GDEY042T81.h>

// Panel-specific border control, kept outside PlatformIO's dependency cache.
class LuBoDisplayPanel : public GxEPD2_420_GDEY042T81
{
  using Base = GxEPD2_420_GDEY042T81;

public:
  LuBoDisplayPanel(int16_t cs, int16_t dc, int16_t rst, int16_t busy)
      : Base(cs, dc, rst, busy) {}

  void refresh(bool partialUpdate = false) override
  {
    if (partialUpdate)
    {
      refresh(0, 0, WIDTH, HEIGHT);
      return;
    }
    setBorder(0x01); // LUT1: clean the border along with a full refresh.
    Base::refresh(false);
  }

  void refresh(int16_t x, int16_t y, int16_t width, int16_t height) override
  {
    if (_initial_refresh)
    {
      refresh(false);
      return;
    }
    // SSD1683 register 0x3C, bits 7:6 = 10: follow VCOM, keeping the
    // border quiet instead of replaying LUT1 on every animation frame.
    // This is also the Waveshare epd4in2_V2 partial-refresh setting:
    // https://github.com/waveshareteam/e-Paper/blob/master/Arduino/epd4in2_V2/epd4in2_V2.cpp
    setBorder(0x80);
    Base::refresh(x, y, width, height);
  }

private:
  void setBorder(uint8_t value)
  {
    // GxEPD2_BW writes the frame (including lazy controller init) before
    // refresh(), so init cannot overwrite this setting. Set it for every
    // refresh to also cover reinitialization after a BUSY timeout.
    _writeCommand(0x3C);
    _writeData(value);
  }
};
