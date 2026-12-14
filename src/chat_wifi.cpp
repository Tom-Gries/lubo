#include "chat_wifi.h"

#include <Preferences.h>
#include <WiFi.h>
#include <esp_wifi.h>
#include <esp_heap_caps.h>
#include <atomic>
#include <cstring>

namespace
{
  constexpr size_t kMaxNetworks = 20;
  constexpr uint32_t kTimeoutMs = 20000;
  constexpr uint32_t kCredentialsMagic = 0x57494631;
  constexpr char kPreferencesNamespace[] = "chat-wifi";
  constexpr char kCredentialsKey[] = "credentials";

  // One NVS blob keeps SSID and password together when a write is interrupted.
  struct Credentials
  {
    uint32_t magic;
    char ssid[33];
    char password[65];
  };

  chat_wifi::State currentState = chat_wifi::State::Error;
  String statusMessage;
  String scanNotice;
  chat_wifi::Network networks[kMaxNetworks];
  const chat_wifi::Network emptyNetwork{"", 0, false, false};
  size_t networksCount = 0;
  uint32_t operationStarted = 0;
  String savedSsid;
  String savedPassword;
  String pendingSsid;
  String pendingPassword;
  bool automaticAttempt = false;
  bool credentialsStored = false;
  std::atomic<int> scanEventStatus{-1};
  std::atomic<unsigned> scanEventCount{0};
  bool scanSoftTimeoutReported = false;

  bool validSsid(const String &value)
  {
    return value.length() > 0 && value.length() <= 32 &&
           std::strlen(value.c_str()) == value.length();
  }

  bool validPassword(const String &value)
  {
    // An empty password is valid only for an open network.
    if (value.length() == 0)
      return true;
    if (value.length() < 8 || value.length() > 64)
      return false;
    for (size_t i = 0; i < value.length(); ++i)
    {
      const unsigned char c = static_cast<unsigned char>(value[i]);
      if (value.length() == 64)
      {
        if (!((c >= '0' && c <= '9') || (c >= 'a' && c <= 'f') ||
              (c >= 'A' && c <= 'F')))
          return false;
      }
      else if (c < 32 || c > 126)
        return false;
    }
    return true;
  }

  void loadCredentials()
  {
    savedSsid = "";
    savedPassword = "";
    credentialsStored = false;
    Preferences preferences;
    if (!preferences.begin(kPreferencesNamespace, true))
      return;
    Credentials credentials{};
    const bool loaded = preferences.getBytesLength(kCredentialsKey) == sizeof(credentials) &&
                        preferences.getBytes(kCredentialsKey, &credentials, sizeof(credentials)) == sizeof(credentials);
    preferences.end();
    if (!loaded || credentials.magic != kCredentialsMagic ||
        std::memchr(credentials.ssid, '\0', sizeof(credentials.ssid)) == nullptr ||
        std::memchr(credentials.password, '\0', sizeof(credentials.password)) == nullptr)
      return;
    if (validSsid(credentials.ssid) && validPassword(credentials.password))
    {
      savedSsid = credentials.ssid;
      savedPassword = credentials.password;
      credentialsStored = true;
    }
  }

  bool saveCredentials()
  {
    if (credentialsStored && pendingSsid == savedSsid && pendingPassword == savedPassword)
      return true;
    Credentials credentials{};
    credentials.magic = kCredentialsMagic;
    pendingSsid.toCharArray(credentials.ssid, sizeof(credentials.ssid));
    pendingPassword.toCharArray(credentials.password, sizeof(credentials.password));
    Preferences preferences;
    if (!preferences.begin(kPreferencesNamespace, false))
      return false;
    const bool saved = preferences.putBytes(kCredentialsKey, &credentials, sizeof(credentials)) == sizeof(credentials);
    preferences.end();
    return saved;
  }

  bool supportedAuthentication(wifi_auth_mode_t authentication)
  {
    return authentication == WIFI_AUTH_OPEN || authentication == WIFI_AUTH_WPA_PSK ||
           authentication == WIFI_AUTH_WPA2_PSK || authentication == WIFI_AUTH_WPA_WPA2_PSK ||
           authentication == WIFI_AUTH_WPA2_WPA3_PSK;
  }

