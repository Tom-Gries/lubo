#pragma once

#include <cstddef>
#include <string>

class String
{
public:
  String() = default;
  String(const char *text) : value_(text ? text : "") {}
  size_t length() const { return value_.length(); }
  const char *c_str() const { return value_.c_str(); }
  bool reserve(size_t length) { value_.reserve(length); return true; }
  bool concat(const char *text, size_t length)
  {
    if (!text) return false;
    value_.append(text, length);
    return true;
  }
  bool concat(char character) { value_ += character; return true; }
  void remove(size_t index) { value_.erase(index); }
  void remove(size_t index, size_t count) { value_.erase(index, count); }

private:
  std::string value_;
};
