#include "horse_assets.h"

#include <algorithm>
#include <array>
#include <cstdio>
#include <cstdlib>
#include <cstring>

#define CHECK(condition) do { if (!(condition)) { \
  std::fprintf(stderr, "FAIL line %d: %s\n", __LINE__, #condition); std::exit(1); \
} } while (false)

namespace
{
  constexpr size_t kGuardBytes = 32;
  constexpr size_t kImageBytes = horse_assets::kBitmapBytes;
  struct GuardedBitmap
  {
    std::array<uint8_t, kGuardBytes> before;
    std::array<uint8_t, kImageBytes> image;
    std::array<uint8_t, kGuardBytes> after;
  };

  void prepare(GuardedBitmap &bitmap, uint8_t fill)
  {
    bitmap.before.fill(0x69);
    bitmap.image.fill(fill);
    bitmap.after.fill(0x96);
  }

  void guardsIntact(const GuardedBitmap &bitmap)
  {
    CHECK(std::all_of(bitmap.before.begin(), bitmap.before.end(), [](uint8_t b) { return b == 0x69; }));
    CHECK(std::all_of(bitmap.after.begin(), bitmap.after.end(), [](uint8_t b) { return b == 0x96; }));
  }

  void untouched(const GuardedBitmap &bitmap, uint8_t fill)
  {
    guardsIntact(bitmap);
    CHECK(std::all_of(bitmap.image.begin(), bitmap.image.end(), [fill](uint8_t b) { return b == fill; }));
  }
}

int main()
{
  using horse_game::State;
  static_assert(horse_assets::kWidth == 400 && horse_assets::kHeight == 300, "Display dimensions stay exact.");
  static_assert(kImageBytes == 15000 && kImageBytes == ((horse_assets::kWidth + 7) / 8) * horse_assets::kHeight,
                "A decoded bitmap is exactly 15000 bytes.");
  static_assert(horse_assets::kFramesPerClip == 4, "Each animation has four frames.");

  const State states[] = {State::Wake, State::Idle, State::Eat, State::Happy};
  GuardedBitmap first{}, second{};
  for (State state : states)
  {
    CHECK(horse_assets::frameCount(state) == 4);
    for (uint16_t frame = 0; frame < 4; ++frame)
    {
      prepare(first, 0x55);
      prepare(second, 0xaa);
      CHECK(horse_assets::decode(state, frame, first.image.data(), kImageBytes));
      CHECK(horse_assets::decode(state, frame, second.image.data(), kImageBytes + kGuardBytes));
      guardsIntact(first);
      guardsIntact(second);
      // Different initial fills must converge byte-for-byte, so all 15000
      // output bytes were initialized regardless of destination capacity.
      CHECK(first.image == second.image);
      CHECK(std::any_of(first.image.begin(), first.image.end(), [](uint8_t b) { return b != 0; }));
      CHECK(std::any_of(first.image.begin(), first.image.end(), [](uint8_t b) { return b != 0xff; }));
    }
    prepare(first, 0x42);
    CHECK(!horse_assets::decode(state, 4, first.image.data(), kImageBytes));
    untouched(first, 0x42);
    CHECK(!horse_assets::decode(state, 0xffff, first.image.data(), kImageBytes));
    untouched(first, 0x42);
    CHECK(!horse_assets::decode(state, 0, nullptr, kImageBytes));
    CHECK(!horse_assets::decode(state, 0, first.image.data(), 0));
    untouched(first, 0x42);
    CHECK(!horse_assets::decode(state, 0, first.image.data(), kImageBytes - 1));
    untouched(first, 0x42);
  }

  for (State invalid : {static_cast<State>(4), static_cast<State>(255)})
  {
    prepare(first, 0x42);
    CHECK(horse_assets::frameCount(invalid) == 0);
    CHECK(!horse_assets::decode(invalid, 0, first.image.data(), kImageBytes));
    untouched(first, 0x42);
  }

  CHECK(horse_assets::decode(State::Wake, 3, first.image.data(), kImageBytes));
  for (const auto &pose : {std::pair<State, uint16_t>{State::Idle, 0},
                         std::pair<State, uint16_t>{State::Idle, 3},
                         std::pair<State, uint16_t>{State::Happy, 3}})
  {
    CHECK(horse_assets::decode(pose.first, pose.second, second.image.data(), kImageBytes));
    CHECK(first.image == second.image);
  }

  std::puts("PASS: actual horse asset decoder, all 16 frames exactly 15000 bytes, canaries, invalid arguments and identical neutral poses");
  return 0;
}
