#include "chat_wifi.h"
#include <WiFi.h>
#include <Preferences.h>
#include <cassert>
#include <cstdio>

uint32_t testNow = 0;
TestWiFi WiFi;
std::vector<uint8_t> testStoredCredentials;
unsigned testWrites = 0;
unsigned testScanStops = 0;
bool testStorageWorks = true;

static void finishScan()
{
  WiFi.scanResult = static_cast<int16_t>(WiFi.accessPoints.size());
  WiFi.emitScanDone(0, static_cast<uint16_t>(WiFi.accessPoints.size()));
  chat_wifi::update();
  assert(chat_wifi::state() == chat_wifi::State::Selecting);
}

static void checkScanEvents()
{
  using namespace chat_wifi;
  WiFi.accessPoints = {{"Delayed", -40, WIFI_AUTH_WPA2_PSK}};

  // Arduino's six-second soft timeout does not mean the driver has finished.
  scan();
  assert(state() == State::Scanning);
  const unsigned scans = WiFi.scans;
  scan();
  assert(WiFi.scans == scans); // A repeated request must not restart the deadline.
  const unsigned stops = testScanStops;
  testNow += 6001;
  WiFi.scanResult = WIFI_SCAN_FAILED;
  update();
  assert(state() == State::Scanning && testScanStops == stops);
  testNow += 2000;
  update();
  assert(state() == State::Scanning && testScanStops == stops);
  finishScan();
  assert(networkCount() == 1 && network(0).ssid == "Delayed");

  // The core can expose its results before the driver completion callback.
  scan();
  WiFi.scanResult = 1;
  update();
  assert(state() == State::Scanning && networkCount() == 0);
  WiFi.emitScanDone(0, 1);
  update();
  assert(state() == State::Selecting && networkCount() == 1);

  // Conversely, completion alone is not enough while core results are pending.
  scan();
  WiFi.emitScanDone(0, 1);
  update();
  assert(state() == State::Scanning);
  WiFi.scanResult = 1;
  update();
  assert(state() == State::Selecting && networkCount() == 1);

  // A nonzero driver status is an actual scan error, even with core results.
  scan();
  WiFi.scanResult = 1;
  WiFi.emitScanDone(2, 1);
  update();
  assert(state() == State::Error && networkCount() == 0);
  assert(message() == "WLAN-Suche fehlgeschlagen. Erneut suchen.");

  // Detected APs without readable core records are not an empty environment.
  scan();
  WiFi.scanResult = 0;
  WiFi.emitScanDone(0, 3);
  update();
  assert(state() == State::Error);
  assert(message() == "WLANs erkannt, Lesen fehlgeschlagen. Erneut suchen.");

  // A genuine successful scan with no APs does offer a normal empty list.
  scan();
  WiFi.scanResult = 0;
  WiFi.emitScanDone(0, 0);
  update();
  assert(state() == State::Selecting && networkCount() == 0);
  assert(message() == "Kein WLAN gefunden. Erneut suchen.");

  WiFi.immediateScanResult = WIFI_SCAN_FAILED;
  scan();
  assert(state() == State::Error);
  WiFi.immediateScanResult = 0;
  scan();
  assert(state() == State::Selecting && networkCount() == 0);
  WiFi.immediateScanResult = WIFI_SCAN_RUNNING;
}

