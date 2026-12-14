#include "chat_api.h"
#include "chat_crypto.h"
#include "chat_poll_schedule.h"

#include <HTTPClient.h>
#include <Preferences.h>
#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <cJSON.h>
#include <freertos/FreeRTOS.h>
#include <freertos/queue.h>
#include <freertos/task.h>
#include <mbedtls/sha256.h>
#include <cmath>
#include <atomic>
#include <cstring>
#include <initializer_list>
#include <memory>
#include <new>
#include <time.h>
#include <utility>

#include "chat_api_ca.h"
#if __has_include("chat_api_local.h")
#include "chat_api_local.h"
#else
#define LUBO_API_URL "https://lubo-lake.vercel.app"
#define LUBO_DEVICE_API_TOKEN ""
#define LUBO_MESSAGE_KEY_HEX ""
#endif

namespace
{
  constexpr size_t kHistorySize = 6;
  constexpr size_t kMaxResponseBytes = 8192;
  constexpr size_t kMaxCacheBytes = 3584;
  constexpr uint32_t kRetryMs = 15000;
  constexpr char kStorage[] = "chat-api";
  constexpr char kPending[] = "pending";
  constexpr char kHistory[] = "history-v1";
  enum class EventKind { Status, Received, Sent };
  struct ApiEvent
  {
    EventKind kind = EventKind::Status;
    chat_api::State state = chat_api::State::Connecting;
    String status;
    chat_api::Message message;
  };
  struct Command { bool send = false; String packet; };
  using Json = std::unique_ptr<cJSON, decltype(&cJSON_Delete)>;
  QueueHandle_t events = nullptr;
  QueueHandle_t commands = nullptr;
  chat_api::State currentState = chat_api::State::NotConfigured;
  String currentStatus = "API-Zugang fehlt.";
  bool pendingMessage = false;
  uint32_t confirmedSends = 0;
  uint32_t changes = 0;
  uint64_t incomingSequence = 0;
  chat_api::Message history[kHistorySize];
  size_t historyCount = 0;
  const chat_api::Message emptyMessage;
  String outbound;
  String baseUrl;
  chat_api::State workerState = chat_api::State::NotConfigured;
  String workerStatus;
  // Populated before the worker starts; only the worker changes it afterwards.
  Json cachedPackets(nullptr, cJSON_Delete);
  String cacheScope;
  uint64_t workerStartCursor = 0;
  uint32_t cacheFailures = 0;
  bool firstPoll = true;
  std::atomic<bool> restModeRequested{false};

  bool due(uint32_t when) { return when == 0 || static_cast<int32_t>(millis() - when) >= 0; }

  size_t findMessage(bool fromPapa, const String &clientMessageId)
  {
    for (size_t i = 0; i < historyCount; ++i)
      if (history[i].fromPapa == fromPapa && history[i].clientMessageId == clientMessageId)
        return i;
    return historyCount;
  }

  bool messageBefore(const chat_api::Message &left, const chat_api::Message &right)
  {
    if (left.pending != right.pending) return !left.pending;
    return left.sequence < right.sequence;
  }

  void sortHistory()
  {
    for (size_t i = 1; i < historyCount; ++i)
      for (size_t j = i; j > 0 && messageBefore(history[j], history[j - 1]); --j)
        std::swap(history[j], history[j - 1]);
  }

  void upsertMessage(chat_api::Message &&message)
  {
    if (message.fromPapa && !message.pending && message.sequence > incomingSequence)
      incomingSequence = message.sequence;
    const size_t existing = findMessage(message.fromPapa, message.clientMessageId);
    if (existing < historyCount)
      history[existing] = std::move(message);
    else
    {
      if (historyCount == kHistorySize)
      {
        // Confirmed entries are sorted first. Never evict the unsent local packet.
        size_t oldest = 0;
        while (oldest < historyCount && history[oldest].pending) ++oldest;
        if (oldest == historyCount) return;
        if (!message.pending && message.sequence <= history[oldest].sequence) return;
        for (size_t i = oldest + 1; i < historyCount; ++i)
          history[i - 1] = std::move(history[i]);
        --historyCount;
      }
      history[historyCount++] = std::move(message);
    }
    sortHistory();
  }

