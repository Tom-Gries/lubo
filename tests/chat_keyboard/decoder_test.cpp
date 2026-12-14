// Compile the actual host implementation; only its device/RTOS boundary is stubbed.
#include "../../src/chat_keyboard.cpp"
#include <cstdio>
#include <cstdlib>

#define CHECK(condition) do { if (!(condition)) { \
  std::fprintf(stderr, "FAIL line %d: %s\n", __LINE__, #condition); std::exit(1); \
} } while (false)

static void matrix(unsigned row, unsigned col, bool down, uint32_t now = 0)
{
  handleMatrixEvent(static_cast<uint8_t>((down ? 0x80 : 0) | (row << 4) | col), now);
}
static void tap(unsigned row, unsigned col)
{
  matrix(row, col, true);
  matrix(row, col, false);
}
static void expect(Key key, char character = 0, bool repeated = false)
{
  Event event{};
  CHECK(chat_keyboard::read(event));
  CHECK(event.key == key);
  CHECK(event.character == character);
  CHECK(event.repeated == repeated);
}
static void empty()
{
  Event event{};
  CHECK(!chat_keyboard::read(event));
}

int main()
{
  static_assert(static_cast<int>(Key::Character) == 0 && static_cast<int>(Key::Tab) == 8,
                "Existing event values remain stable");
  static_assert(static_cast<int>(Key::F6) == 14 && static_cast<int>(Key::Activity) == 15,
                "Activity is appended after the existing key values");
  CHECK(chat_keyboard::begin());
  CHECK(chat_keyboard::begin());
  // Every modifier alone can wake the screen, but neither a duplicate raw
  // DOWN, release nor keyboard auto-repeat produces another Activity.
  const unsigned modifiers[][2] = {{4, 0}, {5, 11}, {3, 0}, {5, 0}, {5, 1}, {5, 2}, {5, 7}};
  for (const auto &position : modifiers)
  {
    matrix(position[0], position[1], true);
    expect(Key::Activity);
    matrix(position[0], position[1], true); empty();
    repeatKey(1000); empty();
    matrix(position[0], position[1], false); empty();
  }
  resetHeld();
  tap(2, 0); expect(Key::Character, 'e');
  tap(2, 1); expect(Key::Character, 'q');
  tap(2, 2); expect(Key::Character, 'w');
  tap(2, 3); expect(Key::Tab);

  tap(4, 0); expect(Key::Activity); // Left Shift can be released before its uppercase character.
  tap(2, 0); expect(Key::Character, 'E');
  tap(2, 0); expect(Key::Character, 'e');
  matrix(4, 0, true); expect(Key::Activity); // Holding Shift affects only the next character.
  tap(1, 2); expect(Key::Character, '@');
  tap(1, 2); expect(Key::Character, '2');
  matrix(4, 0, false);
  tap(4, 0); expect(Key::Activity); tap(0, 9); expect(Key::Character, '_');
  tap(5, 11); expect(Key::Activity); tap(3, 11); expect(Key::Character, '"');
  tap(3, 11); expect(Key::Character, '\'');
  matrix(5, 11, true); expect(Key::Activity); // Right Shift has the same one-character behavior.
  tap(5, 3); expect(Key::Character, '|');
  tap(5, 3); expect(Key::Character, '\\');
  matrix(5, 11, false);

  tap(4, 0); expect(Key::Activity); // Editing/navigation keys do not consume pending Shift.
  tap(0, 0); expect(Key::Escape); // Release is the valid raw byte 0x00.
  tap(0, 0); expect(Key::Escape);
  tap(0, 11); expect(Key::Enter);
  tap(0, 8); expect(Key::Backspace);
  tap(4, 11); expect(Key::Up);
  tap(5, 8); expect(Key::Left);
  tap(5, 9); expect(Key::Down);
  tap(5, 10); expect(Key::Right);
  tap(2, 3); expect(Key::Tab);
  tap(3, 1); expect(Key::Character, 'A');
  tap(3, 1); expect(Key::Character, 'a');

  tap(5, 11); expect(Key::Activity); // Spaces and their repeats leave Shift pending as well.
  matrix(5, 4, true); matrix(5, 5, true); matrix(5, 6, true);
  expect(Key::Character, ' '); empty();
  matrix(5, 4, false); matrix(5, 5, false);
  repeatKey(499); empty();
  repeatKey(500); expect(Key::Character, ' ', true);
  matrix(5, 6, false); repeatKey(1000); empty();
  tap(5, 5); expect(Key::Character, ' ');
  tap(3, 1); expect(Key::Character, 'A');

  tap(4, 0); expect(Key::Activity);
  matrix(3, 0, true); expect(Key::Activity); // Fn+1 is F1; light/delete emit only activity.
  tap(1, 1); expect(Key::F1);
  tap(5, 4); expect(Key::Activity); tap(0, 8); expect(Key::Activity); empty();
  matrix(5, 4, true); expect(Key::Activity);
  matrix(5, 5, true); matrix(5, 6, true); empty(); // Fn+Space contacts still form one press.
  matrix(5, 4, false); matrix(5, 5, false); matrix(5, 6, false); empty();
  tap(3, 1); expect(Key::Character, 'A'); // QMK transparent Fn position.
  matrix(3, 0, false);
  tap(5, 11); expect(Key::Activity);
  matrix(5, 0, true); expect(Key::Activity);
  tap(3, 1); expect(Key::Activity); matrix(5, 0, false); empty();
  tap(3, 1); expect(Key::Character, 'A');

  const Key functionKeys[] = {Key::F1, Key::F2, Key::F3, Key::F4, Key::F5, Key::F6};
  const unsigned functionColumns[] = {1, 3, 4, 5, 6, 7};
  for (unsigned index = 0; index < 6; ++index)
  {
    // All six physical keys emit exactly one non-printing event per press.
    matrix(0, functionColumns[index], true, 2000);
    expect(functionKeys[index]);
    matrix(0, functionColumns[index], true, 2100); empty();
    repeatKey(2500); empty(); repeatKey(3000); empty();
    matrix(0, functionColumns[index], false); empty();
  }
  tap(0, 2); expect(Key::Activity); empty(); // Reserved top-row position can wake, not act as F.
  for (unsigned index = 0; index < 6; ++index)
  {
    matrix(3, 0, true); expect(Key::Activity);
    matrix(1, index + 1, true, 4000);
    expect(functionKeys[index]);
    matrix(1, index + 1, true, 4100); empty();
    repeatKey(4500); empty();
    matrix(3, 0, false);
    repeatKey(5000); empty(); // Releasing Fn cannot turn held F into repeated text.
    matrix(1, index + 1, false);
    tap(1, index + 1); expect(Key::Character, static_cast<char>('1' + index));
  }
  matrix(3, 0, true); expect(Key::Activity);
  for (unsigned col = 7; col <= 11; ++col) { tap(1, col); expect(Key::Activity); }
  tap(0, 9); expect(Key::Activity); empty(); // Unsupported F7..F12 wake, never emit text.
  matrix(3, 0, false);

  tap(4, 0); expect(Key::Activity); // A physical function key preserves one-shot left Shift.
  tap(0, 7); expect(Key::F6);
  tap(3, 1); expect(Key::Character, 'A');
  tap(3, 1); expect(Key::Character, 'a');
  tap(5, 11); expect(Key::Activity); // Fn function keys preserve one-shot right Shift too.
  matrix(3, 0, true); expect(Key::Activity); tap(1, 6); expect(Key::F6); matrix(3, 0, false);
  tap(3, 1); expect(Key::Character, 'A');
  tap(3, 1); expect(Key::Character, 'a');

  matrix(1, 1, true, 6000); expect(Key::Character, '1');
  tap(4, 0); expect(Key::Activity); matrix(3, 0, true); expect(Key::Activity);
  repeatKey(6500); empty(); // Adding Fn while holding a digit must not repeat F1.
  matrix(3, 0, false); repeatKey(6590); empty();
  matrix(1, 1, false);
  tap(3, 1); expect(Key::Character, 'A'); // The rejected repeat kept Shift pending.

  matrix(3, 1, true, 1000); expect(Key::Character, 'a');
  matrix(3, 1, true, 1100); empty(); // Duplicate DOWN is not another press.
  repeatKey(1499); empty(); repeatKey(1500); expect(Key::Character, 'a', true);
  tap(4, 0); expect(Key::Activity); repeatKey(1590); expect(Key::Character, 'a', true);
  matrix(3, 1, false);
  tap(2, 0); expect(Key::Character, 'E'); // Repeat preserved pending Shift.
  tap(5, 11); expect(Key::Activity);
  resetHeld(); // A bus error clears stuck Shift and repetition.
  repeatKey(2000); empty(); tap(3, 1); expect(Key::Character, 'a');
  handleMatrixEvent(0xff, 0); empty(); // Invalid matrix address.

  for (unsigned index = 0; index < 128; ++index) tap(3, 1);
  tap(3, 1);
  expect(Key::Escape); empty(); // Full host queue cancels instead of losing text.
  for (unsigned index = 0; index < 128; ++index) tap(3, 1);
  tap(4, 0); // Activity follows the same safe queue-overflow cancellation.
  expect(Key::Escape); empty();
  tap(3, 1); expect(Key::Character, 'a'); // Overflow cleared pending Shift.

  std::puts("PASS: actual Basic decoder, modifier wake activity without repeats, physical/Fn F1-F6, one-shot left/right Shift, US special characters, navigation, zero Esc release, space deduplication, repeat, recovery, queue overflow");
  return 0;
}
