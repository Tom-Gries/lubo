#include "lubo_ui.h"
#include "lubo_ui_state.h"
#include "lubo_renderer.h"
#include "lubo_activity.h"
#include "chat_keyboard.h"
#include "chat_wifi.h"
#include "horse_game.h"
#include "horse_assets.h"

#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <deque>
#include <functional>
#include <string>
#include <vector>

uint32_t testNow = 100;
TestSerial Serial;

#define CHECK(condition) do { if (!(condition)) { \
  std::fprintf(stderr, "FAIL line %d: %s\n", __LINE__, #condition); std::exit(1); \
} } while (false)

namespace fake
{
  using lubo_ui::Screen;
  using chat_keyboard::Key;
  std::vector<std::string> calls;
  std::deque<chat_keyboard::Event> keys;
  chat_api::State apiState = chat_api::State::Ready;
  uint32_t apiRevision = 1;
  uint32_t sentCount = 0;
  uint64_t incoming = 100;
  bool pending = false;
  bool acceptSend = true;
  std::vector<std::string> sendAttempts;
  std::vector<chat_api::Message> messages;
  std::vector<bool> restRequests;
  unsigned retries = 0;
  chat_wifi::State wifiState = chat_wifi::State::Connected;
  String wifiMessage = "Mit WLAN verbunden.";
  String wifiSsid = "Saved";
  bool acceptConnect = true;
  unsigned scans = 0;
  unsigned connects = 0;
  String requestedSsid;
  String requestedPassword;
  std::vector<chat_wifi::Network> networks = {
      {"Private", -40, false, true}, {"Open", -50, true, true},
      {"Enterprise", -60, false, false}};
  bool horseActive = false;
  bool horsePaused = false;
  uint32_t horseRevision = 0;
  uint32_t carrots = 0;
  unsigned opens = 0;
  unsigned closes = 0;
  unsigned pauses = 0;
  unsigned resumes = 0;
  unsigned feeds = 0;
  std::vector<uint32_t> frameAcks;
  bool readyAllowed = true;
  bool completeDraw = true;
  bool decodeHorse = true;
  uint32_t transferMs = 0;
  bool layoutDirty = true;
  unsigned layouts = 0;
  unsigned follows = 0;
  std::vector<int32_t> scrolls;
  bool scrollChanges = true;
  bool hasFrame = false;
  Screen lastCompleted = Screen::Scanning;
  const lubo_ui::PageState *page = nullptr;
  std::function<void()> duringDraw;

  struct Drawn
  {
    Screen screen;
    uint8_t game;
    std::string draft;
    size_t cursor;
    std::string password;
    size_t passwordCursor;
    std::string badge;
    std::string notice;
    std::string chatNotice;
    bool resting;
    bool unread;
    bool completed;
    bool horse;
    uint32_t finishedAt;
  };
  std::vector<Drawn> frames;

  void wifi(chat_wifi::State state, const char *message)
  {
    wifiState = state;
    wifiMessage = message;
  }

  void press(Key key, char character = 0, bool repeated = false)
  {
    keys.emplace_back(key, character, repeated);
    lubo_ui::update();
  }

  void type(const char *text)
  {
    for (; *text; ++text) press(Key::Character, *text);
  }

  void boot(bool cached = true)
  {
    if (cached) {
      chat_api::Message saved;
      saved.text = "Cached Papa message";
      saved.clientMessageId = "cached";
      saved.sequence = 100;
      saved.fromPapa = true;
      saved.authenticated = true;
      messages.push_back(saved);
    } else incoming = 0;
    lubo_ui::begin();
    lubo_ui::showInitialScreen();
    CHECK(page && !frames.empty());
  }

  const Drawn &last() { CHECK(!frames.empty()); return frames.back(); }

  void confirmSend()
  {
    pending = false;
    apiState = chat_api::State::Ready;
    ++sentCount;
    ++apiRevision;
    layoutDirty = true;
    if (!messages.empty()) messages.back().pending = false;
  }

