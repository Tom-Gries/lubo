// KeebDeck Basic host mapping follows the original Solder Party keymap.
#include "chat_keyboard.h"

#include <Arduino.h>
#include <Wire.h>
#include <freertos/FreeRTOS.h>
#include <freertos/queue.h>
#include <freertos/task.h>
#include <cstring>

namespace
{
  using chat_keyboard::Event;
  using chat_keyboard::Key;

  constexpr uint8_t kAddress = 0x1f;
  constexpr int kSda = 21;
  constexpr int kScl = 22;
  constexpr uint32_t kRepeatDelayMs = 500;
  constexpr uint32_t kRepeatIntervalMs = 90;
  QueueHandle_t eventQueue = nullptr;
  TaskHandle_t keyboardTaskHandle = nullptr;
  bool held[6][12] = {};
  bool shiftPending = false;
  int repeatRow = -1;
  int repeatCol = -1;
  uint32_t nextRepeat = 0;
  constexpr Key kFunctionKeys[] = {Key::F1, Key::F2, Key::F3, Key::F4, Key::F5, Key::F6};

  // Matrix positions are deliberately not arranged as normal text rows.
  constexpr char kPlain[6][12] = {
      {0, 0, 0, 0, 0, 0, 0, 0, 0, '-', '[', 0},
      {'`', '1', '2', '3', '4', '5', '6', '7', '8', '9', '0', '='},
      {'e', 'q', 'w', 0, 'r', 't', 'y', 'u', 'i', 'o', 'p', ']'},
      {0, 'a', 's', 'd', 'f', 'g', 'h', 'j', 'k', 'l', ';', '\''},
      {0, 'z', 'x', 'c', 'v', 'b', 'n', 'm', ',', '.', '/', 0},
      {0, 0, 0, '\\', ' ', ' ', ' ', 0, 0, 0, 0, 0}};
  constexpr char kShift[6][12] = {
      {0, 0, 0, 0, 0, 0, 0, 0, 0, '_', '{', 0},
      {'~', '!', '@', '#', '$', '%', '^', '&', '*', '(', ')', '+'},
      {'E', 'Q', 'W', 0, 'R', 'T', 'Y', 'U', 'I', 'O', 'P', '}'},
      {0, 'A', 'S', 'D', 'F', 'G', 'H', 'J', 'K', 'L', ':', '"'},
      {0, 'Z', 'X', 'C', 'V', 'B', 'N', 'M', '<', '>', '?', 0},
      {0, 0, 0, '|', ' ', ' ', ' ', 0, 0, 0, 0, 0}};

  bool isSpace(unsigned row, unsigned col)
  {
    return row == 5 && col >= 4 && col <= 6;
  }

  bool spaceHeld()
  {
    return held[5][4] || held[5][5] || held[5][6];
  }

  void resetHeld()
  {
    std::memset(held, 0, sizeof(held));
    shiftPending = false;
    repeatRow = repeatCol = -1;
  }

  bool enqueue(const Event &event)
  {
    if (xQueueSend(eventQueue, &event, 0) != pdTRUE)
    {
      // Cancel the current edit instead of silently corrupting a password.
      xQueueReset(eventQueue);
      const Event cancel{Key::Escape, 0};
      xQueueSend(eventQueue, &cancel, 0);
      shiftPending = false;
      repeatRow = repeatCol = -1;
      return false;
    }
    return true;
  }

  bool translate(unsigned row, unsigned col, Event &event, bool usePendingShift = true)
  {
    event.character = 0;
    if (row == 0 && col == 0) event.key = Key::Escape;
    // QMK's physical top row has a reserved position between F1 and F2.
    else if (row == 0 && col == 1) event.key = Key::F1;
    else if (row == 0 && col >= 3 && col <= 7) event.key = kFunctionKeys[col - 2];
    else if (held[3][0] && row == 1 && col >= 1 && col <= 6) event.key = kFunctionKeys[col - 1];
    else if (row == 0 && col == 11) event.key = Key::Enter;
    else if (row == 2 && col == 3) event.key = Key::Tab;
    else if (row == 0 && col == 8)
    {
      // Fn+Backspace is Delete in QMK; it is not a backwards deletion.
      if (held[3][0]) return false;
      event.key = Key::Backspace;
    }
    else if (row == 4 && col == 11) event.key = Key::Up;
    else if (row == 5 && col == 8) event.key = Key::Left;
    else if (row == 5 && col == 9) event.key = Key::Down;
    else if (row == 5 && col == 10) event.key = Key::Right;
    else
    {
      // Other Fn+digits are unsupported function keys; Fn+space controls the light.
      if (held[3][0] && (row == 1 || isSpace(row, col) ||
                        (row == 0 && col == 9))) return false;
      if (held[5][0] || held[5][1] || held[5][2] || held[5][7]) return false;
      const bool shifted = usePendingShift && shiftPending;
      const char character = shifted ? kShift[row][col] : kPlain[row][col];
      if (!character) return false;
      event.key = Key::Character;
      event.character = character;
    }
    return true;
  }

