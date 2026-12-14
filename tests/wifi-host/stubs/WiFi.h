#pragma once
#include "Arduino.h"
#include <vector>

enum wifi_auth_mode_t
{
  WIFI_AUTH_OPEN, WIFI_AUTH_WEP, WIFI_AUTH_WPA_PSK, WIFI_AUTH_WPA2_PSK,
  WIFI_AUTH_WPA_WPA2_PSK, WIFI_AUTH_WPA2_ENTERPRISE, WIFI_AUTH_WPA3_PSK,
  WIFI_AUTH_WPA2_WPA3_PSK
};
enum wl_status_t { WL_IDLE_STATUS, WL_NO_SSID_AVAIL, WL_CONNECTED, WL_CONNECT_FAILED, WL_DISCONNECTED };
constexpr int WIFI_STA = 1;
constexpr int16_t WIFI_SCAN_RUNNING = -1;
constexpr int16_t WIFI_SCAN_FAILED = -2;

enum arduino_event_id_t { ARDUINO_EVENT_WIFI_SCAN_DONE };
struct arduino_event_info_t
{
  struct
  {
    uint32_t status;
    uint16_t number;
    uint8_t scan_id;
  } wifi_scan_done{};
};
using TestWiFiEventCallback = void (*)(arduino_event_id_t, arduino_event_info_t);

struct TestAccessPoint { String name; int32_t rssi; wifi_auth_mode_t authentication; };
struct TestWiFi
{
  std::vector<TestAccessPoint> accessPoints;
  int16_t scanResult = WIFI_SCAN_RUNNING;
  int16_t immediateScanResult = WIFI_SCAN_RUNNING;
  wl_status_t connectionStatus = WL_DISCONNECTED;
  String requestedSsid;
  String requestedPassword;
  unsigned attempts = 0;
  unsigned scans = 0;
  unsigned scanDeletes = 0;
  unsigned eventRegistrations = 0;
  TestWiFiEventCallback scanDoneCallback = nullptr;
  int currentMode = 0;
  bool modeWorks = true;
  bool persist = true;
  bool autoReconnect = true;
  wifi_auth_mode_t minSecurity = WIFI_AUTH_WPA2_PSK;
  void persistent(bool value) { persist = value; }
  bool mode(int value)
  {
    if (!modeWorks) return false;
    currentMode = value;
    return true;
  }
  int getMode() const { return currentMode; }
  void onEvent(TestWiFiEventCallback callback, arduino_event_id_t event)
  {
    if (event != ARDUINO_EVENT_WIFI_SCAN_DONE) std::abort();
    scanDoneCallback = callback;
    ++eventRegistrations;
  }
  void emitScanDone(uint32_t status, uint16_t count)
  {
    if (!scanDoneCallback) std::abort();
    arduino_event_info_t information{};
    information.wifi_scan_done.status = status;
    information.wifi_scan_done.number = count;
    information.wifi_scan_done.scan_id = 1;
    scanDoneCallback(ARDUINO_EVENT_WIFI_SCAN_DONE, information);
  }
  bool setAutoReconnect(bool value) { autoReconnect = value; return true; }
  bool disconnect(bool, bool) { connectionStatus = WL_DISCONNECTED; return true; }
  void scanDelete() { ++scanDeletes; scanResult = WIFI_SCAN_FAILED; }
  int16_t scanNetworks(bool async, bool)
  {
    if (!async) std::abort();
    ++scans;
    scanResult = immediateScanResult;
    return immediateScanResult;
  }
  int16_t scanComplete() { return scanResult; }
  String SSID(uint8_t index) { return accessPoints.at(index).name; }
  int32_t RSSI(uint8_t index) { return accessPoints.at(index).rssi; }
  wifi_auth_mode_t encryptionType(uint8_t index) { return accessPoints.at(index).authentication; }
  String SSID() { return requestedSsid; }
  void setMinSecurity(wifi_auth_mode_t value) { minSecurity = value; }
  wl_status_t begin(const char *name, const char *password)
  {
    requestedSsid = name;
    requestedPassword = password;
    ++attempts;
    return connectionStatus;
  }
  wl_status_t status() { return connectionStatus; }
};
extern TestWiFi WiFi;
