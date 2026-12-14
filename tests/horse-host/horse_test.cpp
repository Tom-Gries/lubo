#include "horse_game.h"
#include "Preferences.h"

#include <cstdio>
#include <cstdlib>
#include <limits>

std::vector<uint8_t> testWallet;
bool testKeyPresent = false;
bool testOpenWorks = true;
bool testWriteWorks = true;
bool testReadWorks = true;
unsigned testWriteAttempts = 0;

#define CHECK(condition) do { if (!(condition)) { \
  std::fprintf(stderr, "FAIL line %d: %s\n", __LINE__, #condition); std::exit(1); \
} } while (false)

static void emptyStorage()
{
  testWallet.clear();
  testKeyPresent = false;
  testOpenWorks = testWriteWorks = testReadWorks = true;
  testWriteAttempts = 0;
}

static void displayedAndWait(uint32_t now)
{
  horse_game::onFrameDisplayed(now);
  horse_game::update(now + 499);
  horse_game::update(now + 500);
}

static void checkPauseResume()
{
  using horse_game::State;
  emptyStorage();
  const horse_game::Clips animation(2, 3, 2, 2, 500);
  CHECK(horse_game::begin(800, animation));
  const uint32_t inactiveRevision = horse_game::revision();
  horse_game::pause();
  horse_game::resume();
  CHECK(!horse_game::active() && horse_game::revision() == inactiveRevision);

  horse_game::open(0);
  displayedAndWait(0);
  horse_game::onFrameDisplayed(600);
  CHECK(horse_game::state() == State::Wake && horse_game::frameIndex() == 1);
  horse_game::pause();
  const uint32_t sleepingRevision = horse_game::revision();
  const unsigned sleepingWrites = testWriteAttempts;
  horse_game::pause();
  horse_game::onFrameDisplayed(100000); // A hidden pose must not be acknowledged.
  horse_game::update(200000);
  CHECK(!horse_game::feed(200000));
  CHECK(horse_game::active() && horse_game::state() == State::Wake &&
        horse_game::frameIndex() == 1 && horse_game::carrots() == 800);
  CHECK(horse_game::revision() == sleepingRevision && testWriteAttempts == sleepingWrites);
  horse_game::resume();
  const uint32_t resumedRevision = horse_game::revision();
  CHECK(resumedRevision == sleepingRevision + 1);
  horse_game::resume();
  CHECK(horse_game::revision() == resumedRevision);
  horse_game::update(250000); // Waking cannot skip a pose before the E-Ink write.
  CHECK(horse_game::state() == State::Wake && horse_game::frameIndex() == 1);
  horse_game::onFrameDisplayed(260000);
  horse_game::update(260499);
  CHECK(horse_game::state() == State::Wake && horse_game::frameIndex() == 1);
  horse_game::update(260500);
  CHECK(horse_game::state() == State::Idle && horse_game::frameIndex() == 0);

  horse_game::pause();
  CHECK(!horse_game::feed(270000)); // Sleeping in Idle must not debit a carrot.
  horse_game::update(300000);
  CHECK(horse_game::state() == State::Idle && horse_game::frameIndex() == 0 &&
        horse_game::carrots() == 800 && testWriteAttempts == sleepingWrites);
  horse_game::resume();
  horse_game::onFrameDisplayed(300000);
  CHECK(horse_game::feed(300001));
  displayedAndWait(301000);
  horse_game::onFrameDisplayed(302000);
  CHECK(horse_game::state() == State::Eat && horse_game::frameIndex() == 1);
  horse_game::pause();
  const unsigned eatingWrites = testWriteAttempts;
  const uint32_t eatingRevision = horse_game::revision();
  horse_game::update(600000);
  CHECK(!horse_game::feed(600000));
  CHECK(horse_game::state() == State::Eat && horse_game::frameIndex() == 1 &&
        horse_game::carrots() == 799 && testWriteAttempts == eatingWrites &&
        horse_game::revision() == eatingRevision);
  horse_game::resume();
  horse_game::update(700000);
  CHECK(horse_game::state() == State::Eat && horse_game::frameIndex() == 1);
  horse_game::onFrameDisplayed(710000);
  horse_game::update(710499);
  CHECK(horse_game::state() == State::Eat && horse_game::frameIndex() == 1);
  horse_game::update(710500);
  CHECK(horse_game::state() == State::Happy && horse_game::frameIndex() == 0 &&
        horse_game::carrots() == 799 && testWriteAttempts == eatingWrites);

  horse_game::pause();
  horse_game::close();
  const uint32_t closedRevision = horse_game::revision();
  horse_game::resume();
  CHECK(!horse_game::active() && horse_game::revision() == closedRevision);
  horse_game::open(800000);
  displayedAndWait(800000);
  CHECK(horse_game::state() == State::Wake && horse_game::frameIndex() == 1);
  horse_game::pause();
  horse_game::open(900000); // Opening a new game also clears a previous pause.
  displayedAndWait(900000);
  CHECK(horse_game::state() == State::Wake && horse_game::frameIndex() == 1);
  horse_game::pause();
  CHECK(horse_game::begin(5, animation));
  horse_game::open(1000000);
  displayedAndWait(1000000);
  CHECK(horse_game::state() == State::Wake && horse_game::frameIndex() == 1 &&
        horse_game::carrots() == 799 && testWriteAttempts == eatingWrites);
}