  bool repeatable(Key key)
  {
    return key == Key::Character || key == Key::Backspace ||
           key == Key::Up || key == Key::Down || key == Key::Left || key == Key::Right;
  }

  void handleMatrixEvent(uint8_t raw, uint32_t now)
  {
    const unsigned row = (raw >> 4) & 7;
    const unsigned col = raw & 15;
    if (row >= 6 || col >= 12) return;
    const bool pressed = (raw & 0x80) != 0;
    if (held[row][col] == pressed) return;
    const bool spaceWasHeld = spaceHeld();
    held[row][col] = pressed;

    if (!pressed)
    {
      if (repeatRow == static_cast<int>(row) && repeatCol == static_cast<int>(col))
      {
        if (isSpace(row, col) && spaceHeld())
        {
          for (int position = 4; position <= 6; ++position)
            if (held[5][position]) { repeatCol = position; break; }
        }
        else repeatRow = repeatCol = -1;
      }
      return;
    }
    if ((row == 4 && col == 0) || (row == 5 && col == 11))
    {
      // Either Shift applies to the next typed character, even after release.
      shiftPending = true;
      enqueue({Key::Activity, 0});
      return;
    }
    if (isSpace(row, col) && spaceWasHeld) return;

    Event event{};
    if (!translate(row, col, event))
    {
      enqueue({Key::Activity, 0});
      return;
    }
    if (!enqueue(event)) return;
    if (event.key == Key::Character && event.character != ' ')
      shiftPending = false;
    if (repeatable(event.key))
    {
      repeatRow = row;
      repeatCol = col;
      nextRepeat = now + kRepeatDelayMs;
    }
    else repeatRow = repeatCol = -1;
  }

  void repeatKey(uint32_t now)
  {
    if (repeatRow < 0 || static_cast<int32_t>(now - nextRepeat) < 0) return;
    Event event{};
    // Repeats neither use nor consume a Shift waiting for the next key press.
    if (translate(repeatRow, repeatCol, event, false) && repeatable(event.key))
    {
      event.repeated = true;
      enqueue(event);
    }
    else repeatRow = repeatCol = -1;
    nextRepeat = now + kRepeatIntervalMs;
  }

  bool readRegister(uint8_t reg, uint8_t &value)
  {
    Wire.beginTransmission(kAddress);
    Wire.write(reg);
    if (Wire.endTransmission(false) != 0) return false;
    if (Wire.requestFrom(kAddress, size_t(1), true) != 1) return false;
    value = static_cast<uint8_t>(Wire.read());
    return true;
  }

  void keyboardTask(void *)
  {
    bool connected = false;
    for (;;)
    {
      if (!connected)
      {
        uint8_t id = 0;
        connected = readRegister(0x00, id) && id == 0x6b;
        resetHeld();
        if (!connected)
        {
          vTaskDelay(pdMS_TO_TICKS(1000));
          continue;
        }
      }

      uint8_t count = 0;
      if (!readRegister(0x01, count) || count > 31)
      {
        connected = false;
        resetHeld();
        continue;
      }

      // Read precisely COUNT events. 0x00 is a valid Escape release.
      for (uint8_t index = 0; index < count; ++index)
      {
        uint8_t raw = 0;
        if (!readRegister(0x02, raw))
        {
          connected = false;
          resetHeld();
          break;
        }
        handleMatrixEvent(raw, millis());
      }
      if (connected) repeatKey(millis());
      vTaskDelay(pdMS_TO_TICKS(5));
    }
  }
}

bool chat_keyboard::begin()
{
  if (eventQueue != nullptr) return true;
  if (!Wire.begin(kSda, kScl, 100000)) return false;
  Wire.setTimeOut(20);
  eventQueue = xQueueCreate(128, sizeof(Event));
  if (eventQueue == nullptr)
  {
    Wire.end();
    return false;
  }
  if (xTaskCreate(keyboardTask, "chat_keyboard", 4096, nullptr, 2,
                  &keyboardTaskHandle) != pdPASS)
  {
    vQueueDelete(eventQueue);
    eventQueue = nullptr;
    Wire.end();
    return false;
  }
  return true;
}

bool chat_keyboard::read(Event &event)
{
  return eventQueue != nullptr && xQueueReceive(eventQueue, &event, 0) == pdTRUE;
}
