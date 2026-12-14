#pragma once

#include "chat_keyboard.h"

namespace wifi_setup_ui
{
  void begin();
  void update();
  void open();
  bool active();
  bool handle(const chat_keyboard::Event &event);
}
