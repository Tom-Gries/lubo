#include "chat_crypto.h"

#include <WiFi.h>
#include <esp_system.h>
#include <mbedtls/base64.h>
#include <mbedtls/gcm.h>
#include <mbedtls/platform_util.h>
#include <cstdio>
#include <cstring>
#include <memory>
#include <new>

namespace
{
  constexpr size_t kKeyBytes = 32;
  constexpr size_t kNonceBytes = 12;
  constexpr size_t kTagBytes = 16;
  constexpr size_t kMaxOutgoingBytes = 512;
  constexpr size_t kMaxIncomingBytes = 4096;
  constexpr char kKeyId[] = "shared-key-v1";
  unsigned char sharedKey[kKeyBytes]{};
  bool configured = false;

  struct SecureBuffer
  {
    explicit SecureBuffer(size_t length) : size(length), bytes(new (std::nothrow) unsigned char[length]) {}
    ~SecureBuffer() { if (bytes) mbedtls_platform_zeroize(bytes.get(), size); }
    size_t size;
    std::unique_ptr<unsigned char[]> bytes;
  };

  struct Gcm
  {
    Gcm() { mbedtls_gcm_init(&context); }
    ~Gcm() { mbedtls_gcm_free(&context); }
    mbedtls_gcm_context context;
  };

  using Json = std::unique_ptr<cJSON, decltype(&cJSON_Delete)>;

  int hexDigit(char c)
  {
    if (c >= '0' && c <= '9') return c - '0';
    if (c >= 'a' && c <= 'f') return c - 'a' + 10;
    if (c >= 'A' && c <= 'F') return c - 'A' + 10;
    return -1;
  }

  int base64Digit(char c)
  {
    if (c >= 'A' && c <= 'Z') return c - 'A';
    if (c >= 'a' && c <= 'z') return c - 'a' + 26;
    if (c >= '0' && c <= '9') return c - '0' + 52;
    if (c == '+') return 62;
    if (c == '/') return 63;
    return -1;
  }

  bool validText(const unsigned char *bytes, size_t length)
  {
    if (length == 0) return false;
    for (size_t i = 0; i < length;)
    {
      const unsigned char first = bytes[i++];
      if (first < 0x80)
      {
        if ((first < 32 && first != '\n' && first != '\r' && first != '\t') || first == 127)
          return false;
        continue;
      }
      size_t remaining;
      uint32_t codepoint;
      uint32_t minimum;
      if (first >= 0xc2 && first <= 0xdf)
      { remaining = 1; codepoint = first & 0x1f; minimum = 0x80; }
      else if (first >= 0xe0 && first <= 0xef)
      { remaining = 2; codepoint = first & 0x0f; minimum = 0x800; }
      else if (first >= 0xf0 && first <= 0xf4)
      { remaining = 3; codepoint = first & 0x07; minimum = 0x10000; }
      else return false;
      if (remaining > length - i) return false;
      while (remaining--)
      {
        const unsigned char next = bytes[i++];
        if ((next & 0xc0) != 0x80) return false;
        codepoint = (codepoint << 6) | (next & 0x3f);
      }
      if (codepoint < minimum || codepoint > 0x10ffff ||
          (codepoint >= 0xd800 && codepoint <= 0xdfff) ||
          (codepoint >= 0x80 && codepoint <= 0x9f)) return false;
    }
    return true;
  }

  bool encodeBase64(const unsigned char *bytes, size_t length, String &output)
  {
    const size_t capacity = ((length + 2) / 3) * 4 + 1;
    std::unique_ptr<unsigned char[]> buffer(new (std::nothrow) unsigned char[capacity]);
    size_t written = 0;
    if (!buffer || mbedtls_base64_encode(buffer.get(), capacity, &written, bytes, length) != 0)
      return false;
    output = reinterpret_cast<const char *>(buffer.get());
    return output.length() == written;
  }

