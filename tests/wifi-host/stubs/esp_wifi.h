#pragma once
extern unsigned testScanStops;
inline int esp_wifi_scan_stop() { ++testScanStops; return 0; }
