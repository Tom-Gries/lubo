#include "lubo_ui.h"
#include "lubo_ui_state.h"
#include "lubo_renderer.h"
#include "lubo_activity.h"
#include "chat_keyboard.h"
#include "chat_wifi.h"
#include "horse_game.h"
#include "horse_assets.h"

namespace
{
  using lubo_ui::Screen;
  lubo_ui::PageState page;
  // Test phase: change to 5 only when the finished version is requested.
  constexpr uint32_t kHorseStartingCarrots = 800;
  uint32_t observedHorseRevision = 0;
  chat_wifi::State observedState = chat_wifi::State::Error;
  String observedMessage;
  bool selectedOpen = false;
  bool ownConnectionAttempt = false;
  bool redraw = true;
  lubo_activity::SleepTimer activity;
  lubo_activity::InboxTracker inbox;
  bool hasObservedApi = false;
  uint32_t observedApiRevision = 0;
  uint32_t observedSentCount = 0;
  String observedChatBadge;

  String chatBadge()
  {
    switch (chat_api::state())
    {
      case chat_api::State::NotConfigured: return "Einrichtung fehlt";
      case chat_api::State::Offline: return "Offline";
      case chat_api::State::Connecting: return "Verbinden ...";
      case chat_api::State::Error: return chat_api::pending() ? "Senden wartet" : "Verbindung pruefen";
      default: return chat_api::pending() ? "Sendet ..." : "";
    }
  }

  void drawScreen()
  {
    const uint64_t incomingDrawnThrough = inbox.latest();
    const lubo_renderer::FrameState frame{page, activity.sleeping(), inbox.unread()};
    const auto result = lubo_renderer::draw(frame);
    if (!result.completed)
    {
      redraw = true;
      return;
    }
    if (result.horseFrameDrawn)
    {
      horse_game::onFrameDisplayed(millis());
      observedHorseRevision = horse_game::revision();
    }
    if (!frame.resting && page.screen == Screen::Connected)
      inbox.acknowledge(incomingDrawnThrough);
    redraw = false;
  }

  void syncApi()
  {
    const bool hadUnread = inbox.unread();
    inbox.observe(chat_api::newestIncomingSequence());
    if (hadUnread != inbox.unread() && (activity.sleeping() || page.screen == Screen::Game))
      redraw = true;
    if (hasObservedApi && observedApiRevision == chat_api::revision() &&
        observedSentCount == chat_api::sentCount()) return;
    const String badge = chatBadge();
    bool changed = !hasObservedApi || observedChatBadge != badge;
    hasObservedApi = true;
    observedApiRevision = chat_api::revision();
    observedChatBadge = badge;
    page.chatBadge = badge;
    if (observedSentCount != chat_api::sentCount())
    {
      observedSentCount = chat_api::sentCount();
      changed = true;
    }
    const bool layoutChanged = lubo_renderer::updateChatLayout();
    changed = changed || layoutChanged;
    if (!activity.sleeping() && page.screen == Screen::Connected && changed) redraw = true;
  }

  void syncHorse()
  {
    if (observedHorseRevision == horse_game::revision()) return;
    observedHorseRevision = horse_game::revision();
    if (!activity.sleeping() && page.screen == Screen::Game && page.gameNumber == 6) redraw = true;
  }

  void handleChatKey(const chat_keyboard::Event &event)
  {
    using chat_keyboard::Key;
    if (event.key == Key::Tab)
    {
      page.chatNotice = "";
      chat_api::retry();
      redraw = true;
      return;
    }
    if (event.key == Key::Up || event.key == Key::Down)
    {
      if (lubo_renderer::scrollChat(event.key == Key::Up ? -48 : 48)) redraw = true;
      return;
    }
    if (event.key == Key::Character)
    {
      if (page.draft.full()) page.chatNotice = "Nachricht ist voll.";
      else if (page.draft.insert(event.character)) page.chatNotice = "";
    }
    else if (event.key == Key::Backspace)
    {
      page.draft.backspace();
      page.chatNotice = "";
    }
    else if (event.key == Key::Left) page.draft.moveLeft();
    else if (event.key == Key::Right) page.draft.moveRight();
    else if (event.key == Key::Enter)
    {
      if (page.draft.empty()) return;
      if (chat_api::send(page.draft.text()))
      {
        page.draft.clear();
        page.chatNotice = "";
        syncApi();
        lubo_renderer::followNewest();
      }
      else page.chatNotice = chat_api::pending() ? "Vorherige Nachricht wird noch gesendet." : "Senden fehlgeschlagen.";
    }
    else return;
    redraw = true;
  }