  const char *stringField(const cJSON *packet, const char *name)
  {
    const cJSON *field = cJSON_GetObjectItemCaseSensitive(packet, name);
    return cJSON_IsString(field) ? field->valuestring : nullptr;
  }

  bool decodeBase64(const char *input, unsigned char *output, size_t capacity,
                    size_t minimum, size_t maximum, size_t &written)
  {
    if (!input) return false;
    const size_t length = std::strlen(input);
    if (length == 0 || length % 4 != 0 || length > ((maximum + 2) / 3) * 4)
      return false;
    size_t padding = 0;
    if (input[length - 1] == '=') ++padding;
    if (input[length - 2] == '=') ++padding;
    const size_t count = length / 4 * 3 - padding;
    if (count < minimum || count > maximum || count > capacity) return false;
    for (size_t i = 0; i < length - padding; ++i)
      if (base64Digit(input[i]) < 0) return false;
    const int last = base64Digit(input[length - padding - 1]);
    if ((padding == 2 && (last & 15) != 0) || (padding == 1 && (last & 3) != 0))
      return false;
    return mbedtls_base64_decode(output, capacity, &written,
        reinterpret_cast<const unsigned char *>(input), length) == 0 && written == count;
  }

  bool validUuid(const char *value)
  {
    if (!value || std::strlen(value) != 36) return false;
    for (size_t i = 0; i < 36; ++i)
    {
      if (i == 8 || i == 13 || i == 18 || i == 23)
      { if (value[i] != '-') return false; }
      else if (!((value[i] >= '0' && value[i] <= '9') || (value[i] >= 'a' && value[i] <= 'f')))
        return false;
    }
    return true;
  }
}

namespace chat_crypto
{
  bool configure(const char *hexKey)
  {
    configured = false;
    mbedtls_platform_zeroize(sharedKey, sizeof(sharedKey));
    if (!hexKey || std::strlen(hexKey) != kKeyBytes * 2) return false;
    for (size_t i = 0; i < kKeyBytes; ++i)
    {
      const int high = hexDigit(hexKey[i * 2]);
      const int low = hexDigit(hexKey[i * 2 + 1]);
      if (high < 0 || low < 0)
      {
        mbedtls_platform_zeroize(sharedKey, sizeof(sharedKey));
        return false;
      }
      sharedKey[i] = static_cast<unsigned char>((high << 4) | low);
    }
    configured = true;
    return true;
  }

  bool encrypt(const String &text, String &packet)
  {
    packet = "";
    // The enabled radio supplies entropy to the ESP hardware random generator.
    if (!configured || WiFi.status() != WL_CONNECTED || text.length() > kMaxOutgoingBytes ||
        !validText(reinterpret_cast<const unsigned char *>(text.c_str()), text.length()))
      return false;
    unsigned char nonce[kNonceBytes];
    unsigned char uuidBytes[16];
    unsigned char tag[kTagBytes];
    esp_fill_random(nonce, sizeof(nonce));
    esp_fill_random(uuidBytes, sizeof(uuidBytes));
    uuidBytes[6] = (uuidBytes[6] & 0x0f) | 0x40;
    uuidBytes[8] = (uuidBytes[8] & 0x3f) | 0x80;
    char uuid[37];
    std::snprintf(uuid, sizeof(uuid),
        "%02x%02x%02x%02x-%02x%02x-%02x%02x-%02x%02x-%02x%02x%02x%02x%02x%02x",
        uuidBytes[0], uuidBytes[1], uuidBytes[2], uuidBytes[3], uuidBytes[4], uuidBytes[5],
        uuidBytes[6], uuidBytes[7], uuidBytes[8], uuidBytes[9], uuidBytes[10], uuidBytes[11],
        uuidBytes[12], uuidBytes[13], uuidBytes[14], uuidBytes[15]);
    SecureBuffer ciphertext(text.length());
    if (!ciphertext.bytes) return false;
    Gcm gcm;
    if (mbedtls_gcm_setkey(&gcm.context, MBEDTLS_CIPHER_ID_AES, sharedKey, 256) != 0 ||
        mbedtls_gcm_crypt_and_tag(&gcm.context, MBEDTLS_GCM_ENCRYPT, text.length(),
            nonce, sizeof(nonce), nullptr, 0,
            reinterpret_cast<const unsigned char *>(text.c_str()), ciphertext.bytes.get(),
            sizeof(tag), tag) != 0) return false;
    String nonce64, ciphertext64, tag64;
    if (!encodeBase64(nonce, sizeof(nonce), nonce64) ||
        !encodeBase64(ciphertext.bytes.get(), text.length(), ciphertext64) ||
        !encodeBase64(tag, sizeof(tag), tag64)) return false;
    Json json(cJSON_CreateObject(), cJSON_Delete);
    if (!json || !cJSON_AddNumberToObject(json.get(), "encryptionVersion", 1) ||
        !cJSON_AddStringToObject(json.get(), "clientMessageId", uuid) ||
        !cJSON_AddStringToObject(json.get(), "keyId", kKeyId) ||
        !cJSON_AddStringToObject(json.get(), "nonce", nonce64.c_str()) ||
        !cJSON_AddStringToObject(json.get(), "ciphertext", ciphertext64.c_str()) ||
        !cJSON_AddStringToObject(json.get(), "tag", tag64.c_str())) return false;
    char *serialized = cJSON_PrintUnformatted(json.get());
    if (!serialized) return false;
    const size_t length = std::strlen(serialized);
    packet = serialized;
    cJSON_free(serialized);
    return packet.length() == length;
  }

