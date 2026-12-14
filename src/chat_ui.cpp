#include "chat_ui.h"
#include "chat_keyboard.h"
#include "chat_wifi.h"
#include "wifi_setup_ui.h"

#include <Arduino.h>
#include <GxEPD2_BW.h>
#include <SPI.h>
#include <lvgl.h>
#include <freertos/FreeRTOS.h>
#include <freertos/queue.h>
#include <freertos/task.h>

LV_FONT_DECLARE(lubo_sans_16)

namespace
{
  constexpr uint16_t kWidth = 400;
  constexpr uint16_t kHeight = 300;
  constexpr int32_t kScrollStep = 48;
  constexpr uint32_t kMessageIntervalMs = 10000;

  constexpr uint8_t kButtonUp = 32;
  constexpr uint8_t kButtonDown = 4;
  constexpr uint32_t kDebounceMs = 50;

  QueueHandle_t buttonQueue = nullptr;

  // Display
  GxEPD2_BW<GxEPD2_420_GDEY042T81, kHeight> epd(
      GxEPD2_420_GDEY042T81(27, 26, 25, 33));

  alignas(4) uint8_t drawBuffer[kWidth * kHeight / 8 + 8];
  lv_obj_t *chat = nullptr;
  lv_obj_t *chatInput = nullptr;
  lv_obj_t *wifiStatus = nullptr;
  uint32_t refreshCount = 0;
  size_t nextMessage = 0;

  const char *const messages[] = {
      "Hallo Luisa! Grüße von Papa.",
      "Hallo Papa, wie geht es dir?",
      "Mir geht es gut. Ich freue mich schon auf unseren gemeinsamen Nachmittag.",
      "Ich habe heute ein Bild gemalt: Äpfel, Öl und eine Überraschung.",
      "Das möchte ich unbedingt sehen! Was ist auf deinem Bild zu entdecken?",
      "Ein Haus, zwei Katzen und ein riesiger Regenbogen über dem Garten.",
      "Das klingt toll.",
      "Können wir später zusammen Pfannkuchen backen? Ich möchte diesmal den Teig rühren und die Erdbeeren schneiden.",
      "Sehr gerne! Wir brauchen nur noch Milch und ein paar frische Eier.",
      "Abgemacht. Ich freue mich auf dich! Bis später, Papa."};
  constexpr size_t kMessageCount = sizeof(messages) / sizeof(messages[0]);

  void flushDisplay(lv_display_t *display, const lv_area_t *, uint8_t *pixels)
  {
    if (lv_display_flush_is_last(display))
    {
      uint32_t blackPixels = 0;
      for (size_t i = 8; i < sizeof(drawBuffer); ++i)
        blackPixels += 8 - __builtin_popcount(static_cast<unsigned>(pixels[i]));
      Serial.printf("Display: Bild %lu, schwarze Pixel %lu, BUSY=%d\n",
                    static_cast<unsigned long>(refreshCount + 1),
                    static_cast<unsigned long>(blackPixels), digitalRead(33));
      epd.drawBitmap(0, 0, pixels + 8, kWidth, kHeight,
                     GxEPD_WHITE, GxEPD_BLACK);

      const bool partial = epd.epd2.hasPartialUpdate && refreshCount % 20 != 0;
      epd.display(partial);
      ++refreshCount;
      Serial.println("Display: Uebertragung beendet.");
    }
    lv_display_flush_ready(display);
  }

  void scrollChat(uint32_t key)
  {
    const int32_t distance = key == LV_KEY_UP ? kScrollStep : -kScrollStep;
    lv_obj_scroll_by_bounded(chat, 0, distance, LV_ANIM_OFF);
  }

