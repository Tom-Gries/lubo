#include "lubo_renderer.h"

#include <GxEPD2_BW.h>
#include <SPI.h>
#include <Fonts/FreeSans9pt7b.h>
#include <algorithm>
#include <vector>
#include "horse_game.h"
#include "horse_assets.h"
#include "chat_wifi.h"
#include "lubo_display.h"
#include "rest_image.h"

namespace
{
  using lubo_ui::Screen;
  using lubo_ui::PageState;
  using lubo_renderer::DisplayResult;
  // Die bestaetigte Verkabelung beibehalten.
  // Display: CS=27, DC=26, RST=25, BUSY=33; SCK=18, MOSI=23.
  GxEPD2_BW<LuBoDisplayPanel, 300> display(
      LuBoDisplayPanel(27, 26, 25, 33));
  alignas(4) uint8_t horseBitmap[horse_assets::kBitmapBytes];
  unsigned partialRefreshes = 0;
  constexpr unsigned kStandardRefreshLimit = 20;
  constexpr unsigned kHorseRefreshLimit = 120;
  Screen lastDrawnScreen = Screen::Scanning;
  bool hasDrawnScreen = false;
  bool lastDrawnRest = false;
  uint32_t displayRetryAt = 0;
  int32_t chatScroll = 0;
  int32_t chatHeight = 0;
  bool followNewestMessage = true;
  constexpr int32_t kChatTop = 40;
  constexpr int32_t kChatBottom = 232;
  constexpr int32_t kChatViewHeight = kChatBottom - kChatTop;
  constexpr int16_t kBubbleMaxTextWidth = 300;
  constexpr int16_t kChatLineHeight = 20;
  constexpr int16_t kBubblePadding = 8;
  constexpr int16_t kBubbleGap = 8;
  constexpr int16_t kComposerTop = 244;
  constexpr int16_t kComposerTextWidth = 360;
  struct ChatBubble
  {
    size_t index;
    String clientMessageId;
    uint64_t sequence;
    bool pending;
    bool authenticated;
    bool fromPapa;
    int32_t top;
    int32_t height;
    int16_t width;
  };
  std::vector<ChatBubble> chatBubbles;

  void initDisplay()
  {
    // Das erste Bild wird unten explizit vollstaendig aktualisiert. Dadurch
    // entfaellt der zusaetzliche implizite Weiss-Refresh vor dem ersten Bild.
    display.init(115200, false, 2, false);
    display.epd2.selectFastFullUpdate(false);
    display.setRotation(0);
    display.setTextWrap(false);
  }

  String visibleName(String name, size_t limit, bool preserveNewlines = false)
  {
    // Nur die Anzeige vereinfachen; der echte WLAN-Name bleibt erhalten.
    name.replace("ä", "ae"); name.replace("ö", "oe"); name.replace("ü", "ue");
    name.replace("Ä", "Ae"); name.replace("Ö", "Oe"); name.replace("Ü", "Ue");
    name.replace("ß", "ss");
    for (size_t i = 0; i < name.length(); ++i)
      if (!(preserveNewlines && name[i] == '\n') &&
          (static_cast<uint8_t>(name[i]) < 32 || static_cast<uint8_t>(name[i]) > 126))
        name.setCharAt(i, '?');
    if (name.length() > limit) name = name.substring(0, limit - 3) + "...";
    return name;
  }

  void text(int x, int y, int size, const String &value)
  {
    display.setFont(nullptr);
    display.setTextSize(size);
    display.setCursor(x, y);
    display.print(value);
  }

  void drawNotice(int y, const PageState &view)
  {
    text(12, y, 1, view.notice.substring(0, 62));
    text(12, y + 12, 1, view.notice.substring(62, 124));
  }

  String readableMessage(const chat_api::Message &message)
  {
    if (!message.authenticated) return "Nachricht nicht lesbar.";
    String value = message.text;
    value.replace("\r", "");
    value.replace("\t", "  ");
    return visibleName(value, 16385, true);
  }

  int16_t characterWidth(char value)
  {
    const uint8_t c = value >= 32 && value <= 126 ? value : '?';
    return pgm_read_byte(&FreeSans9pt7bGlyphs[c - 32].xAdvance);
  }

  int16_t chatTextWidth(const String &value, size_t first, size_t last)
  {
    int16_t width = 0;
    for (size_t i = first; i < last; ++i) width += characterWidth(value[i]);
    return width;
  }

