#pragma once

#include <Arduino.h>

namespace chat_wifi
{
  enum class State { Scanning, Selecting, Connecting, Connected, Error };

  struct Network
  {
    String ssid;
    int32_t rssi;
    bool open;
    bool supported;
  };

  // Call from the UI task only. Scans and connections finish in update().
  void begin();
  void update();
  void scan();
  bool connect(const String &ssid, const String &password);
  State state();
  const String &message();
  size_t networkCount();
  const Network &network(size_t index);
  String ssid();
}