  void emit(ApiEvent *event)
  {
    if (event && xQueueSend(events, &event, portMAX_DELAY) != pdTRUE) delete event;
  }

  void status(chat_api::State state, const char *description)
  {
    if (workerState == state && workerStatus == description) return;
    ApiEvent *event = new (std::nothrow) ApiEvent;
    if (!event) return;
    workerState = state;
    workerStatus = description;
    Serial.printf("Chat API state: %u, free heap: %u\n",
                  static_cast<unsigned>(state), ESP.getFreeHeap());
    event->state = state;
    event->status = description;
    emit(event);
  }

  bool storePending(const String &packet)
  {
    Preferences storage;
    if (!storage.begin(kStorage, false)) return false;
    const bool saved = storage.putString(kPending, packet) == packet.length();
    storage.end();
    return saved;
  }

  bool clearPending()
  {
    Preferences storage;
    if (!storage.begin(kStorage, false)) return false;
    const bool cleared = !storage.isKey(kPending) || storage.remove(kPending);
    storage.end();
    return cleared;
  }

  // HTTPClient removes chunk framing while this sink caps the decoded body.
  class LimitedBody : public Stream
  {
  public:
    String body;
    bool overflow = false;
    LimitedBody() { body.reserve(kMaxResponseBytes); }
    size_t write(uint8_t value) override { return write(&value, 1); }
    size_t write(const uint8_t *data, size_t count) override
    {
      if (count > kMaxResponseBytes - body.length()) { overflow = true; return 0; }
      return body.concat(reinterpret_cast<const char *>(data), count) ? count : 0;
    }
    int available() override { return 0; }
    int read() override { return -1; }
    int peek() override { return -1; }
    void flush() override {}
  };

  int request(const String &path, const String *packet, String &body)
  {
    WiFiClientSecure client;
    client.setCACert(kChatApiRootCa);
    client.setHandshakeTimeout(10);
    client.setTimeout(10);
    HTTPClient http;
    http.setConnectTimeout(5000);
    http.setTimeout(10000);
    http.setFollowRedirects(HTTPC_DISABLE_FOLLOW_REDIRECTS);
    http.setReuse(false);
    if (!http.begin(client, baseUrl + path)) return -1;
    http.addHeader("Authorization", String("Bearer ") + LUBO_DEVICE_API_TOKEN);
    http.addHeader("Accept", "application/json");
    const char *responseHeaders[] = {"Content-Type"};
    http.collectHeaders(responseHeaders, 1);
    if (packet) http.addHeader("Content-Type", "application/json");
    const int code = packet ? http.POST(*packet) : http.GET();
    if (code > 0)
    {
      LimitedBody sink;
      const int length = http.getSize();
      const String type = http.header("Content-Type");
      if (length > static_cast<int>(kMaxResponseBytes) ||
          !type.startsWith("application/json") || http.writeToStream(&sink) < 0 || sink.overflow)
      {
        http.end();
        return -2;
      }
      body = std::move(sink.body);
    }
    http.end();
    return code;
  }

  void requestError(int code)
  {
    const char *description = "API nicht erreichbar. Neuer Versuch folgt.";
    if (code == 401 || code == 403) description = "API-Token ungueltig. Zugang pruefen.";
    else if (code == 409) description = "Nachrichtenkonflikt. Paket bleibt gespeichert.";
    else if (code == 400 || code == 413) description = "API lehnt das Nachrichtenformat ab.";
    else if (code == 503) description = "Nachrichtenserver derzeit nicht verfuegbar.";
    else if (code == -2 || code == 200 || code == 201) description = "Ungueltige API-Antwort. Neuer Versuch folgt.";
    status(chat_api::State::Error, description);
    Serial.printf("Chat API request failed: HTTP %d\n", code);
  }

