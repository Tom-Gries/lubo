#pragma once

#include <algorithm>
#include <cstddef>
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <vector>

extern std::vector<uint8_t> testWallet;
extern bool testKeyPresent;
extern bool testOpenWorks;
extern bool testWriteWorks;
extern bool testReadWorks;
extern unsigned testWriteAttempts;

struct Preferences
{
  bool begin(const char *name, bool)
  {
    if (std::strcmp(name, "lubo-horse") != 0) std::abort();
    return testOpenWorks;
  }
  void end() {}
  bool isKey(const char *key)
  {
    if (std::strcmp(key, "wallet") != 0) std::abort();
    return testKeyPresent;
  }
  size_t getBytesLength(const char *) { return testWallet.size(); }
  size_t getBytes(const char *, void *data, size_t size)
  {
    if (!testReadWorks) return 0;
    const size_t count = std::min(size, testWallet.size());
    std::memcpy(data, testWallet.data(), count);
    return count;
  }
  size_t putBytes(const char *, const void *data, size_t size)
  {
    ++testWriteAttempts;
    if (!testWriteWorks) return 0;
    const auto *bytes = static_cast<const uint8_t *>(data);
    testWallet.assign(bytes, bytes + size);
    testKeyPresent = true;
    return size;
  }
};
