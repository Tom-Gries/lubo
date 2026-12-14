#pragma once

#include <Arduino.h>
#include <cstddef>

namespace chat_editor
{
  // Byte-oriented editor for the existing ASCII keyboard. No UI or persistence.
  class Editor
  {
  public:
    explicit Editor(size_t maximumBytes);

    const String &text() const;
    size_t cursor() const;
    bool empty() const;
    bool full() const;
    size_t maximumBytes() const;

    // True only when the text or cursor actually changes.
    bool insert(char character);
    bool backspace();
    bool moveLeft();
    bool moveRight();
    // The controller decides when a draft has been accepted or discarded.
    void clear();

  private:
    String text_;
    size_t cursor_ = 0;
    size_t maximumBytes_;
  };
}