  void receive(uint64_t sequence, bool bumpRevision = true)
  {
    incoming = sequence;
    if (bumpRevision) ++apiRevision;
    layoutDirty = true;
  }
}

namespace chat_keyboard
{
  bool read(Event &event)
  {
    if (fake::keys.empty()) return false;
    event = fake::keys.front();
    fake::keys.pop_front();
    return true;
  }
}

namespace chat_api
{
  State state() { return fake::apiState; }
  bool pending() { return fake::pending; }
  uint32_t sentCount() { return fake::sentCount; }
  uint32_t revision() { return fake::apiRevision; }
  uint64_t newestIncomingSequence() { return fake::incoming; }
  size_t messageCount() { return fake::messages.size(); }
  const Message &message(size_t index) { return fake::messages.at(index); }
  void retry() { ++fake::retries; }
  void setRestMode(bool resting) { fake::restRequests.push_back(resting); }
  bool send(const String &text)
  {
    fake::calls.emplace_back("send");
    fake::sendAttempts.emplace_back(text.c_str());
    if (!fake::acceptSend || fake::pending) return false;
    fake::pending = true;
    fake::apiState = State::Sending;
    ++fake::apiRevision;
    Message local;
    local.text = text;
    local.clientMessageId = "new-local";
    local.pending = true;
    local.authenticated = true;
    fake::messages.push_back(local);
    fake::layoutDirty = true;
    return true;
  }
}

namespace chat_wifi
{
  State state() { return fake::wifiState; }
  const String &message() { return fake::wifiMessage; }
  String ssid() { return fake::wifiSsid; }
  size_t networkCount() { return fake::networks.size(); }
  const Network &network(size_t index) { return fake::networks.at(index); }
  void scan()
  {
    ++fake::scans;
    fake::wifi(State::Scanning, "Searching");
  }
  bool connect(const String &ssid, const String &password)
  {
    fake::calls.emplace_back("connect");
    ++fake::connects;
    fake::requestedSsid = ssid;
    fake::requestedPassword = password;
    if (!fake::acceptConnect) {
      fake::wifiMessage = "Rejected";
      return false;
    }
    fake::wifiSsid = ssid;
    fake::wifi(State::Connecting, "Connecting");
    return true;
  }
}

namespace horse_assets
{
  uint16_t frameCount(horse_game::State) { return 4; }
}

namespace horse_game
{
  bool begin(uint32_t initialCarrots, const Clips &clips)
  {
    CHECK(initialCarrots == 800);
    CHECK(clips.wake == 4 && clips.idle == 4 && clips.eat == 4 && clips.happy == 4);
    CHECK(clips.frameMs == 500);
    fake::carrots = initialCarrots;
    fake::horseActive = fake::horsePaused = false;
    ++fake::horseRevision;
    return true;
  }
  void open(uint32_t)
  {
    ++fake::opens;
    fake::horseActive = true;
    fake::horsePaused = false;
    ++fake::horseRevision;
  }
  void close()
  {
    ++fake::closes;
    if (fake::horseActive) ++fake::horseRevision;
    fake::horseActive = fake::horsePaused = false;
  }
  void pause() { ++fake::pauses; if (fake::horseActive) fake::horsePaused = true; }
  void resume()
  {
    ++fake::resumes;
    if (fake::horseActive && fake::horsePaused) {
      fake::horsePaused = false;
      ++fake::horseRevision;
    }
  }
  void update(uint32_t) {}
  uint32_t revision() { return fake::horseRevision; }
  bool feed(uint32_t)
  {
    ++fake::feeds;
    if (!fake::horseActive || fake::horsePaused || fake::carrots == 0) return false;
    --fake::carrots;
    ++fake::horseRevision;
    return true;
  }
  void onFrameDisplayed(uint32_t now) { fake::frameAcks.push_back(now); }
}