  void syncWifi()
  {
    const chat_wifi::State state = chat_wifi::state();
    if (state == observedState && observedMessage == chat_wifi::message()) return;
    const chat_wifi::State previous = observedState;
    const bool gameVisible = page.screen == Screen::Game;
    observedState = state;
    observedMessage = chat_wifi::message();
    switch (state)
    {
      case chat_wifi::State::Scanning:
        page.screen = Screen::Scanning;
        page.selected = 0;
        page.notice = "";
        ownConnectionAttempt = false;
        break;
      case chat_wifi::State::Selecting:
        if (previous != state)
        {
          page.screen = Screen::Networks;
          page.selected = 0;
        }
        page.notice = observedMessage;
        break;
      case chat_wifi::State::Connecting:
        // Automatic reconnects keep the saved conversation visible.
        // Explicit WLAN selection still uses the connection waiting page.screen.
        page.screen = chat_api::messageCount() > 0 && !ownConnectionAttempt ?
            Screen::Connected : Screen::Connecting;
        page.selectedSsid = chat_wifi::ssid();
        page.notice = "";
        if (previous == chat_wifi::State::Connected) ownConnectionAttempt = false;
        break;
      case chat_wifi::State::Connected:
        page.screen = Screen::Connected;
        page.selectedSsid = chat_wifi::ssid();
        page.password.clear();

        page.notice = observedMessage == "Mit WLAN verbunden." ? "" : observedMessage;
        ownConnectionAttempt = false;
        break;
      case chat_wifi::State::Error:
        page.screen = previous == chat_wifi::State::Connecting && ownConnectionAttempt && !selectedOpen ?
            Screen::Password : Screen::Networks;
        page.notice = observedMessage;
        ownConnectionAttempt = false;
        break;
    }
    if (gameVisible)
    {
      page.screen = Screen::Game;
      return;
    }
    if (activity.sleeping()) return;
    // Das bereits sichtbare Suchbild nicht noch einmal zeichnen, nur weil der
    // WLAN-Treiber jetzt ebenfalls den Zustand Scanning meldet.
    if (page.screen != Screen::Scanning || !lubo_renderer::hasDrawn(page.screen))
      redraw = true;
  }

  void searchNetworks()
  {
    page.password.clear();

    page.selected = 0;
    page.selectedSsid = "";
    chat_wifi::scan();
    syncWifi();
  }

  void connectSelected()
  {
    // Das Wartebild zuerst wirklich auf das E-Ink-Display uebertragen.
    page.screen = Screen::Connecting;
    page.notice = "";
    drawScreen();
    if (chat_wifi::connect(page.selectedSsid, page.password.text()))
    {
      ownConnectionAttempt = true;
      observedState = chat_wifi::State::Connecting;
      observedMessage = chat_wifi::message();
    }
    else
    {
      page.screen = selectedOpen ? Screen::Networks : Screen::Password;
      page.notice = chat_wifi::message();
      observedMessage = page.notice;
      redraw = true;
    }
  }