  void handleKey(const chat_keyboard::Event &event)
  {
    using chat_keyboard::Key;
    if (wifi_setup_ui::handle(event)) return;
    switch (event.key)
    {
      case Key::Escape: wifi_setup_ui::open(); break;
      case Key::Up: scrollChat(LV_KEY_UP); break;
      case Key::Down: scrollChat(LV_KEY_DOWN); break;
      case Key::Left: lv_textarea_cursor_left(chatInput); break;
      case Key::Right: lv_textarea_cursor_right(chatInput); break;
      case Key::Backspace: lv_textarea_delete_char(chatInput); break;
      case Key::Character:
      {
        const char text[] = {event.character, '\0'};
        lv_textarea_add_text(chatInput, text);
        break;
      }
      default: break;
    }
  }

  struct Button
  {
    uint32_t key;
    TickType_t lastPress;
    bool pressedBefore;
  };

  Button buttonUp{LV_KEY_UP, 0, false};
  Button buttonDown{LV_KEY_DOWN, 0, false};

  // Tastendruecke auch waehrend eines Display-Refreshs erfassen.
  void ARDUINO_ISR_ATTR onButtonPress(void *arg)
  {
    Button *button = static_cast<Button *>(arg);
    const TickType_t now = xTaskGetTickCountFromISR();

    if (button->pressedBefore &&
        now - button->lastPress < pdMS_TO_TICKS(kDebounceMs))
    {
      return;
    }

    button->lastPress = now;
    button->pressedBefore = true;

    xQueueSendFromISR(buttonQueue, &button->key, nullptr);
  }

  void readButtons()
  {
    if (buttonQueue == nullptr)
      return;

    uint32_t key;
    while (xQueueReceive(buttonQueue, &key, 0) == pdTRUE)
    {
      handleKey({key == LV_KEY_UP ? chat_keyboard::Key::Up : chat_keyboard::Key::Down, 0});
    }
  }

  void readSerial()
  {
    using chat_keyboard::Key;
    static uint8_t escape = 0;
    static uint32_t escapeAt = 0;
    static bool carriageReturn = false;
    if (escape && millis() - escapeAt > 50)
    {
      if (escape == 1) handleKey({Key::Escape, 0});
      escape = 0;
    }
    while (Serial.available())
    {
      const char value = static_cast<char>(Serial.read());
      if (value == '\x1b')
      {
        escape = 1;
        escapeAt = millis();
      }
      else if (escape == 1)
      {
        escape = (value == '[' || value == 'O') ? 2 : 0;
      }
      else if (escape == 2)
      {
        if (value == 'A') handleKey({Key::Up, 0});
        if (value == 'B') handleKey({Key::Down, 0});
        if (value == 'C') handleKey({Key::Right, 0});
        if (value == 'D') handleKey({Key::Left, 0});
        escape = 0;
      }
      else if (value == '\r' || value == '\n')
      {
        if (value == '\r' || !carriageReturn) handleKey({Key::Enter, 0});
        carriageReturn = value == '\r';
      }
      else
      {
        carriageReturn = false;
        if (value == '\b' || value == '\x7f') handleKey({Key::Backspace, 0});
        else if (value == '\t') handleKey({Key::Tab, 0});
        else if (!wifi_setup_ui::active() && (value == 'u' || value == 'U')) handleKey({Key::Up, 0});
        else if (!wifi_setup_ui::active() && (value == 'd' || value == 'D')) handleKey({Key::Down, 0});
        else if (value >= 32 && value <= 126) handleKey({Key::Character, value});
      }
    }
  }

