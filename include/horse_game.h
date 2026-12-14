#pragma once

#include <cstdint>

namespace horse_game
{
  enum class State { Wake, Idle, Eat, Happy };

  struct Clips
  {
    uint16_t wake;
    uint16_t idle;
    uint16_t eat;
    uint16_t happy;
    uint32_t frameMs;
    constexpr Clips(uint16_t wakeFrames = 1, uint16_t idleFrames = 1,
                    uint16_t eatFrames = 1, uint16_t happyFrames = 1,
                    uint32_t milliseconds = 500) :
        wake(wakeFrames), idle(idleFrames), eat(eatFrames), happy(happyFrames),
        frameMs(milliseconds) {}
  };

  // Call from the UI task only. A saved balance always wins over initialCarrots.
  // An unreadable existing wallet is preserved and disables balance changes.
  bool begin(uint32_t initialCarrots, const Clips &clips = Clips{});
  void open(uint32_t now);
  void close();
  // Sleep freezes the current pose. Resume requests that same frame again,
  // then its normal delay starts only after the display acknowledges it.
  void pause();
  void resume();
  void update(uint32_t now);

  // A true result means exactly one carrot was durably debited. The caller
  // should pass only fresh Space presses, not keyboard auto-repeat events.
  bool feed(uint32_t now);
  // For future learning-game rewards; saturates at UINT32_MAX without wrapping.
  bool awardCarrots(uint32_t amount);

  // A pending frame gets its own full delay after the display has finished.
  // Repeated acknowledgements of the same frame do not extend its lifetime.
  void onFrameDisplayed(uint32_t now);
  State state();
  uint16_t frameIndex();
  uint32_t carrots();
  uint32_t revision();
  bool active();
  bool storageAvailable();
}
