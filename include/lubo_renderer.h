#pragma once

#include "lubo_ui_state.h"

namespace lubo_renderer
{
  // Rest/unread are a snapshot, not another mutable copy of controller state.
  struct FrameState
  {
    const lubo_ui::PageState &page;
    bool resting;
    bool unread;
  };

  struct DisplayResult
  {
    bool completed;
    bool horseFrameDrawn;
    constexpr DisplayResult(bool success = false, bool horse = false)
        : completed(success), horseFrameDrawn(horse) {}
  };

  // All calls belong to the UI task; begin() also initializes display SPI.
  void begin();
  bool updateChatLayout();
  bool scrollChat(int32_t delta);
  void followNewest();
  bool ready(uint32_t now);
  bool hasDrawn(lubo_ui::Screen screen);
  DisplayResult draw(const FrameState &frame);
}