int main()
{
  using horse_game::State;
  emptyStorage();
  const horse_game::Clips animation(2, 3, 2, 2, 500);
  CHECK(horse_game::begin(800, animation));
  CHECK(horse_game::carrots() == 800 && horse_game::storageAvailable());
  CHECK(!horse_game::active() && testWriteAttempts == 1);
  CHECK(!horse_game::feed(0));
  horse_game::open(100);
  CHECK(horse_game::active() && horse_game::state() == State::Wake && horse_game::frameIndex() == 0);
  const uint32_t firstRevision = horse_game::revision();
  horse_game::update(100000); // A frame waiting for the real display cannot advance.
  CHECK(horse_game::revision() == firstRevision && horse_game::frameIndex() == 0);
  CHECK(!horse_game::feed(100000) && horse_game::carrots() == 800);
  horse_game::onFrameDisplayed(10000);
  horse_game::onFrameDisplayed(10490); // The same frame acknowledgement cannot stall it.
  horse_game::update(10499);
  CHECK(horse_game::frameIndex() == 0);
  horse_game::update(10500);
  CHECK(horse_game::frameIndex() == 1 && horse_game::state() == State::Wake);
  horse_game::update(200000); // A slow E-Ink write must not skip the next frame.
  CHECK(horse_game::frameIndex() == 1);
  displayedAndWait(20000);
  CHECK(horse_game::state() == State::Idle && horse_game::frameIndex() == 0);
  displayedAndWait(30000);
  CHECK(horse_game::state() == State::Idle && horse_game::frameIndex() == 1);
  displayedAndWait(40000);
  CHECK(horse_game::frameIndex() == 2);
  displayedAndWait(50000);
  CHECK(horse_game::state() == State::Idle && horse_game::frameIndex() == 0);

  CHECK(horse_game::feed(55000));
  CHECK(horse_game::carrots() == 799 && testWriteAttempts == 2);
  CHECK(horse_game::state() == State::Eat && horse_game::frameIndex() == 0);
  for (unsigned index = 0; index < 20; ++index) CHECK(!horse_game::feed(55000 + index));
  CHECK(horse_game::carrots() == 799 && testWriteAttempts == 2);
  displayedAndWait(60000);
  CHECK(horse_game::state() == State::Eat && horse_game::frameIndex() == 1);
  displayedAndWait(70000);
  CHECK(horse_game::state() == State::Happy && horse_game::frameIndex() == 0);
  CHECK(!horse_game::feed(70001));
  displayedAndWait(80000);
  CHECK(horse_game::state() == State::Happy && horse_game::frameIndex() == 1);
  displayedAndWait(90000);
  CHECK(horse_game::state() == State::Idle && horse_game::frameIndex() == 0);
  CHECK(horse_game::feed(91000) && horse_game::carrots() == 798);
  horse_game::close();
  const uint32_t closedRevision = horse_game::revision();
  horse_game::update(0xffffffffu);
  CHECK(!horse_game::active() && horse_game::revision() == closedRevision);
  CHECK(horse_game::awardCarrots(5) && horse_game::carrots() == 803);
  const unsigned beforeReboot = testWriteAttempts;
  CHECK(horse_game::begin(5, animation)); // No refill when a future default is smaller.
  CHECK(horse_game::carrots() == 803 && testWriteAttempts == beforeReboot);
  horse_game::open(10);
  CHECK(horse_game::state() == State::Wake && horse_game::frameIndex() == 0);

  emptyStorage();
  CHECK(horse_game::begin(0));
  horse_game::open(0);
  displayedAndWait(0);
  CHECK(horse_game::state() == State::Idle);
  CHECK(!horse_game::feed(501) && horse_game::carrots() == 0 && testWriteAttempts == 1);
  CHECK(horse_game::awardCarrots(1));
  CHECK(horse_game::feed(502) && horse_game::carrots() == 0);
  CHECK(!horse_game::feed(503));
  horse_game::close();
  CHECK(horse_game::begin(800) && horse_game::carrots() == 0);

  emptyStorage();
  const uint32_t maximum = std::numeric_limits<uint32_t>::max();
  CHECK(horse_game::begin(maximum - 1));
  CHECK(horse_game::awardCarrots(10) && horse_game::carrots() == maximum);
  const unsigned atMaximum = testWriteAttempts;
  CHECK(horse_game::awardCarrots(1) && horse_game::awardCarrots(0));
  CHECK(horse_game::carrots() == maximum && testWriteAttempts == atMaximum);

  emptyStorage();
  CHECK(horse_game::begin(2));
  horse_game::open(0);
  displayedAndWait(0);
  const auto saved = testWallet;
  testWriteWorks = false;
  CHECK(!horse_game::feed(501));
  CHECK(horse_game::state() == State::Idle && horse_game::carrots() == 2);
  CHECK(!horse_game::storageAvailable() && testWallet == saved);
  CHECK(!horse_game::awardCarrots(3) && horse_game::carrots() == 2 && testWallet == saved);
  testWriteWorks = true;
  CHECK(horse_game::feed(502) && horse_game::carrots() == 1 && horse_game::storageAvailable());
  testWallet[8] ^= 0x80; // Corrupted balance must never get the initial allowance again.
  const auto corrupted = testWallet;
  const unsigned beforeCorruptRead = testWriteAttempts;
  CHECK(!horse_game::begin(800));
  CHECK(!horse_game::storageAvailable() && horse_game::carrots() == 0);
  CHECK(testWallet == corrupted && testWriteAttempts == beforeCorruptRead);
  CHECK(!horse_game::awardCarrots(1));
  horse_game::open(0); displayedAndWait(0);
  CHECK(!horse_game::feed(501));
  testWallet.pop_back();
  const auto truncated = testWallet;
  CHECK(!horse_game::begin(800) && testWallet == truncated);

  emptyStorage();
  testOpenWorks = false;
  CHECK(!horse_game::begin(800) && testWriteAttempts == 0 && !testKeyPresent);
  testOpenWorks = true;
  testWriteWorks = false;
  CHECK(!horse_game::begin(800) && !testKeyPresent && horse_game::carrots() == 0);
  testWriteWorks = true;
  CHECK(horse_game::begin(800));
  testReadWorks = false;
  const auto unreadable = testWallet;
  CHECK(!horse_game::begin(800) && testWallet == unreadable);

  emptyStorage();
  CHECK(horse_game::begin(1, horse_game::Clips(0, 0, 0, 0, 0)));
  horse_game::open(0xfffffff0u);
  horse_game::onFrameDisplayed(0xffffffffu);
  horse_game::update(0xffffffffu);
  CHECK(horse_game::state() == State::Wake);
  horse_game::update(0); // Millisecond wrap and zero frame-count configuration are safe.
  CHECK(horse_game::state() == State::Idle && horse_game::frameIndex() == 0);
  horse_game::onFrameDisplayed(0);
  const uint32_t staticRevision = horse_game::revision();
  horse_game::update(1);
  horse_game::update(1000000);
  CHECK(horse_game::revision() == staticRevision && horse_game::carrots() == 1);

  checkPauseResume();
  std::puts("PASS: horse states, display-paced frames, sleep pause/resume, one persistent carrot per feed, rewards, reboot, saturation, storage failures and corrupt-wallet preservation");
  return 0;
}