namespace lubo_renderer
{
  void begin() { fake::calls.emplace_back("renderer-begin"); }
  bool updateChatLayout()
  {
    ++fake::layouts;
    fake::calls.emplace_back("layout");
    const bool dirty = fake::layoutDirty;
    fake::layoutDirty = false;
    return dirty;
  }
  bool scrollChat(int32_t delta)
  {
    fake::scrolls.push_back(delta);
    return fake::scrollChanges;
  }
  void followNewest() { ++fake::follows; fake::calls.emplace_back("follow"); }
  bool ready(uint32_t) { return fake::readyAllowed; }
  bool hasDrawn(lubo_ui::Screen screen) { return fake::hasFrame && fake::lastCompleted == screen; }
  DisplayResult draw(const FrameState &frame)
  {
    fake::page = &frame.page;
    fake::calls.emplace_back("draw");
    const bool horse = !frame.resting && frame.page.screen == lubo_ui::Screen::Game &&
        frame.page.gameNumber == 6 && fake::decodeHorse;
    testNow += fake::transferMs;
    const fake::Drawn snapshot{frame.page.screen, frame.page.gameNumber,
        frame.page.draft.text().c_str(), frame.page.draft.cursor(),
        frame.page.password.text().c_str(), frame.page.password.cursor(),
        frame.page.chatBadge.c_str(), frame.page.notice.c_str(), frame.page.chatNotice.c_str(),
        frame.resting, frame.unread, fake::completeDraw, horse, testNow};
    fake::frames.push_back(snapshot);
    if (fake::duringDraw) {
      auto callback = std::move(fake::duringDraw);
      fake::duringDraw = {};
      callback();
    }
    if (!fake::completeDraw) return {false, horse};
    fake::hasFrame = true;
    fake::lastCompleted = frame.page.screen;
    return {true, horse};
  }
}

static void checkStartupAndReconnect()
{
  fake::wifi(chat_wifi::State::Connecting, "Reconnecting saved WLAN");
  fake::boot();
  CHECK(fake::last().screen == fake::Screen::Connected);
  CHECK(!fake::last().unread && !fake::last().resting);
  CHECK(fake::last().badge.empty());
  fake::type("Keep");
  fake::press(fake::Key::Left);
  fake::wifi(chat_wifi::State::Connected, "Mit WLAN verbunden.");
  lubo_ui::update();
  CHECK(fake::page->draft.text() == "Keep" && fake::page->draft.cursor() == 3);
  CHECK(fake::page->selectedSsid == "Saved");
  const size_t count = fake::frames.size();
  lubo_ui::update();
  CHECK(fake::frames.size() == count); // An unchanged service does not repaint.
}

static void checkPendingAndNewDraft()
{
  fake::boot();
  fake::press(fake::Key::Enter);
  CHECK(fake::sendAttempts.empty());
  fake::type("First");
  fake::calls.clear();
  fake::press(fake::Key::Enter);
  CHECK(fake::pending && fake::last().draft.empty() && fake::last().cursor == 0);
  CHECK(fake::last().badge == "Sendet ...");
  CHECK(fake::sendAttempts.size() == 1 && fake::sendAttempts.back() == "First");
  size_t layoutPosition = fake::calls.size(), finalFollow = 0;
  for (size_t i = 0; i < fake::calls.size(); ++i) {
    if (fake::calls[i] == "layout") layoutPosition = i;
    if (fake::calls[i] == "follow") finalFollow = i;
  }
  CHECK(finalFollow > layoutPosition); // Bottom uses the newly inserted layout.
  fake::type("Next");
  fake::press(fake::Key::Left);
  fake::press(fake::Key::Enter);
  CHECK(fake::last().draft == "Next" && fake::last().cursor == 3);
  CHECK(fake::last().chatNotice == "Vorherige Nachricht wird noch gesendet.");
  fake::confirmSend();
  lubo_ui::update();
  CHECK(fake::last().draft == "Next" && fake::last().cursor == 3);
  fake::acceptSend = false;
  fake::apiState = chat_api::State::Offline;
  ++fake::apiRevision;
  fake::press(fake::Key::Enter);
  CHECK(fake::last().draft == "Next" && fake::last().cursor == 3);
  CHECK(fake::last().chatNotice == "Senden fehlgeschlagen.");
  CHECK(fake::last().badge == "Offline");
  const unsigned retries = fake::retries;
  fake::press(fake::Key::Tab);
  CHECK(fake::retries == retries + 1 && fake::last().chatNotice.empty());
  fake::press(fake::Key::Up);
  fake::press(fake::Key::Down);
  CHECK(fake::scrolls.size() == 2 && fake::scrolls[0] == -48 && fake::scrolls[1] == 48);
}