  const char *stringField(const cJSON *object, const char *key)
  {
    const cJSON *value = cJSON_GetObjectItemCaseSensitive(object, key);
    return cJSON_IsString(value) && value->valuestring ? value->valuestring : nullptr;
  }

  bool sequenceField(const cJSON *object, const char *key, uint64_t &sequence)
  {
    const cJSON *value = cJSON_GetObjectItemCaseSensitive(object, key);
    if (!cJSON_IsNumber(value) || !std::isfinite(value->valuedouble) ||
        value->valuedouble < 0 || value->valuedouble > 9007199254740991.0 ||
        std::floor(value->valuedouble) != value->valuedouble) return false;
    sequence = static_cast<uint64_t>(value->valuedouble);
    return true;
  }

  void cacheFailure(unsigned code)
  {
    Serial.printf("Chat cache skipped: code=%u, failures=%lu\n", code,
                  static_cast<unsigned long>(++cacheFailures));
  }

  bool makeCacheScope()
  {
    mbedtls_sha256_context context;
    mbedtls_sha256_init(&context);
    unsigned char digest[32];
    const unsigned char separator = 0;
    int result = mbedtls_sha256_starts_ret(&context, 0);
    for (const char *part : {baseUrl.c_str(), LUBO_DEVICE_API_TOKEN, LUBO_MESSAGE_KEY_HEX})
    {
      if (result == 0)
        result = mbedtls_sha256_update_ret(&context,
            reinterpret_cast<const unsigned char *>(part), std::strlen(part));
      if (result == 0) result = mbedtls_sha256_update_ret(&context, &separator, 1);
    }
    if (result == 0) result = mbedtls_sha256_finish_ret(&context, digest);
    mbedtls_sha256_free(&context);
    if (result != 0) return false;
    char hex[65];
    constexpr char digits[] = "0123456789abcdef";
    for (size_t i = 0; i < sizeof(digest); ++i)
    {
      hex[2 * i] = digits[digest[i] >> 4];
      hex[2 * i + 1] = digits[digest[i] & 15];
    }
    hex[64] = '\0';
    cacheScope = hex;
    return cacheScope.length() == 64;
  }

  bool exactFields(const cJSON *object, const char *const *names, size_t count)
  {
    if (!cJSON_IsObject(object) || cJSON_GetArraySize(object) != static_cast<int>(count)) return false;
    for (size_t i = 0; i < count; ++i)
      if (!cJSON_GetObjectItemCaseSensitive(object, names[i])) return false;
    return true;
  }

  // Only the server's encrypted message fields are eligible for persistence.
  bool storedPacket(const cJSON *packet, uint64_t &sequence, const char *&identity,
                    bool &fromPapa)
  {
    static const char *const names[] = {"id", "senderId", "sequence", "createdAt",
        "encryptionVersion", "clientMessageId", "keyId", "nonce", "ciphertext", "tag"};
    if (!exactFields(packet, names, sizeof(names) / sizeof(names[0]))) return false;
    const char *id = stringField(packet, "id");
    const char *sender = stringField(packet, "senderId");
    const char *created = stringField(packet, "createdAt");
    identity = stringField(packet, "clientMessageId");
    if (!id || std::strlen(id) != 24 || !sender || !created || std::strlen(created) != 24 ||
        !identity || std::strlen(identity) != 36 || !sequenceField(packet, "sequence", sequence) ||
        sequence == 0 || (std::strcmp(sender, "papa") != 0 && std::strcmp(sender, "luisa") != 0))
      return false;
    for (size_t i = 0; i < 24; ++i)
      if (!((id[i] >= '0' && id[i] <= '9') || (id[i] >= 'a' && id[i] <= 'f'))) return false;
    for (size_t i = 0; i < 24; ++i)
    {
      const char expected = i == 4 || i == 7 ? '-' : i == 10 ? 'T' :
          i == 13 || i == 16 ? ':' : i == 19 ? '.' : i == 23 ? 'Z' : '\0';
      if (expected ? created[i] != expected : created[i] < '0' || created[i] > '9') return false;
    }
    fromPapa = std::strcmp(sender, "papa") == 0;
    return true;
  }