  void handleKey(const chat_keyboard::Event &event)
  {
    using chat_keyboard::Key;
    const bool wasResting = activity.sleeping();
    if (activity.onKey(millis(), event.repeated))
    {
      if (wasResting && !activity.sleeping())
      {
        chat_api::setRestMode(false);
        horse_game::resume();
        redraw = true;
        Serial.println("Display rest: wake.");
      }
      return; // The wake press and its held-key repeats perform no chat/game action.
    }
    if (event.key == Key::Activity) return;
    uint8_t requestedGame = 0;
    switch (event.key)
    {
      case Key::F1: requestedGame = 1; break;
      case Key::F2: requestedGame = 2; break;
      case Key::F3: requestedGame = 3; break;
      case Key::F4: requestedGame = 4; break;
      case Key::F5: requestedGame = 5; break;
      case Key::F6: requestedGame = 6; break;
      default: break;
    }
    if (requestedGame)
    {
      if (page.screen != Screen::Game || page.gameNumber != requestedGame)
      {
        horse_game::close();
        page.gameNumber = requestedGame;
        page.screen = Screen::Game;
        if (page.gameNumber == 6) horse_game::open(millis());
        redraw = true;
      }
      return;
    }
    if (page.screen == Screen::Game)
    {
      if (event.key == Key::Escape)
      {
        horse_game::close();
        page.screen = Screen::Connected;
        redraw = true;
      }
      else if (page.gameNumber == 6 && event.key == Key::Character &&
               event.character == ' ' && !event.repeated)
      {
        if (horse_game::feed(millis())) redraw = true;
      }
      return;
    }
    if (page.screen == Screen::Scanning) return;
    if (event.key == Key::Escape)
    {
      if (page.screen == Screen::Password)
      {
        page.password.clear();

        page.notice = "";
        page.screen = Screen::Networks;
        redraw = true;
      }
      else searchNetworks();
      return;
    }
    if (page.screen == Screen::Connecting) return;
    if (page.screen == Screen::Connected) { handleChatKey(event); return; }
    if (page.screen == Screen::Networks)
    {
      const size_t count = chat_wifi::networkCount();
      if (event.key == Key::Up) page.selected = page.selected == 0 ? count : page.selected - 1;
      else if (event.key == Key::Down) page.selected = (page.selected + 1) % (count + 1);
      else if (event.key == Key::Enter)
      {
        if (page.selected == count) { searchNetworks(); return; }
        const chat_wifi::Network &network = chat_wifi::network(page.selected);
        if (!network.supported)
          page.notice = "Dieses WLAN wird nicht unterstuetzt. Anderes WLAN waehlen.";
        else
        {
          page.selectedSsid = network.ssid;
          selectedOpen = network.open;
          page.password.clear();

          page.notice = "";
          if (selectedOpen) { connectSelected(); return; }
          page.screen = Screen::Password;
        }
      }
      else return;
      redraw = true;
    }
    else if (page.screen == Screen::Password)
    {
      if (event.key == Key::Character)
      {
        if (page.password.full()) page.notice = "Maximal 64 Zeichen.";
        else
        {
          page.password.insert(event.character);
          page.notice = "";
        }
      }
      else if (event.key == Key::Backspace)
      {
        page.password.backspace();
        page.notice = "";
      }
      else if (event.key == Key::Left) page.password.moveLeft();
      else if (event.key == Key::Right) page.password.moveRight();
      else if (event.key == Key::Enter) { connectSelected(); return; }
      else return;
      redraw = true;
    }
  }


}

namespace lubo_ui
{
  void begin()
  {
    activity.begin(millis());
    lubo_renderer::begin();
    const horse_game::Clips horseClips(
        horse_assets::frameCount(horse_game::State::Wake),
        horse_assets::frameCount(horse_game::State::Idle),
        horse_assets::frameCount(horse_game::State::Eat),
        horse_assets::frameCount(horse_game::State::Happy), 500);
    if (!horse_game::begin(kHorseStartingCarrots, horseClips))
      Serial.println("Horse game: wallet unavailable.");
  }

  void showInitialScreen()
  {
    inbox.begin(chat_api::newestIncomingSequence());
    syncWifi();
    syncApi();
    drawScreen();
  }

  void update()
  {
    syncWifi();
    syncApi();
    chat_keyboard::Event event;
    while (chat_keyboard::read(event)) handleKey(event);
    if (activity.update(millis()))
    {
      chat_api::setRestMode(true);
      horse_game::pause();
      redraw = true;
      Serial.println("Display rest: sleep.");
    }
    horse_game::update(millis());
    syncHorse();
    if (redraw && lubo_renderer::ready(millis())) drawScreen();
  }
}