static void checkGameSurvivesWifi()
{
  fake::boot();
  fake::type("Draft");
  fake::press(fake::Key::F6);
  const unsigned opens = fake::opens, closes = fake::closes;
  const chat_wifi::State states[] = {chat_wifi::State::Scanning, chat_wifi::State::Selecting,
      chat_wifi::State::Connecting, chat_wifi::State::Error, chat_wifi::State::Connected};
  for (const auto state : states) {
    fake::wifi(state, "Changed in game");
    lubo_ui::update();
    CHECK(fake::page->screen == fake::Screen::Game && fake::page->gameNumber == 6);
    CHECK(fake::opens == opens && fake::closes == closes);
    CHECK(fake::page->draft.text() == "Draft");
  }
  const unsigned scans = fake::scans;
  fake::press(fake::Key::Escape);
  CHECK(fake::last().screen == fake::Screen::Connected && fake::scans == scans);
  CHECK(!fake::horseActive && fake::last().draft == "Draft");
  fake::press(fake::Key::Escape);
  CHECK(fake::scans == scans + 1 && fake::last().screen == fake::Screen::Scanning);
  fake::press(fake::Key::F1); // Function pages are available even during a scan.
  CHECK(fake::last().screen == fake::Screen::Game && fake::last().game == 1);
  CHECK(fake::opens == opens);
}

static void checkWakeConsumption()
{
  fake::boot();
  fake::press(fake::Key::F6);
  const uint32_t carrots = fake::carrots;
  testNow += lubo_activity::SleepTimer::kTimeoutMs;
  lubo_ui::update();
  CHECK(fake::last().resting && fake::horsePaused);
  CHECK(!fake::restRequests.empty() && fake::restRequests.back());
  fake::press(fake::Key::Character, ' ', true);
  CHECK(fake::last().resting && fake::feeds == 0); // A held key cannot wake.
  fake::press(fake::Key::Character, ' ');
  CHECK(!fake::last().resting && !fake::horsePaused && fake::feeds == 0);
  CHECK(!fake::restRequests.back());
  fake::press(fake::Key::Character, ' ', true);
  CHECK(fake::feeds == 0 && fake::carrots == carrots);
  fake::press(fake::Key::Character, ' ');
  CHECK(fake::feeds == 1 && fake::carrots == carrots - 1);
  fake::press(fake::Key::Character, ' ', true);
  CHECK(fake::feeds == 1);
  testNow += lubo_activity::SleepTimer::kTimeoutMs;
  lubo_ui::update();
  CHECK(fake::last().resting);
  fake::press(fake::Key::Activity); // Shift/Fn can wake without a page action.
  CHECK(!fake::last().resting && fake::feeds == 1);
  fake::press(fake::Key::Escape);
  CHECK(fake::last().screen == fake::Screen::Connected);
  testNow += lubo_activity::SleepTimer::kTimeoutMs;
  lubo_ui::update();
  CHECK(fake::last().resting);
  fake::press(fake::Key::Character, 'x');
  fake::press(fake::Key::Character, 'x', true);
  CHECK(fake::page->draft.empty());
  fake::press(fake::Key::Character, 'y');
  CHECK(fake::last().draft == "y");
}

