#pragma once

#include <cstddef>
#include <cstdint>
#include "horse_game.h"

namespace horse_assets
{
  constexpr uint16_t kWidth = 400;
  constexpr uint16_t kHeight = 300;
  constexpr size_t kBitmapBytes = 15000;
  constexpr uint16_t kFramesPerClip = 4;

  uint16_t frameCount(horse_game::State state);
  // MSB-first: 1 = black, 0 = white. Destination needs kBitmapBytes bytes.
  // false on invalid state/frame/buffer or malformed encoded bounds.
  bool decode(horse_game::State state, uint16_t frame, uint8_t *destination, size_t capacity);
}
