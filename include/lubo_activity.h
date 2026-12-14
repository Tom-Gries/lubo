#pragma once

#include <cstdint>

namespace lubo_activity
{
  class SleepTimer
  {
  public:
    static constexpr uint32_t kTimeoutMs = 5u * 60u * 1000u;

    void begin(uint32_t now)
    {
      lastActivity_ = now;
      sleeping_ = false;
      suppressWakeRepeats_ = false;
    }

    // True means consume the key: a wake press (including its repeats), or a
    // repeat received while asleep. Only a fresh press counts as activity.
    bool onKey(uint32_t now, bool repeated = false)
    {
      if (repeated) return sleeping_ || suppressWakeRepeats_;
      lastActivity_ = now;
      suppressWakeRepeats_ = sleeping_;
      if (!sleeping_) return false;
      sleeping_ = false;
      return true;
    }

    // Called independently of rendering/network events, which are not input.
    bool update(uint32_t now)
    {
      if (sleeping_ || static_cast<uint32_t>(now - lastActivity_) < kTimeoutMs)
        return false;
      sleeping_ = true;
      return true;
    }

    bool sleeping() const { return sleeping_; }

  private:
    uint32_t lastActivity_ = 0;
    bool sleeping_ = false;
    bool suppressWakeRepeats_ = false;
  };

  class InboxTracker
  {
  public:
    // Cached incoming messages form a baseline, not a new-message alert.
    void begin(uint64_t cachedIncomingSequence = 0)
    {
      latest_ = readThrough_ = cachedIncomingSequence;
    }

    // Call only for incoming messages, never local/outgoing entries.
    bool observe(uint64_t sequence)
    {
      if (sequence <= latest_) return false;
      latest_ = sequence;
      return true;
    }

    // Capture latest() before drawing chat, then acknowledge that snapshot
    // only after the real display update succeeds. Later arrivals stay unread.
    bool acknowledge(uint64_t drawnThrough)
    {
      const bool previous = unread();
      const uint64_t known = drawnThrough < latest_ ? drawnThrough : latest_;
      if (known > readThrough_) readThrough_ = known;
      return previous != unread();
    }

    bool unread() const { return latest_ > readThrough_; }
    uint64_t latest() const { return latest_; }

  private:
    uint64_t latest_ = 0;
    uint64_t readThrough_ = 0;
  };
}