  void loadCache(Preferences &storage)
  {
    cachedPackets.reset(cJSON_CreateArray());
    workerStartCursor = 0;
    if (cacheScope.length() != 64) { cacheFailure(1); return; }
    if (!storage.isKey(kHistory)) { Serial.println("Chat cache miss: absent"); return; }
    const size_t length = storage.getBytesLength(kHistory);
    if (length == 0 || length > kMaxCacheBytes)
    { Serial.println("Chat cache miss: size-or-type"); return; }
    std::unique_ptr<char[]> blob(new (std::nothrow) char[length + 1]);
    if (!blob) { cacheFailure(1); return; }
    if (storage.getBytes(kHistory, blob.get(), length) != length ||
        std::memchr(blob.get(), '\0', length))
    { Serial.println("Chat cache miss: read"); return; }
    blob[length] = '\0';
    Json snapshot(cJSON_ParseWithLengthOpts(blob.get(), length + 1, nullptr, true), cJSON_Delete);
    static const char *const names[] = {"version", "scope", "cursor", "messages"};
    const cJSON *version = cJSON_GetObjectItemCaseSensitive(snapshot.get(), "version");
    const char *scope = stringField(snapshot.get(), "scope");
    if (!exactFields(snapshot.get(), names, 4) || !cJSON_IsNumber(version) || version->valuedouble != 1)
    { Serial.println("Chat cache miss: format"); return; }
    if (!scope || cacheScope != scope)
    { Serial.println("Chat cache miss: scope"); return; }
    const cJSON *packets = cJSON_GetObjectItemCaseSensitive(snapshot.get(), "messages");
    uint64_t cursor = 0;
    const int count = cJSON_GetArraySize(packets);
    if (!cJSON_IsArray(packets) || count < 1 || count > static_cast<int>(kHistorySize) ||
        !sequenceField(snapshot.get(), "cursor", cursor))
    { Serial.println("Chat cache miss: cursor"); return; }
    chat_api::Message restored[kHistorySize];
    uint64_t previous = 0;
    for (int i = 0; i < count; ++i)
    {
      const cJSON *packet = cJSON_GetArrayItem(packets, i);
      const char *identity = nullptr;
      auto &message = restored[i];
      if (!storedPacket(packet, message.sequence, identity, message.fromPapa) ||
          message.sequence <= previous || !chat_crypto::decrypt(packet, message.text))
      { Serial.println("Chat cache miss: packet"); return; }
      message.clientMessageId = identity;
      message.authenticated = true;
      if (message.clientMessageId.length() != 36)
      { cacheFailure(1); return; }
      for (int j = 0; j < i; ++j)
        if (restored[j].fromPapa == message.fromPapa && restored[j].clientMessageId == message.clientMessageId)
        { Serial.println("Chat cache miss: duplicate"); return; }
      previous = message.sequence;
    }
    if (previous != cursor) { Serial.println("Chat cache miss: cursor"); return; }
    cachedPackets.reset(cJSON_DetachItemFromObjectCaseSensitive(snapshot.get(), "messages"));
    workerStartCursor = cursor;
    for (int i = 0; i < count; ++i) upsertMessage(std::move(restored[i]));
    Serial.printf("Chat cache loaded: count=%d, cursor=%llu\n", count,
                  static_cast<unsigned long long>(cursor));
  }

