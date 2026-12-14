#pragma once

namespace chat_keyboard
{
  enum class Key
  {
    Character,
    Up,
    Down,
    Left,
    Right,
    Enter,
    Escape,
    Backspace,
    Tab,
    F1,
    F2,
    F3,
    F4,
    F5,
    F6,
    // Fresh physical key press without a mapped UI action (e.g. Shift/Fn).
    Activity
  };

  struct Event
  {
    Key key;
    char character;
    bool repeated;
    constexpr Event(Key value = Key::Character, char text = 0, bool repeat = false) :
        key(value), character(text), repeated(repeat) {}
  };

  // Starts a separate I2C task so E-Ink refreshes cannot block key polling.
  bool begin();
  // Non-blocking; call only from the UI task.
  bool read(Event &event);
}
