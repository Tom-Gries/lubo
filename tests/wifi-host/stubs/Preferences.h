#pragma once
#include "Arduino.h"
#include <vector>

extern std::vector<uint8_t> testStoredCredentials;
extern unsigned testWrites;
extern bool testStorageWorks;

struct Preferences
{
  bool begin(const char *name, bool readOnly)
  {
    if (std::strcmp(name, "chat-wifi") != 0) std::abort();
    return testStorageWorks && (!readOnly || !testStoredCredentials.empty());
  }
  void end() {}
  size_t getBytesLength(const char *) { return testStoredCredentials.size(); }
  size_t getBytes(const char *, void *data, size_t size)
  {
    const size_t count = std::min(size, testStoredCredentials.size());
    std::memcpy(data, testStoredCredentials.data(), count);
    return count;
  }
  size_t putBytes(const char *, const void *data, size_t size)
  {
    ++testWrites;
    if (!testStorageWorks) return 0;
    const auto *bytes = static_cast<const uint8_t *>(data);
    testStoredCredentials.assign(bytes, bytes + size);
    return size;
  }
};