int main()
{
  using namespace chat_wifi;
  begin();
  assert(state() == State::Scanning);
  assert(WiFi.eventRegistrations == 1 && WiFi.getMode() == WIFI_STA);
  assert(!WiFi.persist && !WiFi.autoReconnect);
  assert(!connect("Home", "password"));
  WiFi.accessPoints = {{"Home", -70, WIFI_AUTH_WPA2_PSK},
                       {"Cafe", -50, WIFI_AUTH_OPEN},
                       {"Home", -30, WIFI_AUTH_WPA2_PSK},
                       {"Office", -40, WIFI_AUTH_WPA2_ENTERPRISE},
                       {"WPA3", -45, WIFI_AUTH_WPA3_PSK},
                       {"", -20, WIFI_AUTH_OPEN}};
  finishScan();
  assert(networkCount() == 4);
  assert(network(0).ssid == "Home" && network(0).rssi == -30);
  assert(!network(1).supported && !network(2).supported);
  assert(network(3).ssid == "Cafe" && network(3).open);
  assert(network(999).ssid.length() == 0);
  assert(!connect("Office", "password"));
  assert(!connect("WPA3", "password"));
  assert(!connect("Home", ""));
  assert(!connect("Home", "short"));
  assert(!connect("", "password"));
  assert(!connect("123456789012345678901234567890123", "password"));
  assert(!connect("Home", std::string(64, 'z').c_str()));
  assert(testWrites == 0 && WiFi.attempts == 0);

  assert(connect("Home", "bad-password"));
  testNow += 20001;
  update();
  assert(state() == State::Error && testWrites == 0);
  assert(connect("Home", "good-password"));
  WiFi.connectionStatus = WL_CONNECTED;
  update();
  assert(state() == State::Connected && testWrites == 1);
  assert(ssid() == "Home");
  const auto goodCredentials = testStoredCredentials;

  // A later failure must retain the successful credentials atomically.
  assert(connect("Home", "bad-password"));
  testNow += 501;
  WiFi.connectionStatus = WL_CONNECT_FAILED;
  update();
  assert(state() == State::Error);
  assert(testStoredCredentials == goodCredentials && testWrites == 1);
  begin();
  assert(state() == State::Connecting);
  assert(WiFi.eventRegistrations == 1); // begin() must not register the callback twice.
  assert(WiFi.requestedSsid == "Home" && WiFi.requestedPassword == "good-password");
  WiFi.connectionStatus = WL_CONNECTED;
  update();
  assert(testWrites == 1); // No repeated flash write for unchanged credentials.

  // Reconnect once after a loss, then offer networks when the attempt times out.
  WiFi.connectionStatus = WL_DISCONNECTED;
  update();
  assert(state() == State::Connecting);
  testNow += 20001;
  update();
  assert(state() == State::Scanning);
  finishScan();
  assert(testStoredCredentials == goodCredentials);

  assert(!connect("Cafe", "password"));
  assert(connect("Cafe", ""));
  assert(WiFi.requestedPassword.length() == 0 && WiFi.minSecurity == WIFI_AUTH_OPEN);
  WiFi.connectionStatus = WL_CONNECTED;
  update();
  assert(state() == State::Connected && testWrites == 2);

  // A scan keeps the strongest twenty unique visible SSIDs in signal order.
  WiFi.accessPoints.clear();
  for (int i = 0; i < 30; ++i)
    WiFi.accessPoints.push_back({std::string("AP") + std::to_string(i), -100 + i, WIFI_AUTH_WPA2_PSK});
  scan();
  finishScan();
  assert(networkCount() == 20 && network(0).ssid == "AP29" && network(19).ssid == "AP10");
  assert(connect("12345678901234567890123456789012", std::string(64, 'a').c_str()));
  testStorageWorks = false;
  WiFi.connectionStatus = WL_CONNECTED;
  update();
  assert(state() == State::Connected);
  assert(testStoredCredentials != std::vector<uint8_t>{} && testWrites == 2);
  testStorageWorks = true;
  WiFi.connectionStatus = WL_DISCONNECTED;
  update();
  assert(state() == State::Connecting);
  WiFi.connectionStatus = WL_CONNECTED;
  update();
  assert(state() == State::Connected && testWrites == 3);

  checkScanEvents();

  // Scan timeouts remain bounded across millis() wraparound.
  WiFi.scanResult = WIFI_SCAN_RUNNING;
  testNow = UINT32_MAX - 1000;
  scan();
  testNow += 20001;
  update();
  assert(state() == State::Error && testScanStops > 0);
  WiFi.modeWorks = false;
  scan();
  assert(state() == State::Error);
  std::puts("PASS: scan ordering/dedup/limit, SCAN_DONE races/status, Core soft timeout, credentials, reconnect and bounded timeouts");
}