  // The runtime suffix may move ahead of the persisted snapshot after a write
  // failure. Keeping the old blob and cursor intact makes reboot replay safe.
  void cacheReceived(const cJSON *packet, uint64_t cursor)
  {
    if (cacheScope.length() != 64) { cacheFailure(1); return; }
    if (!cachedPackets) cachedPackets.reset(cJSON_CreateArray());
    Json copy(cJSON_Duplicate(packet, true), cJSON_Delete);
    if (!cachedPackets || !copy || !cJSON_AddItemToArray(cachedPackets.get(), copy.get()))
    {
      cachedPackets.reset();
      cacheFailure(1);
      return;
    }
    copy.release();
    while (cJSON_GetArraySize(cachedPackets.get()) > static_cast<int>(kHistorySize))
      cJSON_DeleteItemFromArray(cachedPackets.get(), 0);
    for (;;)
    {
      Json snapshot(cJSON_CreateObject(), cJSON_Delete);
      if (!snapshot || !cJSON_AddNumberToObject(snapshot.get(), "version", 1) ||
          !cJSON_AddStringToObject(snapshot.get(), "scope", cacheScope.c_str()) ||
          !cJSON_AddNumberToObject(snapshot.get(), "cursor", static_cast<double>(cursor)) ||
          !cJSON_AddItemReferenceToObject(snapshot.get(), "messages", cachedPackets.get()))
      { cachedPackets.reset(); cacheFailure(1); return; }
      char *serialized = cJSON_PrintUnformatted(snapshot.get());
      if (!serialized) { cachedPackets.reset(); cacheFailure(1); return; }
      const size_t length = std::strlen(serialized);
      const int count = cJSON_GetArraySize(cachedPackets.get());
      if (length > kMaxCacheBytes)
      {
        cJSON_free(serialized);
        cJSON_DeleteItemFromArray(cachedPackets.get(), 0);
        if (count > 1) continue;
        // A single large message is delivered normally; a later small message
        // starts a fresh cache suffix instead of permanently stalling polling.
        cacheFailure(2);
        return;
      }
      Preferences storage;
      const bool opened = storage.begin(kStorage, false);
      // NVS strings are limited to 4000 bytes; store one atomic JSON blob.
      const bool saved = opened && storage.putBytes(kHistory, serialized, length) == length;
      storage.end();
      cJSON_free(serialized);
      if (!saved) { cacheFailure(3); return; }
      Serial.printf("Chat cache committed: count=%d, cursor=%llu, bytes=%u\n", count,
                    static_cast<unsigned long long>(cursor), static_cast<unsigned>(length));
      return;
    }
  }

  bool sendPending()
  {
    status(chat_api::State::Sending, "Nachricht wird gesendet ...");
    String body;
    const int code = request("/api/v1/messages", &outbound, body);
    if (code != 200 && code != 201) { requestError(code); return false; }
    Json response(cJSON_Parse(body.c_str()), cJSON_Delete);
    Json packet(cJSON_Parse(outbound.c_str()), cJSON_Delete);
    const cJSON *message = cJSON_GetObjectItemCaseSensitive(response.get(), "message");
    const char *sender = stringField(message, "senderId");
    uint64_t sequence = 0;
    bool same = cJSON_IsObject(message) && sender && String(sender) == "luisa" &&
                sequenceField(message, "sequence", sequence) && sequence > 0;
    for (const char *name : {"clientMessageId", "keyId", "nonce", "ciphertext", "tag"})
    {
      const char *left = stringField(message, name);
      const char *right = stringField(packet.get(), name);
      same = same && left && right && std::strcmp(left, right) == 0;
    }
    if (!same) { requestError(code); return false; }
    std::unique_ptr<ApiEvent> confirmed(new (std::nothrow) ApiEvent);
    if (!confirmed)
    {
      status(chat_api::State::Error, "Zu wenig Speicher. Sendung bleibt gespeichert.");
      return false;
    }
    const char *identity = stringField(message, "clientMessageId");
    confirmed->kind = EventKind::Sent;
    confirmed->message.clientMessageId = identity;
    confirmed->message.sequence = sequence;
    if (confirmed->message.clientMessageId.length() != std::strlen(identity))
    {
      status(chat_api::State::Error, "Zu wenig Speicher. Sendung bleibt gespeichert.");
      return false;
    }
    // Keep the exact packet across errors and resets until local completion succeeds.
    if (!clearPending())
    {
      status(chat_api::State::Error, "Gesendet. Lokaler Abschluss wird wiederholt.");
      return false;
    }
    outbound = "";
    emit(confirmed.release());
    status(chat_api::State::Ready, "Nachricht gesendet.");
    // The POST sequence is deliberately not used as the GET cursor.
    return true;
  }

