#pragma once

#include <Arduino.h>
#include <cstdint>

namespace chat_api
{
  constexpr size_t kMaxOutgoingBytes = 512;
  enum class State { NotConfigured, Offline, Connecting, Ready, Sending, Error };

  struct Message
  {
    String text;
    String clientMessageId;
    uint64_t sequence = 0;
    bool fromPapa = false;
    bool authenticated = false;
    bool pending = false;
  };

  // All functions below are called from the UI task. Network work runs separately.
  void begin();
  void update();
  State state();
  const String &status();
  // true: the encrypted packet is persisted and its local chat entry is visible.
  bool send(const String &text);
  void retry();
  // Receive every ten minutes in rest mode; waking requests an immediate poll.
  void setRestMode(bool resting);
  bool pending();
  uint32_t sentCount();
  uint32_t revision();
  // Incoming high-water mark, independent of the six-entry visible history.
  // Includes restored cache entries; outgoing messages never advance it.
  uint64_t newestIncomingSequence();
  size_t messageCount();
  const Message &message(size_t index);
}
