#pragma once
#include <cstddef>
#include <cstdint>
#include <string>

class String
{
public:
  std::string value;
  String() = default;
  String(const char *text) : value(text ? text : "") {}
  String(const std::string &text) : value(text) {}
  size_t length() const { return value.length(); }
  const char *c_str() const { return value.c_str(); }
  String &operator+=(const String &other) { value += other.value; return *this; }
  friend bool operator==(const String &a, const String &b) { return a.value == b.value; }
  friend bool operator!=(const String &a, const String &b) { return !(a == b); }
};
