#pragma once

namespace lubo_ui
{
  // Initialize UI/display/game before starting the API and WLAN services.
  void begin();
  // Restore the inbox baseline and draw once after both services begin().
  void showInitialScreen();
  // Handle service changes, keys, activity, game timing and requested frames.
  void update();
}