  bool poll(uint64_t &cursor, bool &hasMore)
  {
    char query[96];
    snprintf(query, sizeof(query), "/api/v1/messages?after=%llu&limit=1",
             static_cast<unsigned long long>(cursor));
    String body;
    const bool logFirst = firstPoll;
    firstPoll = false;
    const int code = request(query, nullptr, body);
    if (code != 200)
    {
      if (logFirst) Serial.printf("Chat API first GET: after=%llu, count=0, HTTP=%d\n",
          static_cast<unsigned long long>(cursor), code);
      requestError(code);
      return false;
    }
    Json response(cJSON_Parse(body.c_str()), cJSON_Delete);
    const cJSON *messages = cJSON_GetObjectItemCaseSensitive(response.get(), "messages");
    const cJSON *more = cJSON_GetObjectItemCaseSensitive(response.get(), "hasMore");
    const cJSON *hasNew = cJSON_GetObjectItemCaseSensitive(response.get(), "hasNewMessages");
    uint64_t next = 0;
    const int count = cJSON_GetArraySize(messages);
    if (logFirst) Serial.printf("Chat API first GET: after=%llu, count=%d, HTTP=%d\n",
        static_cast<unsigned long long>(cursor), count, code);
    if (!cJSON_IsArray(messages) || count > 1 || !cJSON_IsBool(more) || !cJSON_IsBool(hasNew) ||
        cJSON_IsTrue(hasNew) != (count > 0) || !sequenceField(response.get(), "nextCursor", next) ||
        (count == 0 && (next != cursor || cJSON_IsTrue(more))))
    { requestError(code); return false; }
    hasMore = cJSON_IsTrue(more);
    if (count == 1)
    {
      const cJSON *message = cJSON_GetArrayItem(messages, 0);
      const char *identity = nullptr;
      bool fromPapa = false;
      uint64_t sequence = 0;
      if (!storedPacket(message, sequence, identity, fromPapa) || sequence <= cursor || sequence != next)
      { requestError(code); return false; }
      ApiEvent *event = new (std::nothrow) ApiEvent;
      if (!event) { status(chat_api::State::Error, "Zu wenig Speicher. Neuer Versuch folgt."); return false; }
      event->kind = EventKind::Received;
      event->message.clientMessageId = identity;
      if (event->message.clientMessageId.length() != 36)
      {
        delete event;
        status(chat_api::State::Error, "Zu wenig Speicher. Neuer Versuch folgt.");
        return false;
      }
      event->message.sequence = sequence;
      event->message.fromPapa = fromPapa;
      event->message.authenticated = chat_crypto::decrypt(message, event->message.text);
      if (!event->message.authenticated)
        event->message.text = "Nachricht nicht entschluesselbar. Gemeinsamen Schluessel pruefen.";
      cacheReceived(message, next);
      emit(event);
      cursor = next;
    }
    status(chat_api::State::Ready, hasMore ? "Chatverlauf wird geladen ..." : "API verbunden.");
    return true;
  }