  void collectNetworks(int16_t count)
  {
    networksCount = 0;
    size_t invalidNames = 0;
    // Arduino's result accessors accept an 8-bit index.
    for (int16_t i = 0; i < count && i < 256; ++i)
    {
      const uint8_t scanIndex = static_cast<uint8_t>(i);
      const String name = WiFi.SSID(scanIndex);
      if (!validSsid(name))
      {
        ++invalidNames;
        continue;
      }
      const int32_t strength = WiFi.RSSI(scanIndex);
      size_t index = 0;
      for (; index < networksCount; ++index)
        if (networks[index].ssid == name)
          break;
      if (index < networksCount)
      {
        if (networks[index].rssi >= strength)
          continue;
      }
      else if (networksCount < kMaxNetworks)
        ++networksCount;
      else
      {
        index = 0;
        for (size_t j = 1; j < networksCount; ++j)
          if (networks[j].rssi < networks[index].rssi)
            index = j;
        if (networks[index].rssi >= strength)
          continue;
      }
      const wifi_auth_mode_t authentication = WiFi.encryptionType(scanIndex);
      networks[index] = {name, strength, authentication == WIFI_AUTH_OPEN,
                         supportedAuthentication(authentication)};
    }
    for (size_t i = 1; i < networksCount; ++i)
      for (size_t j = i; j > 0 && networks[j].rssi > networks[j - 1].rssi; --j)
      {
        const chat_wifi::Network temporary = networks[j - 1];
        networks[j - 1] = networks[j];
        networks[j] = temporary;
      }
    Serial.printf("WLAN scan result: raw=%d, visible=%u, invalid_names=%u, elapsed=%lu ms\n",
                  count, static_cast<unsigned>(networksCount), static_cast<unsigned>(invalidNames),
                  static_cast<unsigned long>(millis() - operationStarted));
    WiFi.scanDelete();
    currentState = chat_wifi::State::Selecting;
    statusMessage = scanNotice.length() ? scanNotice :
                    networksCount ? "WLAN auswaehlen." : "Kein WLAN gefunden. Erneut suchen.";
  }

  void startScan(const String &notice)
  {
    if (currentState == chat_wifi::State::Scanning)
      return;
    WiFi.setAutoReconnect(false);
    WiFi.disconnect(false, false);
    WiFi.scanDelete();
    pendingSsid = "";
    pendingPassword = "";
    automaticAttempt = false;
    networksCount = 0;
    scanNotice = notice;
    if (!WiFi.mode(WIFI_STA))
    {
      currentState = chat_wifi::State::Error;
      statusMessage = "WLAN konnte nicht gestartet werden.";
      return;
    }
    currentState = chat_wifi::State::Scanning;
    operationStarted = millis();
    statusMessage = "WLAN wird gesucht...";
    scanEventCount.store(0, std::memory_order_relaxed);
    scanEventStatus.store(-1, std::memory_order_release);
    scanSoftTimeoutReported = false;
    const int16_t result = WiFi.scanNetworks(true, false);
    Serial.printf("WLAN scan start: result=%d, mode=%d, heap=%u\n",
                  result, static_cast<int>(WiFi.getMode()), ESP.getFreeHeap());
    if (result >= 0)
      collectNetworks(result);
    else if (result != WIFI_SCAN_RUNNING)
    {
      currentState = chat_wifi::State::Error;
      statusMessage = "WLAN-Suche fehlgeschlagen. Erneut suchen.";
    }
  }

  void failConnection(const char *reason)
  {
    WiFi.disconnect(false, false);
    pendingPassword = "";
    if (automaticAttempt)
      startScan("Gespeichertes WLAN nicht erreichbar. Bitte WLAN auswaehlen.");
    else
    {
      currentState = chat_wifi::State::Error;
      statusMessage = reason;
    }
  }

  bool startConnection(const String &name, const String &password, bool automatic)
  {
    WiFi.setAutoReconnect(false);
    WiFi.disconnect(false, false);
    WiFi.scanDelete();
    pendingSsid = name;
    pendingPassword = password;
    automaticAttempt = automatic;
    operationStarted = millis();
    currentState = chat_wifi::State::Connecting;
    statusMessage = automatic ? "Verbinde mit gespeichertem WLAN..." : "Verbindung wird hergestellt...";
    // The core defaults to WPA2 minimum security; explicitly allow open/WPA too.
    WiFi.setMinSecurity(WIFI_AUTH_OPEN);
    // begin() also returns the previous asynchronous station status. In
    // particular, a prior failed attempt may still report WL_CONNECT_FAILED
    // before the new driver's events arrive; evaluate it in update() instead.
    WiFi.begin(name.c_str(), password.length() ? password.c_str() : nullptr);
    return true;
  }
}

void chat_wifi::begin()
{
  static bool scanDiagnosticsRegistered = false;
  if (!scanDiagnosticsRegistered)
  {
    WiFi.onEvent([](arduino_event_id_t, arduino_event_info_t info)
    {
      Serial.printf("WLAN scan event: status=%lu, APs=%u, id=%u, heap=%u, largest=%u\n",
                    static_cast<unsigned long>(info.wifi_scan_done.status),
                    static_cast<unsigned>(info.wifi_scan_done.number),
                    static_cast<unsigned>(info.wifi_scan_done.scan_id), ESP.getFreeHeap(),
                    static_cast<unsigned>(heap_caps_get_largest_free_block(MALLOC_CAP_8BIT)));
      // Der Core setzt sein DONE-Bit vor diesem Callback. Ergebnisse erst
      // auswerten, wenn auch der echte Abschlussstatus veroeffentlicht ist.
      scanEventCount.store(info.wifi_scan_done.number, std::memory_order_relaxed);
      scanEventStatus.store(static_cast<int>(info.wifi_scan_done.status), std::memory_order_release);
    }, ARDUINO_EVENT_WIFI_SCAN_DONE);
    scanDiagnosticsRegistered = true;
  }
  WiFi.persistent(false);
  loadCredentials();
  if (!WiFi.mode(WIFI_STA))
  {
    currentState = State::Error;
    statusMessage = "WLAN konnte nicht gestartet werden.";
    return;
  }
  if (savedSsid.length())
    startConnection(savedSsid, savedPassword, true);
  else
    scan();
}