  bool decrypt(const cJSON *packet, String &text)
  {
    text = "";
    if (!configured || !cJSON_IsObject(packet)) return false;
    const cJSON *version = cJSON_GetObjectItemCaseSensitive(packet, "encryptionVersion");
    const char *keyId = stringField(packet, "keyId");
    if (!cJSON_IsNumber(version) || version->valuedouble != 1 ||
        !keyId || std::strcmp(keyId, kKeyId) != 0 ||
        !validUuid(stringField(packet, "clientMessageId"))) return false;
    unsigned char nonce[kNonceBytes];
    unsigned char tag[kTagBytes];
    size_t nonceLength = 0, tagLength = 0, ciphertextLength = 0;
    const char *encodedCiphertext = stringField(packet, "ciphertext");
    if (!encodedCiphertext) return false;
    const size_t encodedLength = std::strlen(encodedCiphertext);
    if (encodedLength == 0 || encodedLength > ((kMaxIncomingBytes + 2) / 3) * 4) return false;
    SecureBuffer ciphertext(encodedLength / 4 * 3 + 1);
    if (!ciphertext.bytes ||
        !decodeBase64(stringField(packet, "nonce"), nonce, sizeof(nonce), kNonceBytes, kNonceBytes, nonceLength) ||
        !decodeBase64(stringField(packet, "tag"), tag, sizeof(tag), kTagBytes, kTagBytes, tagLength) ||
        !decodeBase64(encodedCiphertext, ciphertext.bytes.get(), ciphertext.size,
                      1, kMaxIncomingBytes, ciphertextLength)) return false;
    SecureBuffer plaintext(ciphertextLength + 1);
    if (!plaintext.bytes) return false;
    Gcm gcm;
    if (mbedtls_gcm_setkey(&gcm.context, MBEDTLS_CIPHER_ID_AES, sharedKey, 256) != 0 ||
        mbedtls_gcm_auth_decrypt(&gcm.context, ciphertextLength, nonce, sizeof(nonce),
            nullptr, 0, tag, sizeof(tag), ciphertext.bytes.get(), plaintext.bytes.get()) != 0 ||
        !validText(plaintext.bytes.get(), ciphertextLength)) return false;
    plaintext.bytes[ciphertextLength] = 0;
    text = reinterpret_cast<const char *>(plaintext.bytes.get());
    return text.length() == ciphertextLength;
  }
}