  void worker(void *)
  {
    uint64_t cursor = workerStartCursor;
    chat_api::PollSchedule polling;
    uint32_t nextSend = 0;
    uint32_t timeStarted = 0;
    uint32_t timeRetry = 0;
    bool syncingTime = false;
    bool sendFailed = false;
    String sendError;
    for (;;)
    {
      polling.setRestMode(restModeRequested.load(std::memory_order_relaxed), millis());
      Command *raw = nullptr;
      while (xQueueReceive(commands, &raw, 0) == pdTRUE)
      {
        std::unique_ptr<Command> command(raw);
        if (command->send)
        {
          // send() has already encrypted and persisted this exact packet.
          outbound = std::move(command->packet);
          nextSend = 0;
          sendFailed = false;
          sendError = "";
        }
        else { polling.requestNow(); nextSend = 0; timeRetry = 0; }
      }
      if (WiFi.status() != WL_CONNECTED)
      {
        status(chat_api::State::Offline, "Warte auf WLAN.");
        polling.requestNow();
        vTaskDelay(pdMS_TO_TICKS(100));
        continue;
      }
      if (time(nullptr) < 1767225600) // 2026-01-01: no certificate checks with an unset clock.
      {
        if (!syncingTime && due(timeRetry))
        {
          configTime(0, 0, "pool.ntp.org", "time.google.com", "time.nist.gov");
          syncingTime = true;
          timeStarted = millis();
          status(chat_api::State::Connecting, "Uhrzeit fuer sichere Verbindung wird geladen.");
        }
        if (syncingTime && millis() - timeStarted >= 20000)
        {
          syncingTime = false;
          timeRetry = millis() + 30000;
          status(chat_api::State::Error, "Keine Uhrzeit. Internetzugang pruefen.");
        }
        vTaskDelay(pdMS_TO_TICKS(100));
        continue;
      }
      syncingTime = false;
      polling.setRestMode(restModeRequested.load(std::memory_order_relaxed), millis());
      if (polling.due(millis()))
      {
        if (workerState == chat_api::State::Offline || workerState == chat_api::State::NotConfigured)
          status(chat_api::State::Connecting, "LuBo verbindet sich mit der API ...");
        bool more = false;
        const bool success = poll(cursor, more);
        if (success && sendFailed && !outbound.isEmpty())
          status(chat_api::State::Error, sendError.c_str());
        polling.completed(millis(), success, more);
      }
      // On boot/awake reconnect receive new messages before retrying
      // a saved outgoing packet. POST results never alter the receive cursor.
      if (!outbound.isEmpty() && due(nextSend))
      {
        const bool sent = sendPending();
        sendFailed = !sent;
        sendError = sent ? String() : workerStatus;
        nextSend = millis() + kRetryMs;
        if (sent) polling.requestNow();
      }
      vTaskDelay(pdMS_TO_TICKS(50));
    }
  }

  bool validToken(const char *token)
  {
    const size_t length = std::strlen(token);
    if (length < 32 || length > 256) return false;
    for (size_t i = 0; i < length; ++i)
      if (!((token[i] >= 'a' && token[i] <= 'z') || (token[i] >= 'A' && token[i] <= 'Z') ||
            (token[i] >= '0' && token[i] <= '9') || token[i] == '_' || token[i] == '-')) return false;
    return true;
  }
}

namespace chat_api
{
  void begin()
  {
    baseUrl = LUBO_API_URL;
    while (baseUrl.endsWith("/")) baseUrl.remove(baseUrl.length() - 1);
    if (!baseUrl.startsWith("https://") || !validToken(LUBO_DEVICE_API_TOKEN) ||
        !chat_crypto::configure(LUBO_MESSAGE_KEY_HEX)) return;
    Preferences storage;
    if (!storage.begin(kStorage, false))
    {
      currentState = State::Error;
      currentStatus = "Nachrichtenspeicher nicht lesbar. Bitte neu starten.";
      return;
    }
    if (!makeCacheScope()) cacheFailure(1);
    loadCache(storage);
    const bool stored = storage.isKey(kPending);
    outbound = storage.getString(kPending, "");
    storage.end();
    if (stored && outbound.isEmpty())
    {
      currentState = State::Error;
      currentStatus = "Gespeicherte Sendung nicht lesbar. Bitte pruefen.";
      pendingMessage = true;
      return;
    }
    if (!outbound.isEmpty())
    {
      Json packet(cJSON_Parse(outbound.c_str()), cJSON_Delete);
      String text;
      if (!chat_crypto::decrypt(packet.get(), text))
      {
        currentState = State::Error;
        currentStatus = "Gespeicherte Sendung passt nicht zum Schluessel.";
        pendingMessage = true;
        return;
      }
      Message restored;
      restored.text = std::move(text);
      restored.clientMessageId = stringField(packet.get(), "clientMessageId");
      restored.authenticated = true;
      restored.pending = true;
      if (restored.clientMessageId.length() != 36)
      {
        currentState = State::Error;
        currentStatus = "Gespeicherte Sendung nicht lesbar. Bitte pruefen.";
        pendingMessage = true;
        return;
      }
      upsertMessage(std::move(restored));
    }
    pendingMessage = !outbound.isEmpty();
    events = xQueueCreate(4, sizeof(ApiEvent *));
    commands = xQueueCreate(2, sizeof(Command *));
    if (!events || !commands || xTaskCreate(worker, "chat-api", 10240, nullptr, 1, nullptr) != pdPASS)
    {
      if (events) vQueueDelete(events);
      if (commands) vQueueDelete(commands);
      events = nullptr;
      commands = nullptr;
      currentState = State::Error;
      currentStatus = "API-Task konnte nicht gestartet werden.";
      return;
    }
    currentState = State::Connecting;
    currentStatus = "LuBo verbindet sich mit der API ...";
    ++changes;
  }