static void checkInboxAndTransfer()
{
  fake::boot();
  CHECK(!fake::last().unread); // Cached history is an inbox baseline.
  fake::press(fake::Key::F1);
  fake::receive(101, false); // Inbox tracking precedes the API revision shortcut.
  lubo_ui::update();
  CHECK(fake::last().unread && fake::last().screen == fake::Screen::Game);
  fake::completeDraw = false;
  fake::press(fake::Key::Escape);
  CHECK(fake::last().screen == fake::Screen::Connected && fake::last().unread);
  const size_t failed = fake::frames.size();
  fake::readyAllowed = false;
  lubo_ui::update();
  CHECK(fake::frames.size() == failed);
  fake::readyAllowed = true;
  fake::completeDraw = true;
  lubo_ui::update(); // The failed frame must have kept the redraw request.
  CHECK(fake::frames.size() == failed + 1 && fake::last().completed);
  fake::press(fake::Key::F1);
  CHECK(!fake::last().unread);

  fake::receive(102);
  lubo_ui::update();
  CHECK(fake::last().unread);
  fake::duringDraw = [] { fake::receive(103); };
  fake::press(fake::Key::Escape); // 103 arrives while the 102 chat image transfers.
  fake::press(fake::Key::F1); // The next service sync must preserve the new alert.
  CHECK(fake::last().unread && fake::last().screen == fake::Screen::Game);
  fake::press(fake::Key::Escape);
  fake::press(fake::Key::F1);
  CHECK(!fake::last().unread);

  testNow += lubo_activity::SleepTimer::kTimeoutMs;
  lubo_ui::update();
  CHECK(fake::last().resting);
  fake::receive(104);
  lubo_ui::update();
  CHECK(fake::last().resting && fake::last().unread);
  CHECK(fake::restRequests.back()); // Network activity did not wake the device.
}

static void checkFrameAcknowledgement()
{
  fake::boot();
  CHECK(fake::frameAcks.empty());
  fake::transferMs = 2700;
  const uint32_t before = testNow;
  fake::press(fake::Key::F6);
  CHECK(fake::frameAcks.size() == 1);
  CHECK(fake::frameAcks.back() == before + 2700 && fake::frameAcks.back() == fake::last().finishedAt);
  fake::completeDraw = false;
  ++fake::horseRevision;
  lubo_ui::update();
  CHECK(fake::frameAcks.size() == 1); // Even a decoded horse on a failed transfer is not visible.
  fake::completeDraw = true;
  lubo_ui::update();
  CHECK(fake::frameAcks.size() == 2 && fake::frameAcks.back() == testNow);
  fake::decodeHorse = false;
  ++fake::horseRevision;
  lubo_ui::update();
  CHECK(fake::frameAcks.size() == 2); // Error text is no acknowledgement of a horse image.
  fake::decodeHorse = true;
  testNow += lubo_activity::SleepTimer::kTimeoutMs;
  lubo_ui::update();
  CHECK(fake::last().resting && fake::frameAcks.size() == 2);
}

