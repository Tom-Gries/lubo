#include "lubo_activity.h"
#include "chat_poll_schedule.h"

#include <cstdio>
#include <cstdlib>
#include <limits>

#define CHECK(condition) do { if (!(condition)) { \
  std::fprintf(stderr, "FAIL line %d: %s\n", __LINE__, #condition); std::exit(1); \
} } while (false)

int main()
{
  using lubo_activity::SleepTimer;
  using lubo_activity::InboxTracker;
  SleepTimer timer;
  timer.begin(100);
  CHECK(!timer.sleeping());
  CHECK(!timer.update(300099));
  CHECK(timer.update(300100) && timer.sleeping());
  CHECK(!timer.update(900100)); // A stationary sleep screen needs no redraws.
  CHECK(timer.onKey(900200, true) && timer.sleeping()); // A stuck key cannot wake.
  CHECK(timer.onKey(900300) && !timer.sleeping()); // Wake key is consumed.
  CHECK(timer.onKey(900400, true)); // Holding that wake key cannot type/feed.
  CHECK(!timer.onKey(900500)); // The next fresh press acts normally.
  CHECK(!timer.onKey(900600, true));
  CHECK(!timer.update(1200499));
  CHECK(timer.update(1200500)); // Repeats did not restart the timer.

  timer.begin(42);
  CHECK(!timer.onKey(200000));
  CHECK(!timer.update(499999));
  CHECK(timer.update(500000));

  const uint32_t nearWrap = std::numeric_limits<uint32_t>::max() - 150000u;
  timer.begin(nearWrap);
  CHECK(!timer.update(nearWrap + 299999u));
  CHECK(timer.update(nearWrap + 300000u));
  CHECK(timer.onKey(nearWrap + 300001u));
  CHECK(!timer.update(nearWrap + 600000u));
  CHECK(timer.update(nearWrap + 600001u));

  InboxTracker inbox;
  inbox.begin(100);
  CHECK(!inbox.unread() && inbox.latest() == 100);
  CHECK(!inbox.observe(0) && !inbox.observe(99) && !inbox.observe(100));
  CHECK(inbox.observe(103) && inbox.unread()); // Missing sequence IDs may be own messages.
  CHECK(!inbox.observe(103) && inbox.unread());
  const uint64_t rendered = inbox.latest();
  CHECK(inbox.observe(105));
  CHECK(!inbox.acknowledge(rendered) && inbox.unread()); // New arrival during drawing survives.
  CHECK(!inbox.acknowledge(100) && inbox.unread()); // Old snapshots cannot regress the read mark.
  CHECK(inbox.acknowledge(inbox.latest()) && !inbox.unread());
  CHECK(!inbox.observe(103) && !inbox.unread()); // Replayed history is not a new alert.
  CHECK(!inbox.acknowledge(std::numeric_limits<uint64_t>::max()));
  CHECK(inbox.observe(106) && inbox.unread()); // Acknowledgements cannot pre-read future messages.
  inbox.begin();
  CHECK(!inbox.unread() && inbox.latest() == 0);
  CHECK(inbox.observe(std::numeric_limits<uint64_t>::max()) && inbox.unread());
  CHECK(inbox.acknowledge(inbox.latest()) && !inbox.unread());

  // Incoming network traffic does not count as keyboard activity or wake up.
  timer.begin(0);
  inbox.begin();
  CHECK(inbox.observe(1));
  CHECK(timer.update(300000) && timer.sleeping());
  CHECK(inbox.observe(2) && timer.sleeping() && inbox.unread());

  chat_api::PollSchedule polling;
  CHECK(!polling.resting() && polling.due(0));
  polling.completed(100, true, false);
  CHECK(!polling.due(5099) && polling.due(5100));
  CHECK(polling.setRestMode(true, 200) && polling.resting());
  CHECK(!polling.due(5100)); // Rest entry replaces the earlier active deadline.
  CHECK(!polling.setRestMode(true, 100000)); // Repeated UI syncs cannot postpone polling.
  CHECK(!polling.due(600199) && polling.due(600200));
  polling.completed(600200, false, true); // Failed requests do not drain rapidly.
  polling.requestNow(); // Retry/reconnect requests must respect rest mode.
  CHECK(!polling.due(1200199) && polling.due(1200200));
  polling.completed(1200200, true, true);
  CHECK(!polling.due(1200249) && polling.due(1200250)); // Existing backlog still drains.
  polling.completed(1200250, true, false);
  CHECK(!polling.due(1800249) && polling.due(1800250));
  CHECK(polling.setRestMode(false, 1300000) && !polling.resting());
  CHECK(polling.due(1300000)); // Wake does not wait for the ten-minute deadline.
  polling.completed(1300000, true, false);
  CHECK(!polling.setRestMode(false, 1300100));
  CHECK(!polling.due(1304999) && polling.due(1305000));
  polling.requestNow();
  CHECK(polling.due(1300100));
  polling.completed(1300100, false, false);
  CHECK(!polling.due(1305099) && polling.due(1305100));

  // A mode change during a request controls the interval at completion.
  CHECK(polling.setRestMode(true, 1300200));
  polling.completed(1300300, true, false);
  CHECK(!polling.due(1900299) && polling.due(1900300));

  const uint32_t pollNearWrap = std::numeric_limits<uint32_t>::max() - 1000u;
  chat_api::PollSchedule wrapped;
  CHECK(wrapped.setRestMode(true, pollNearWrap));
  CHECK(!wrapped.due(pollNearWrap + 599999u));
  CHECK(wrapped.due(pollNearWrap + 600000u));
  wrapped.completed(pollNearWrap + 600000u, true, false);
  CHECK(!wrapped.due(pollNearWrap + 1199999u));
  CHECK(wrapped.due(pollNearWrap + 1200000u));

  const uint32_t zeroRestStart = 0u - chat_api::PollSchedule::kRestMs;
  chat_api::PollSchedule zeroDeadline;
  CHECK(zeroDeadline.setRestMode(true, zeroRestStart));
  CHECK(!zeroDeadline.due(std::numeric_limits<uint32_t>::max()));
  CHECK(zeroDeadline.due(0)); // Zero is a real wrapped deadline, not a force sentinel.
  CHECK(zeroDeadline.setRestMode(false, 1) && zeroDeadline.due(1));
  zeroDeadline.completed(0u - chat_api::PollSchedule::kActiveMs, true, false);
  CHECK(!zeroDeadline.due(std::numeric_limits<uint32_t>::max()));
  CHECK(zeroDeadline.due(0));

  std::puts("PASS: inactivity, wake-key consumption, unread snapshots, five-second active polling, ten-minute rest polling, immediate wake/retry, backlog draining and timer rollover");
  return 0;
}
