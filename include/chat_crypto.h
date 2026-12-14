#pragma once

#include <Arduino.h>
#include <cJSON.h>

namespace chat_crypto
{
  // AES-256-GCM v1, no AAD, matching the existing Papa HTML client.
  bool configure(const char *hexKey);
  bool encrypt(const String &text, String &packet);
  bool decrypt(const cJSON *packet, String &text);
}