  void update()
  {
    ApiEvent *raw = nullptr;
    while (events && xQueueReceive(events, &raw, 0) == pdTRUE)
    {
      std::unique_ptr<ApiEvent> event(raw);
      if (event->kind == EventKind::Status)
      {
        currentState = event->state;
        currentStatus = event->status;
      }
      else if (event->kind == EventKind::Sent)
      {
        const size_t existing = findMessage(false, event->message.clientMessageId);
        if (existing < historyCount)
        {
          history[existing].sequence = event->message.sequence;
          history[existing].pending = false;
          sortHistory();
        }
        pendingMessage = false;
        ++confirmedSends;
      }
      else upsertMessage(std::move(event->message));
      ++changes;
    }
  }

  State state() { return currentState; }
  const String &status() { return currentStatus; }
  bool pending() { return pendingMessage; }
  uint32_t sentCount() { return confirmedSends; }
  uint32_t revision() { return changes; }
  uint64_t newestIncomingSequence() { return incomingSequence; }
  size_t messageCount() { return historyCount; }
  const Message &message(size_t index) { return index < historyCount ? history[index] : emptyMessage; }

  bool send(const String &text)
  {
    if (!commands || pendingMessage || WiFi.status() != WL_CONNECTED ||
        text.isEmpty() || text.length() > kMaxOutgoingBytes ||
        uxQueueSpacesAvailable(commands) == 0) return false;
    std::unique_ptr<Command> command(new (std::nothrow) Command);
    if (!command || !chat_crypto::encrypt(text, command->packet)) return false;
    Json packet(cJSON_Parse(command->packet.c_str()), cJSON_Delete);
    const char *identity = stringField(packet.get(), "clientMessageId");
    if (!identity || std::strlen(identity) != 36) return false;
    Message local;
    local.text = text;
    local.clientMessageId = identity;
    local.authenticated = true;
    local.pending = true;
    if (local.text.length() != text.length() || local.clientMessageId.length() != 36 ||
        !storePending(command->packet)) return false;
    command->send = true;
    Command *queued = command.get();
    // The UI is the only producer; a checked free slot cannot be taken meanwhile.
    if (xQueueSend(commands, &queued, 0) != pdTRUE)
    {
      if (!clearPending())
      {
        pendingMessage = true;
        currentState = State::Error;
        currentStatus = "Nachricht gespeichert. Bitte neu starten.";
        ++changes;
      }
      return false;
    }
    command.release();
    pendingMessage = true;
    upsertMessage(std::move(local));
    ++changes;
    return true;
  }

  void retry()
  {
    if (!commands) return;
    Command *command = new (std::nothrow) Command;
    if (command && xQueueSend(commands, &command, 0) != pdTRUE) delete command;
  }

  void setRestMode(bool resting)
  {
    restModeRequested.store(resting, std::memory_order_relaxed);
  }
}
