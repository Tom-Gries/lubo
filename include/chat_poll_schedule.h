#pragma once

#include <cstdint>

namespace chat_api
{
  // Owned by the API worker. UI rest-state changes are handed to it separately.
  class PollSchedule
  {
  public:
    static constexpr uint32_t kActiveMs = 5000;
    static constexpr uint32_t kRestMs = 10u * 60u * 1000u;

    bool setRestMode(bool resting, uint32_t now)
    {
      if (resting == resting_) return false;
      resting_ = resting;
      force_ = !resting;
      if (resting) deadline_ = now + kRestMs;
      return true;
    }

    bool due(uint32_t now) const
    {
      // Both intervals are below 2^31 ms, so subtraction handles rollover.
      // An explicit flag keeps a legitimate deadline of zero meaningful.
      return force_ || static_cast<int32_t>(now - deadline_) >= 0;
    }

    void completed(uint32_t now, bool success, bool hasMore)
    {
      force_ = false;
      // Finish a multi-page backlog promptly, even if the device is resting.
      const uint32_t interval = success && hasMore ? 50u :
          (resting_ ? kRestMs : kActiveMs);
      deadline_ = now + interval;
    }

    void requestNow()
    {
      if (!resting_) force_ = true;
    }

    bool resting() const { return resting_; }

  private:
    uint32_t deadline_ = 0;
    bool resting_ = false;
    bool force_ = true;
  };
}