  void addMessage(lv_timer_t *)
  {
    if (nextMessage >= kMessageCount)
      return;

    lv_obj_update_layout(chat);
    const bool wasAtBottom = lv_obj_get_scroll_bottom(chat) <= 0;

    lv_obj_t *row = lv_obj_create(chat);
    lv_obj_remove_style_all(row);
    lv_obj_set_size(row, lv_pct(100), LV_SIZE_CONTENT);
    lv_obj_remove_flag(row, LV_OBJ_FLAG_SCROLLABLE);
    lv_obj_set_flex_flow(row, LV_FLEX_FLOW_ROW);
    lv_obj_set_flex_align(row,
                          nextMessage % 2 == 0 ? LV_FLEX_ALIGN_START : LV_FLEX_ALIGN_END,
                          LV_FLEX_ALIGN_START, LV_FLEX_ALIGN_START);

    lv_obj_t *box = lv_obj_create(row);
    lv_obj_remove_style_all(box);
    lv_obj_set_size(box, lv_pct(82), LV_SIZE_CONTENT);
    lv_obj_remove_flag(box, LV_OBJ_FLAG_SCROLLABLE);
    lv_obj_set_style_bg_color(box, lv_color_white(), 0);
    lv_obj_set_style_bg_opa(box, LV_OPA_COVER, 0);
    lv_obj_set_style_border_color(box, lv_color_black(), 0);
    lv_obj_set_style_border_width(box, 1, 0);
    lv_obj_set_style_pad_all(box, 8, 0);
    lv_obj_set_flex_flow(box, LV_FLEX_FLOW_COLUMN);

    lv_obj_t *label = lv_label_create(box);
    lv_obj_set_width(label, lv_pct(100));
    lv_label_set_long_mode(label, LV_LABEL_LONG_MODE_WRAP);
    lv_label_set_text_static(label, messages[nextMessage++]);

    lv_obj_update_layout(chat);

    // Automatisch scrollen, wenn man bereits ganz unten war.
    const int32_t remaining = lv_obj_get_scroll_bottom(chat);
    if (wasAtBottom && remaining > 0)
    {
      lv_obj_scroll_by_bounded(chat, 0, -remaining, LV_ANIM_OFF);
    }

    Serial.printf("Nachricht %u/%u\n", static_cast<unsigned>(nextMessage),
                  static_cast<unsigned>(kMessageCount));
  }

  void createChat()
  {
    lv_obj_t *screen = lv_screen_active();
    lv_obj_remove_style_all(screen);
    lv_obj_set_style_bg_color(screen, lv_color_white(), 0);
    lv_obj_set_style_bg_opa(screen, LV_OPA_COVER, 0);
    lv_obj_set_style_text_color(screen, lv_color_black(), 0);
    lv_obj_set_style_text_font(screen, &lubo_sans_16, 0);
    lv_obj_set_style_pad_all(screen, 12, 0);
    lv_obj_set_style_pad_row(screen, 10, 0);
    lv_obj_set_flex_flow(screen, LV_FLEX_FLOW_COLUMN);
    lv_obj_remove_flag(screen, LV_OBJ_FLAG_SCROLLABLE);

    wifiStatus = lv_label_create(screen);
    lv_obj_set_size(wifiStatus, lv_pct(100), 20);
    lv_label_set_long_mode(wifiStatus, LV_LABEL_LONG_MODE_DOTS);
    lv_label_set_text(wifiStatus, "WLAN einrichten ...");

    // Scrollbarer Chatverlauf
    chat = lv_obj_create(screen);
    lv_obj_remove_style_all(chat);
    lv_obj_set_size(chat, lv_pct(100), 0);
    lv_obj_set_flex_grow(chat, 1);
    lv_obj_set_style_pad_row(chat, 10, 0);
    lv_obj_set_flex_flow(chat, LV_FLEX_FLOW_COLUMN);
    lv_obj_set_scroll_dir(chat, LV_DIR_VER);
    lv_obj_set_scrollbar_mode(chat, LV_SCROLLBAR_MODE_OFF);
    lv_obj_add_flag(chat, LV_OBJ_FLAG_SCROLLABLE);
    lv_obj_remove_flag(chat, LV_OBJ_FLAG_SCROLL_ELASTIC);
    lv_obj_remove_flag(chat, LV_OBJ_FLAG_SCROLL_MOMENTUM);

    // Feststehendes Eingabefeld
    chatInput = lv_textarea_create(screen);
    lv_obj_t *input = chatInput;
    lv_obj_remove_style_all(input);
    lv_textarea_set_one_line(input, true);
    lv_obj_set_size(input, lv_pct(100), 40);
    lv_obj_set_style_bg_color(input, lv_color_white(), 0);
    lv_obj_set_style_bg_opa(input, LV_OPA_COVER, 0);
    lv_obj_set_style_border_color(input, lv_color_black(), 0);
    lv_obj_set_style_border_width(input, 1, 0);
    lv_obj_set_style_pad_all(input, 8, 0);
    lv_obj_set_style_text_color(input, lv_color_black(), LV_PART_TEXTAREA_PLACEHOLDER);
    lv_obj_set_style_anim_duration(input, 0, LV_PART_CURSOR);
    lv_obj_set_scrollbar_mode(input, LV_SCROLLBAR_MODE_OFF);
    lv_textarea_set_text(input, "");
    lv_textarea_set_max_length(input, 512);
    lv_textarea_set_placeholder_text(input, "Nachricht schreiben...");

    addMessage(nullptr);
    lv_timer_t *timer = lv_timer_create(addMessage, kMessageIntervalMs, nullptr);
    lv_timer_set_repeat_count(timer, kMessageCount - 1);
  }
} // namespace

