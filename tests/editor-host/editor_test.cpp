#include "chat_editor.h"

#include <cstdio>
#include <cstdlib>
#include <cstring>

#define CHECK(condition) do { if (!(condition)) { \
  std::fprintf(stderr, "FAIL line %d: %s\n", __LINE__, #condition); std::exit(1); \
} } while (false)

static void checkState(const chat_editor::Editor &editor, const char *text, size_t cursor)
{
  CHECK(std::strcmp(editor.text().c_str(), text) == 0);
  CHECK(editor.cursor() == cursor);
  CHECK(editor.cursor() <= editor.text().length());
  CHECK(editor.text().length() <= editor.maximumBytes());
}

static void checkEditing()
{
  chat_editor::Editor editor(8);
  checkState(editor, "", 0);
  CHECK(editor.empty() && !editor.full());
  CHECK(!editor.moveLeft() && !editor.moveRight() && !editor.backspace());
  CHECK(editor.insert('a') && editor.insert('c'));
  checkState(editor, "ac", 2);
  CHECK(!editor.moveRight());
  CHECK(editor.moveLeft() && editor.insert('b'));
  checkState(editor, "abc", 2); // Insert in the middle preserves the suffix.
  CHECK(editor.backspace());
  checkState(editor, "ac", 1);
  CHECK(editor.moveLeft());
  CHECK(!editor.moveLeft() && !editor.backspace());
  CHECK(editor.insert('!'));
  checkState(editor, "!ac", 1); // Insertion at the beginning.
  CHECK(editor.moveRight() && editor.moveRight());
  CHECK(!editor.moveRight());
  CHECK(editor.backspace());
  checkState(editor, "!a", 2); // Backspace at the end.
  editor.clear();
  checkState(editor, "", 0);
  CHECK(editor.empty() && !editor.full());
  CHECK(!editor.backspace() && !editor.moveLeft() && !editor.moveRight());
  editor.clear();
  CHECK(editor.insert('x'));
  checkState(editor, "x", 1);
}

static void checkLimit(size_t limit)
{
  chat_editor::Editor editor(limit);
  CHECK(editor.maximumBytes() == limit);
  for (size_t i = 0; i < limit; ++i) CHECK(editor.insert('x'));
  CHECK(editor.full() && !editor.empty());
  CHECK(editor.text().length() == limit && editor.cursor() == limit);
  CHECK(!editor.insert('y'));
  CHECK(editor.moveLeft());
  CHECK(!editor.insert('z')); // A full draft also rejects insertion in the middle.
  CHECK(editor.cursor() == limit - 1 && editor.text().length() == limit);
  CHECK(editor.backspace());
  CHECK(!editor.full() && editor.insert('y') && editor.full());
  CHECK(editor.cursor() == limit - 1 && editor.text().length() == limit);
  CHECK(editor.moveRight() && !editor.moveRight());
  editor.clear();
  CHECK(editor.empty() && editor.cursor() == 0 && !editor.full());
}

static void checkIndependentEditors()
{
  chat_editor::Editor chat(512);
  chat_editor::Editor password(64);
  CHECK(chat.insert('C') && password.insert('P'));
  CHECK(chat.insert('h') && password.insert('w'));
  CHECK(chat.moveLeft());
  password.clear();
  checkState(chat, "Ch", 1);
  checkState(password, "", 0);
  CHECK(password.insert('!'));
  checkState(chat, "Ch", 1);
  checkState(password, "!", 1);
}

int main()
{
  checkEditing();
  checkLimit(64);
  checkLimit(512);
  checkIndependentEditors();
  chat_editor::Editor disabled(0);
  CHECK(disabled.empty() && disabled.full());
  CHECK(!disabled.insert('x') && !disabled.backspace());
  CHECK(!disabled.moveLeft() && !disabled.moveRight());
  disabled.clear();
  checkState(disabled, "", 0);
  std::puts("Editor host tests passed.");
}