  struct ChatLine { size_t first; size_t last; size_t next; int16_t width; };

  ChatLine nextChatLine(const String &value, size_t offset, int16_t maxWidth, bool words = true)
  {
    const size_t first = offset;
    size_t lastSpace = first;
    int16_t width = 0;
    while (offset < value.length() && value[offset] != '\n')
    {
      const int16_t advance = characterWidth(value[offset]);
      if (offset > first && width + advance > maxWidth) break;
      if (value[offset] == ' ') lastSpace = offset;
      width += advance;
      ++offset;
    }
    size_t last = offset;
    size_t next = offset;
    if (offset < value.length() && value[offset] == '\n') ++next;
    else if (words && offset < value.length() && lastSpace > first)
    {
      last = lastSpace;
      next = lastSpace + 1;
      while (next < value.length() && value[next] == ' ') ++next;
    }
    return {first, last, next, chatTextWidth(value, first, last)};
  }

  void chatText(int16_t x, int16_t baseline, const String &value)
  {
    display.setFont(&FreeSans9pt7b);
    display.setTextSize(1);
    display.setCursor(x, baseline);
    display.print(value);
  }

  int32_t maxChatScroll() { return std::max<int32_t>(0, chatHeight - kChatViewHeight); }

  bool rebuildChatLayout()
  {
    const size_t count = chat_api::messageCount();
    bool changed = count != chatBubbles.size();
    for (size_t i = 0; i < count && !changed; ++i)
    {
      const auto &message = chat_api::message(i);
      const auto &bubble = chatBubbles[i];
      changed = bubble.clientMessageId != message.clientMessageId || bubble.sequence != message.sequence ||
                bubble.pending != message.pending || bubble.authenticated != message.authenticated ||
                bubble.fromPapa != message.fromPapa;
    }
    if (!changed) return false;

    String anchor;
    bool anchorFromPapa = false;
    int32_t anchorOffset = 0;
    for (const auto &bubble : chatBubbles)
    {
      if (bubble.top + bubble.height > chatScroll)
      {
        anchor = bubble.clientMessageId;
        anchorFromPapa = bubble.fromPapa;
        anchorOffset = chatScroll - bubble.top;
        break;
      }
    }
    chatBubbles.clear();
    chatBubbles.reserve(count);
    chatHeight = 0;
    for (size_t i = 0; i < count; ++i)
    {
      const auto &message = chat_api::message(i);
      const String value = readableMessage(message);
      size_t offset = 0;
      int32_t lines = 0;
      int16_t widest = 0;
      while (offset < value.length())
      {
        const auto line = nextChatLine(value, offset, kBubbleMaxTextWidth);
        widest = std::max(widest, line.width);
        offset = line.next;
        ++lines;
      }
      const int32_t height = std::max<int32_t>(1, lines) * kChatLineHeight + 2 * kBubblePadding;
      chatBubbles.push_back({i, message.clientMessageId, message.sequence, message.pending,
                             message.authenticated, message.fromPapa, chatHeight, height,
                             std::max<int16_t>(40, widest + 2 * kBubblePadding)});
      chatHeight += height + kBubbleGap;
    }
    if (count) chatHeight -= kBubbleGap;
    if (followNewestMessage) chatScroll = maxChatScroll();
    else
    {
      chatScroll = 0;
      for (const auto &bubble : chatBubbles)
        if (bubble.clientMessageId == anchor && bubble.fromPapa == anchorFromPapa)
        { chatScroll = bubble.top + anchorOffset; break; }
      chatScroll = std::max<int32_t>(0, std::min(chatScroll, maxChatScroll()));
    }
    return true;
  }

  // Clip every border row explicitly: GxEPD2's partial window changes buffer layout.
  void drawBubbleBorder(int16_t x, int32_t top, int16_t width, int32_t height)
  {
    const int32_t first = std::max<int32_t>(kChatTop, top);
    const int32_t last = std::min<int32_t>(kChatBottom, top + height);
    constexpr uint8_t corner[] = {5, 3, 2, 1, 1};
    for (int32_t y = first; y < last; ++y)
    {
      const int32_t edge = std::min(y - top, top + height - 1 - y);
      const int16_t inset = edge < 5 ? corner[edge] : 0;
      if (edge == 0) display.drawFastHLine(x + inset, y, width - 2 * inset, GxEPD_BLACK);
      else
      {
        display.drawPixel(x + inset, y, GxEPD_BLACK);
        display.drawPixel(x + width - 1 - inset, y, GxEPD_BLACK);
      }
    }
  }

