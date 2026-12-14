#include "chat_editor.h"

#include <utility>

namespace chat_editor
{
  Editor::Editor(size_t maximumBytes) : maximumBytes_(maximumBytes) {}

  const String &Editor::text() const { return text_; }
  size_t Editor::cursor() const { return cursor_; }
  bool Editor::empty() const { return text_.length() == 0; }
  bool Editor::full() const { return text_.length() >= maximumBytes_; }
  size_t Editor::maximumBytes() const { return maximumBytes_; }

  bool Editor::insert(char character)
  {
    if (full()) return false;
    // Build separately so an allocation failure cannot destroy the draft.
    String next;
    if (!next.reserve(text_.length() + 1) ||
        !next.concat(text_.c_str(), cursor_) ||
        !next.concat(character) ||
        !next.concat(text_.c_str() + cursor_, text_.length() - cursor_))
      return false;
    text_ = std::move(next);
    ++cursor_;
    return true;
  }

  bool Editor::backspace()
  {
    if (cursor_ == 0) return false;
    text_.remove(cursor_ - 1, 1);
    --cursor_;
    return true;
  }

  bool Editor::moveLeft()
  {
    if (cursor_ == 0) return false;
    --cursor_;
    return true;
  }

  bool Editor::moveRight()
  {
    if (cursor_ >= text_.length()) return false;
    ++cursor_;
    return true;
  }

  void Editor::clear()
  {
    text_.remove(0);
    cursor_ = 0;
  }
}
