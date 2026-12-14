#pragma once

#include <Arduino.h>
#include "chat_api.h"
#include "chat_editor.h"

namespace lubo_ui
{
  // Values are also used by the existing serial device diagnostics.
  enum class Screen { Scanning, Networks, Password, Connecting, Connected, Game };

  // Owned by the page controller. The renderer only reads this state.
  struct PageState
  {
    Screen screen = Screen::Scanning;
    uint8_t gameNumber = 1;
    String notice;
    String selectedSsid;
    size_t selected = 0;
    String chatNotice;
    String chatBadge;
    chat_editor::Editor draft{chat_api::kMaxOutgoingBytes};
    chat_editor::Editor password{64};
  };
}