  void drawComposer(const PageState &view)
  {
    display.drawRoundRect(12, kComposerTop, 376, 44, 6, GxEPD_BLACK);
    if (view.draft.empty())
    {
      chatText(20, 271, "Nachricht ...");
      return;
    }
    size_t cursorRow = 0;
    ChatLine cursorLine{};
    size_t offset = 0;
    while (offset < view.draft.text().length())
    {
      cursorLine = nextChatLine(view.draft.text(), offset, kComposerTextWidth, false);
      if (view.draft.cursor() < cursorLine.next || cursorLine.next == view.draft.text().length()) break;
      offset = cursorLine.next;
      ++cursorRow;
    }
    const size_t firstRow = cursorRow > 0 ? cursorRow - 1 : 0;
    offset = 0;
    size_t row = 0;
    while (offset < view.draft.text().length() && row < firstRow + 2)
    {
      const auto line = nextChatLine(view.draft.text(), offset, kComposerTextWidth, false);
      if (row >= firstRow)
        chatText(20, 263 + (row - firstRow) * 18, view.draft.text().substring(line.first, line.last));
      offset = line.next;
      ++row;
    }
    const int16_t x = 20 + chatTextWidth(view.draft.text(), cursorLine.first, std::min(view.draft.cursor(), cursorLine.last));
    display.drawFastVLine(x, 249 + (cursorRow - firstRow) * 18, 17, GxEPD_BLACK);
  }

  void drawChat(const PageState &view)
  {
    text(12, 10, 2, "LuBo");
    const String &badge = view.chatBadge;
    if (!badge.isEmpty()) text(388 - badge.length() * 6, 16, 1, badge);
    display.drawFastHLine(12, 32, 376, GxEPD_BLACK);
    if (chatBubbles.empty()) chatText(20, 132, "Schreib Papa eine Nachricht.");
    const int32_t origin = chatHeight < kChatViewHeight ? kChatBottom - chatHeight : kChatTop - chatScroll;
    for (const auto &bubble : chatBubbles)
    {
      const int32_t top = origin + bubble.top;
      if (top >= kChatBottom || top + bubble.height <= kChatTop) continue;
      const int16_t x = bubble.fromPapa ? 12 : 388 - bubble.width;
      drawBubbleBorder(x, top, bubble.width, bubble.height);
      const String value = readableMessage(chat_api::message(bubble.index));
      size_t offset = 0;
      int32_t baseline = top + kBubblePadding + 14;
      while (offset < value.length() && baseline + 4 < kChatBottom)
      {
        const auto line = nextChatLine(value, offset, kBubbleMaxTextWidth);
        if (baseline - 14 >= kChatTop)
          chatText(x + kBubblePadding, baseline, value.substring(line.first, line.last));
        offset = line.next;
        baseline += kChatLineHeight;
      }
      const int32_t dotsY = top + bubble.height - 4;
      if (bubble.pending && dotsY >= kChatTop && dotsY < kChatBottom)
        for (int16_t dx : {18, 14, 10}) display.drawPixel(x + bubble.width - dx, dotsY, GxEPD_BLACK);
    }
    if (chatScroll > 0)
    {
      display.drawLine(391, 45, 394, 42, GxEPD_BLACK);
      display.drawLine(394, 42, 397, 45, GxEPD_BLACK);
    }
    if (chatScroll < maxChatScroll())
    {
      display.drawLine(391, 226, 394, 229, GxEPD_BLACK);
      display.drawLine(394, 229, 397, 226, GxEPD_BLACK);
    }
    if (!view.chatNotice.isEmpty()) text(12, 234, 1, visibleName(view.chatNotice, 62));
    drawComposer(view);
    display.setFont(nullptr);
    display.setTextSize(1);
  }

