#pragma once
#include <cstdint>
#include <cstddef>
#include <cstring>
#include <string>
#include <algorithm>

class String
{
  std::string value;
public:
  String() = default;
  String(const char *text) : value(text ? text : "") {}
  String(const std::string &text) : value(text) {}
  size_t length() const { return value.length(); }
  const char *c_str() const { return value.c_str(); }
  char operator[](size_t i) const { return value[i]; }
  bool operator==(const String &other) const { return value == other.value; }
  bool operator!=(const String &other) const { return value != other.value; }
  void toCharArray(char *buffer, size_t size) const
  {
    if (!size) return;
    const size_t count = std::min(value.length(), size - 1);
    std::memcpy(buffer, value.data(), count);
    buffer[count] = 0;
  }
};

extern uint32_t testNow;
inline uint32_t millis() { return testNow; }

struct TestSerial
{
  template <typename... Args>
  size_t printf(const char *, Args...) { return 0; }
  size_t println(const char *) { return 0; }
};

struct TestEsp
{
  uint32_t getFreeHeap() const { return 65536; }
};

inline TestSerial Serial;
inline TestEsp ESP;