void chat_wifi::update()
{
  if (currentState == State::Scanning)
  {
    const int16_t result = WiFi.scanComplete();
    const int driverStatus = scanEventStatus.load(std::memory_order_acquire);
    if (driverStatus == 0 && result >= 0)
    {
      if (result == 0 && scanEventCount.load(std::memory_order_relaxed) > 0)
      {
        WiFi.scanDelete();
        currentState = State::Error;
        statusMessage = "WLANs erkannt, Lesen fehlgeschlagen. Erneut suchen.";
      }
      else collectNetworks(result);
    }
    else if (driverStatus > 0)
    {
      WiFi.scanDelete();
      currentState = State::Error;
      statusMessage = "WLAN-Suche fehlgeschlagen. Erneut suchen.";
    }
    else if (millis() - operationStarted >= kTimeoutMs)
    {
      Serial.printf("WLAN scan error: result=%d, elapsed=%lu ms\n", result,
                    static_cast<unsigned long>(millis() - operationStarted));
      esp_wifi_scan_stop();
      WiFi.scanDelete();
      currentState = State::Error;
      statusMessage = "WLAN-Suche fehlgeschlagen. Erneut suchen.";
    }
    else if (result == WIFI_SCAN_FAILED && !scanSoftTimeoutReported)
    {
      // Arduino 2.0.17 meldet nach 6 s bereits -2, obwohl der Funkchip noch
      // sucht. Nicht abbrechen: auf SCAN_DONE oder unsere 20-s-Frist warten.
      scanSoftTimeoutReported = true;
      Serial.println("WLAN scan: Core-Softtimeout; warte weiter auf Treiberabschluss.");
    }
  }
  else if (currentState == State::Connecting)
  {
    const wl_status_t status = WiFi.status();
    if (status == WL_CONNECTED && WiFi.SSID() == pendingSsid)
    {
      const bool saved = saveCredentials();
      credentialsStored = saved;
      // Keep the successful credentials for reconnects in this running session,
      // even if flash storage is unavailable. The prior NVS entry stays intact.
      savedSsid = pendingSsid;
      savedPassword = pendingPassword;
      pendingPassword = "";
      currentState = State::Connected;
      statusMessage = saved ? "Mit WLAN verbunden." : "Verbunden. Zugang konnte nicht gespeichert werden.";
    }
    else if ((status == WL_CONNECT_FAILED && millis() - operationStarted >= 500) ||
             millis() - operationStarted >= kTimeoutMs)
      failConnection("Verbindung fehlgeschlagen. Passwort und WLAN pruefen.");
  }
  else if (currentState == State::Connected && WiFi.status() != WL_CONNECTED)
  {
    if (savedSsid.length())
      startConnection(savedSsid, savedPassword, true);
    else
      scan();
  }
}

void chat_wifi::scan()
{
  startScan("");
}

bool chat_wifi::connect(const String &name, const String &password)
{
  if (currentState == State::Scanning)
  {
    statusMessage = "Bitte die WLAN-Suche abwarten.";
    return false;
  }
  if (!validSsid(name))
  {
    statusMessage = "WLAN-Name muss 1 bis 32 Bytes lang sein.";
    return false;
  }
  if (!validPassword(password))
  {
    statusMessage = "Passwort: 8-63 Zeichen oder 64 Hex-Zeichen.";
    return false;
  }
  for (size_t i = 0; i < networksCount; ++i)
    if (networks[i].ssid == name)
    {
      if (!networks[i].supported)
      {
        statusMessage = "Dieser WLAN-Sicherheitstyp wird nicht unterstuetzt.";
        return false;
      }
      if (!networks[i].open && password.length() == 0)
      {
        statusMessage = "Bitte ein WLAN-Passwort eingeben.";
        return false;
      }
      if (networks[i].open && password.length() != 0)
      {
        statusMessage = "Offenes WLAN benoetigt kein Passwort.";
        return false;
      }
      break;
    }
  return startConnection(name, password, false);
}

chat_wifi::State chat_wifi::state() { return currentState; }
const String &chat_wifi::message() { return statusMessage; }
size_t chat_wifi::networkCount() { return networksCount; }
const chat_wifi::Network &chat_wifi::network(size_t index)
{
  return index < networksCount ? networks[index] : emptyNetwork;
}
String chat_wifi::ssid()
{
  return currentState == State::Connected ? WiFi.SSID() : pendingSsid;
}