  bool drawHorseGame()
  {
    const bool decoded = horse_assets::decode(horse_game::state(), horse_game::frameIndex(),
                                             horseBitmap, sizeof(horseBitmap));
    if (decoded)
      display.drawBitmap(0, 0, horseBitmap, horse_assets::kWidth, horse_assets::kHeight,
                         GxEPD_BLACK, GxEPD_WHITE);
    else text(12, 130, 1, "Pferdebild konnte nicht geladen werden.");

    const String count = horse_game::storageAvailable() ? String(horse_game::carrots()) : "?";
    const int16_t width = 24 + count.length() * 12;
    const int16_t x = 390 - width;
    display.fillRect(x - 4, 4, width + 8, 24, GxEPD_WHITE);
    // Small monochrome carrot icon; the counter is the only game HUD.
    display.drawTriangle(x + 2, 24, x + 7, 11, x + 15, 17, GxEPD_BLACK);
    display.drawLine(x + 10, 12, x + 11, 6, GxEPD_BLACK);
    display.drawLine(x + 12, 14, x + 18, 8, GxEPD_BLACK);
    display.drawFastHLine(x + 13, 15, 7, GxEPD_BLACK);
    text(x + 24, 8, 2, count);
    return decoded;
  }

  void drawRestScreen()
  {
    display.drawBitmap((400 - rest_image::kWidth) / 2, 22, rest_image::kBitmap,
                       rest_image::kWidth, rest_image::kHeight, GxEPD_BLACK, GxEPD_WHITE);
    // The built-in pixel font has a real umlaut in CP437; print one glyph,
    // rather than treating the two UTF-8 bytes as two characters.
    display.cp437(true);
    const String prompt = String("Dr") + static_cast<char>(0x81) + "cke eine Taste um den";
    const String secondLine = "LuBo aufzuwecken.";
    text((400 - prompt.length() * 12) / 2, 230, 2, prompt);
    text((400 - secondLine.length() * 12) / 2, 254, 2, secondLine);
    display.cp437(false);
  }

  void drawNewMessageIcon()
  {
    display.fillRect(5, 5, 36, 28, GxEPD_WHITE);
    display.drawRect(10, 11, 26, 18, GxEPD_BLACK);
    display.drawLine(10, 11, 23, 21, GxEPD_BLACK);
    display.drawLine(35, 11, 23, 21, GxEPD_BLACK);
    display.drawLine(10, 28, 19, 19, GxEPD_BLACK);
    display.drawLine(35, 28, 27, 19, GxEPD_BLACK);
  }

