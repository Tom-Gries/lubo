# Herkunft und begrenzte Anpassungen

Basis ist [espressif/esp-usb-bridge](https://github.com/espressif/esp-usb-bridge/tree/09a160432555ba936a47a1b32ca7fbf17922d709), Commit **09a160432555ba936a47a1b32ca7fbf17922d709**. Die Buildquellen liegen unmittelbar in `main/` und `components/`. Lizenz und vorhandene Copyright-/SPDX-Hinweise bleiben erhalten; siehe [LICENSE](../LICENSE) und die Lizenzhinweise in den ARM-DAP-Quelldateien.

Die ursprüngliche README des Upstreams ist unter dem festgelegten [Commit-Link](https://github.com/espressif/esp-usb-bridge/blob/09a160432555ba936a47a1b32ca7fbf17922d709/README.md) verfügbar. Dessen Hardwarevorgaben für ESP-Prog2 sind keine Heemol-Konfiguration.

| Lokale Änderung | Zweck |
| --- | --- |
| Root-`CMakeLists.txt` | Ziel ESP32-S3, genaue IDF-Version 5.3.6, SWD-Defaults und Schutz vor versehentlicher JTAG-Konfiguration |
| `sdkconfig.defaults`, `sdkconfig.defaults.esp32s3`, `sdkconfig.swd.defaults` | SWD8/10, nRESET11, 16-MB-Flash/DIO40 und keine PSRAM |
| `components/debug_probe/Kconfig` | Konfigurierbarer nRESET-Boardpin |
| `components/debug_probe/debug_gpio.c/.h` | Open-Drain-Reset mit tatsächlichem Eingangspegel; GPIO0-Dummy entfernt; Dedicated-GPIO-Masken gegen reale Allokation geprüft; Disconnect ohne unbeteiligte TDI/TDO-Pins |
| `components/debug_probe/DAP/Config/DAP_config.h` | Vorhandene CMSIS-DAP-Hardware-Hooks an den Resetpin angebunden; Initialisierung vor Connect und realer Resetpuls |
| `scripts/*.ps1` | Windows-Build und ausdrücklich aufgerufene ESP-Installation, keine STM32-Operationen |
| `tests/host/` | Regressionstests der Boardanpassungen auf dem Windows-Host mit simulierten IDF-GPIOs |

Der Protokollcode in `DAP/Source/DAP.c`, `SW_DP.c`, `JTAG_DP.c`, `DAP_vendor.c` und der Transport `swd.c` werden unverändert übernommen. Es wurde kein eigenes SWD-Protokoll entwickelt. Der ungemergte PR #40 wird für die IDF-5.3.6-Basis nicht vorausgesetzt.

Komponentenpakete werden vom ESP-IDF Component Manager geladen. Nach erfolgreicher Auflösung hält `dependencies.lock` die konkreten Versionen und Hashes fest. `managed_components/`, `build/` und das generierte `sdkconfig` sind lokale, ignorierte Dateien; die reproduzierbaren Defaults und das Lockfile gehören zum Projekt.

Die vorhandene Arduino-/LVGL-Anwendung in `src/`, `include/` und `platformio.ini` bleibt ein separates Projekt. Die neue ESP-IDF-Anwendung bindet diese Dateien nicht ein. Der vorhandene Nachrichtenserver in `server/` wird nicht verändert.