static void checkPasswordAndDraft()
{
  fake::boot();
  fake::type("Keep");
  fake::press(fake::Key::Left);
  fake::press(fake::Key::Escape);
  fake::wifi(chat_wifi::State::Selecting, "Choose WLAN");
  lubo_ui::update();
  fake::press(fake::Key::Enter);
  CHECK(fake::last().screen == fake::Screen::Password);
  fake::type("secret123");
  fake::press(fake::Key::Left);
  fake::press(fake::Key::Backspace);
  CHECK(fake::last().password == "secret13" && fake::last().passwordCursor == 7);
  fake::calls.clear();
  fake::press(fake::Key::Enter);
  CHECK(fake::connects == 1 && fake::requestedSsid == "Private" && fake::requestedPassword == "secret13");
  CHECK(fake::calls.size() >= 2 && fake::calls[0] == "draw" && fake::calls[1] == "connect");
  CHECK(fake::last().screen == fake::Screen::Connecting);
  fake::wifi(chat_wifi::State::Error, "Wrong password");
  lubo_ui::update();
  CHECK(fake::last().screen == fake::Screen::Password && fake::last().password == "secret13");
  CHECK(fake::page->draft.text() == "Keep" && fake::page->draft.cursor() == 3);
  fake::press(fake::Key::Escape);
  CHECK(fake::last().screen == fake::Screen::Networks && fake::page->password.empty());
  fake::wifi(chat_wifi::State::Connected, "Mit WLAN verbunden.");
  lubo_ui::update();
  CHECK(fake::last().screen == fake::Screen::Connected && fake::last().draft == "Keep" && fake::last().cursor == 3);
  CHECK(fake::page->password.empty());
}

static void checkScanningCommit()
{
  fake::wifi(chat_wifi::State::Scanning, "First scan status");
  fake::completeDraw = false;
  fake::boot(false);
  const size_t initial = fake::frames.size();
  fake::completeDraw = true;
  fake::wifi(chat_wifi::State::Scanning, "Later scan status");
  lubo_ui::update();
  CHECK(fake::frames.size() == initial + 1 && fake::hasFrame);
  const size_t completed = fake::frames.size();
  fake::wifi(chat_wifi::State::Scanning, "Another scan status");
  lubo_ui::update();
  CHECK(fake::frames.size() == completed); // An already visible scan picture is not repainted for status churn.
  fake::press(fake::Key::F6);
  CHECK(fake::last().screen == fake::Screen::Game && fake::last().game == 6);
}

static void checkWaitingPictureRetry()
{
  fake::boot();
  fake::press(fake::Key::Escape);
  fake::wifi(chat_wifi::State::Selecting, "Choose WLAN");
  lubo_ui::update();
  fake::press(fake::Key::Enter);
  fake::type("secret12");
  CHECK(fake::last().screen == fake::Screen::Password);
  const size_t before = fake::frames.size();
  // connectSelected() requests a frame directly, outside the regular ready()
  // gate. A real failed transfer then makes the renderer temporarily unready.
  fake::readyAllowed = false;
  fake::completeDraw = false;
  fake::press(fake::Key::Enter);
  CHECK(fake::frames.size() == before + 1 && fake::connects == 1);
  CHECK(fake::last().screen == fake::Screen::Connecting && !fake::last().completed);
  // connectSelected already observed Connecting, so no later WLAN transition
  // will rescue a lost redraw request. The controller must keep it itself.
  fake::completeDraw = true;
  fake::readyAllowed = true;
  lubo_ui::update();
  CHECK(fake::frames.size() == before + 2 && fake::last().completed);
}

int main(int argc, char **argv)
{
  CHECK(argc == 2);
  const char *scenario = argv[1];
  if (std::strcmp(scenario, "startup") == 0) checkStartupAndReconnect();
  else if (std::strcmp(scenario, "pending") == 0) checkPendingAndNewDraft();
  else if (std::strcmp(scenario, "game-wifi") == 0) checkGameSurvivesWifi();
  else if (std::strcmp(scenario, "wake") == 0) checkWakeConsumption();
  else if (std::strcmp(scenario, "inbox") == 0) checkInboxAndTransfer();
  else if (std::strcmp(scenario, "frame") == 0) checkFrameAcknowledgement();
  else if (std::strcmp(scenario, "password") == 0) checkPasswordAndDraft();
  else if (std::strcmp(scenario, "scan") == 0) checkScanningCommit();
  else if (std::strcmp(scenario, "wait-retry") == 0) checkWaitingPictureRetry();
  else { std::fprintf(stderr, "Unknown scenario: %s\n", scenario); return 2; }
  std::printf("PASS: UI controller %s\n", scenario);
  return 0;
}