  DisplayResult drawFrame(const lubo_renderer::FrameState &frame)
  {
    const PageState &view = frame.page;
    const bool resting = frame.resting;
    bool horseFrameDrawn = false;
    display.fillScreen(GxEPD_WHITE);
    display.setTextColor(GxEPD_BLACK);
    if (!resting && view.screen != Screen::Connected && view.screen != Screen::Game)
    {
      text(12, 12, 2, "LuBo - WLAN");
      display.drawFastHLine(12, 36, 376, GxEPD_BLACK);
    }

    if (resting)
    {
      drawRestScreen();
    }
    else if (view.screen == Screen::Scanning)
    {
      text(12, 80, 2, "WLANs werden gesucht ...");
      text(12, 120, 1, "Bitte kurz warten.");
    }
    else if (view.screen == Screen::Networks)
    {
      const size_t count = chat_wifi::networkCount();
      const size_t first = (view.selected / 5) * 5;
      for (size_t row = 0; row < 5 && first + row < count + 1; ++row)
      {
        const size_t index = first + row;
        const int y = 52 + row * 32;
        if (index == view.selected)
        {
          display.fillRect(8, y - 5, 384, 28, GxEPD_BLACK);
          display.setTextColor(GxEPD_WHITE);
        }
        else display.setTextColor(GxEPD_BLACK);
        String name = "Erneut suchen";
        if (index < count)
        {
          const chat_wifi::Network &network = chat_wifi::network(index);
          name = visibleName(network.ssid, 27);
          if (!network.supported) name = "! " + name;
        }
        text(16, y, 2, (index == view.selected ? "> " : "  ") + name);
      }
      display.setTextColor(GxEPD_BLACK);
      drawNotice(216, view);
      text(12, 252, 1, "Pfeil hoch/runter: WLAN waehlen");
      text(12, 272, 1, "Enter: bestaetigen     Esc: erneut suchen");
    }
    else if (view.screen == Screen::Password)
    {
      text(12, 52, 2, visibleName(view.selectedSsid, 30));
      text(12, 90, 2, "Passwort eingeben:");
      display.drawRect(12, 120, 376, 48, GxEPD_BLACK);
      const size_t offset = view.password.cursor() > 27 ? view.password.cursor() - 27 : 0;
      String masked;
      for (size_t i = offset; i < view.password.text().length() && i < offset + 28; ++i)
        masked += '*';
      text(22, 132, 2, masked);
      display.drawFastHLine(22 + (view.password.cursor() - offset) * 12, 151, 10, GxEPD_BLACK);
      drawNotice(184, view);
      text(12, 228, 1, "Enter: verbinden       Esc: zurueck");
      text(12, 248, 1, "Links/rechts: Cursor   Backspace: loeschen");
      text(12, 272, 1, "Shift links/rechts: naechstes Zeichen gross");
    }
    else if (view.screen == Screen::Connecting)
    {
      text(12, 76, 2, "LuBo versucht sich");
      text(12, 104, 2, "mit dem Router");
      text(12, 132, 2, "zu verbinden");
      text(12, 192, 1, visibleName(view.selectedSsid, 60));
      text(12, 224, 1, "Bitte warten ...");
      text(12, 272, 1, "Esc: abbrechen");
    }
    else if (view.screen == Screen::Connected)
    {
      drawChat(view);
    }
    else if (view.screen == Screen::Game)
    {
      if (view.gameNumber == 6) horseFrameDrawn = drawHorseGame();
      else text(frame.unread ? 52 : 12, 12, 2, String("LuBo- Spiel ") + String(view.gameNumber));
    }
    if (frame.unread && (resting || view.screen == Screen::Game)) drawNewMessageIcon();

    const bool horseVisible = !resting && view.screen == Screen::Game && view.gameNumber == 6;
    const unsigned refreshLimit = horseVisible ? kHorseRefreshLimit : kStandardRefreshLimit;
    // Continuous animation reached the chat's 20-frame cleaning interval in
    // seconds. Clean less often, at a neutral pose, without interrupting eating.
    const bool readyToClean = !horseVisible ||
        (horse_game::state() == horse_game::State::Idle && horse_game::frameIndex() == 0);
    bool fullRefresh = !hasDrawnScreen || resting != lastDrawnRest ||
        (!resting && view.screen != lastDrawnScreen) ||
        (partialRefreshes >= refreshLimit && readyToClean);
    Serial.printf("Display frame: screen=%u, networks=%u, full=%u, busy=%d\n",
                  static_cast<unsigned>(view.screen), static_cast<unsigned>(chat_wifi::networkCount()),
                  fullRefresh, digitalRead(33));
    display.display(!fullRefresh);
    if (digitalRead(33) == HIGH)
    {
      // GxEPD2 meldet einen Busy-Timeout nur seriell. Den gleichen Zeichenpuffer
      // nach Hardware-Reset einmal erneut als Vollbild uebertragen.
      Serial.println("Display busy timeout: reset and full refresh.");
      initDisplay();
      fullRefresh = true;
      display.display(false);
      if (digitalRead(33) == HIGH)
      {
        Serial.println("Display still busy: frame remains pending.");
        displayRetryAt = millis() + 3000;
        return {};
      }
    }
    partialRefreshes = fullRefresh ? 0 : partialRefreshes + 1;
    lastDrawnScreen = view.screen;
    lastDrawnRest = resting;
    hasDrawnScreen = true;
    displayRetryAt = 0;
    // Keep the static E-Paper image while its driving voltages are off. WLAN,
    // the API worker and keyboard polling continue so messages and keys arrive.
    if (resting) display.epd2.powerOff();
    Serial.printf("Display frame completed: screen=%u\n", static_cast<unsigned>(view.screen));
    return {true, horseFrameDrawn};
  }

}

namespace lubo_renderer
{
  void begin()
  {
    SPI.begin(18, -1, 23, 27);
    initDisplay();
  }

  bool updateChatLayout() { return rebuildChatLayout(); }

  bool scrollChat(int32_t delta)
  {
    const int32_t previous = chatScroll;
    chatScroll = std::max<int32_t>(0, std::min(maxChatScroll(), chatScroll + delta));
    if (previous == chatScroll) return false;
    followNewestMessage = chatScroll == maxChatScroll();
    return true;
  }

  void followNewest()
  {
    followNewestMessage = true;
    chatScroll = maxChatScroll();
  }

  bool ready(uint32_t now)
  {
    return displayRetryAt == 0 || static_cast<int32_t>(now - displayRetryAt) >= 0;
  }

  DisplayResult draw(const FrameState &frame) { return drawFrame(frame); }

  bool hasDrawn(lubo_ui::Screen screen)
  {
    return hasDrawnScreen && lastDrawnScreen == screen;
  }
}