void chat_ui::begin()
{
  if (!chat_keyboard::begin())
    Serial.println("Fehler: Tastatur-Aufgabe konnte nicht gestartet werden.");
  pinMode(kButtonUp, INPUT_PULLUP);
  pinMode(kButtonDown, INPUT_PULLUP);

  buttonQueue = xQueueCreate(32, sizeof(uint32_t));

  if (buttonQueue != nullptr)
  {
    attachInterruptArg(kButtonUp, onButtonPress, &buttonUp, FALLING);
    attachInterruptArg(kButtonDown, onButtonPress, &buttonDown, FALLING);
  }
  else
  {
    Serial.println("Fehler: Taster-Warteschlange konnte nicht erstellt werden.");
  }

  SPI.begin(18, -1, 23, 27);
  epd.init(115200, true, 2, false);
  epd.epd2.selectFastFullUpdate(false);

  lv_init();
  lv_tick_set_cb([]() -> uint32_t
                 { return millis(); });
  lv_display_t *display = lv_display_create(kWidth, kHeight);
  lv_display_set_color_format(display, LV_COLOR_FORMAT_I1);
  lv_display_set_buffers(display, drawBuffer, nullptr, sizeof(drawBuffer),
                         LV_DISPLAY_RENDER_MODE_FULL);
  lv_display_set_flush_cb(display, flushDisplay);
  createChat();
  wifi_setup_ui::begin();

  Serial.println("WLAN: Hoch/Runter, Enter, Passwort eingeben. Esc im Chat: WLAN wechseln.");
}

void chat_ui::update()
{
  wifi_setup_ui::update();
  static int previousWifiState = -1;
  const int wifiState = static_cast<int>(chat_wifi::state());
  if (wifiState != previousWifiState)
  {
    lv_obj_t *panel = lv_obj_get_child(lv_screen_active(), -1);
    lv_obj_update_layout(panel);
    Serial.printf("WLAN: Zustand=%d, Netze=%u, Dialog=%d, Position=%ld/%ld, Groesse=%ldx%ld\n",
                  wifiState, static_cast<unsigned>(chat_wifi::networkCount()), wifi_setup_ui::active(),
                  static_cast<long>(lv_obj_get_x(panel)), static_cast<long>(lv_obj_get_y(panel)),
                  static_cast<long>(lv_obj_get_width(panel)), static_cast<long>(lv_obj_get_height(panel)));
    previousWifiState = wifiState;
  }
  chat_keyboard::Event event;
  while (chat_keyboard::read(event)) handleKey(event);
  readButtons();
  readSerial();
  static String previousStatus;
  const String status = chat_wifi::state() == chat_wifi::State::Connected ?
      (chat_wifi::message() == "Mit WLAN verbunden." ?
          "WLAN: " + chat_wifi::ssid() + " | Esc: wechseln" :
          "WLAN verbunden; Zugang nicht gespeichert") : "WLAN: nicht verbunden";
  if (status != previousStatus)
  {
    lv_label_set_text(wifiStatus, status.c_str());
    previousStatus = status;
  }
  lv_timer_handler();
}
