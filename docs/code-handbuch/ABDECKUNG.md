# Abdeckungsnachweis des Code-Handbuchs

[Zum Handbuch](README.md)

Geprüft sind **9958 von 9958 Originalzeilen in 41 Quelldateien**. Für jede Zeile existiert genau ein Tabellenplatz mit unverändert übernommenem Originalcode und nichtleerer Erklärung. Auch Leerzeilen und Klammern sind enthalten. Zusätzlich stimmen alle dokumentierten Quellhashes überein: SHA-256 (LF-normalisiert), also CRLF vor der Berechnung zu LF. So ergeben Windows-Checkout und frischer Clone denselben Nachweis.

| Quelldatei | Kapitel | Zeilen | Erklärt | SHA-256 (LF-normalisiert) |
| --- | --- | ---: | ---: | --- |
| [platformio.ini](../../platformio.ini) | [01](01-programm-und-anzeige.md) | 22 | 22 | `b55016971ea012bdf55e1801ea2e1f701eb67e259b4301bdbddee30d93b50775` |
| [src/main.cpp](../../src/main.cpp) | [01](01-programm-und-anzeige.md) | 24 | 24 | `dbebb6565f439d247689eb2d1c0cce89bcaec154d52cda54aaad04fce20ec87d` |
| [include/chat_editor.h](../../include/chat_editor.h) | [01](01-programm-und-anzeige.md) | 33 | 33 | `6f97a1ccc10bce6d4f594e78ea7d0a8c74ece39483930ebfec467e5abc6fc81b` |
| [src/chat_editor.cpp](../../src/chat_editor.cpp) | [01](01-programm-und-anzeige.md) | 57 | 57 | `84f807b1009d4fe69ccdab70f4ac0f6b86513f54b6ef59c9460dda7efe86d7bd` |
| [include/lubo_ui_state.h](../../include/lubo_ui_state.h) | [01](01-programm-und-anzeige.md) | 25 | 25 | `62f29c728edf6af3918c573f55786b7133bf1cb3e9ac60277c2dee8dac0b7743` |
| [include/lubo_ui.h](../../include/lubo_ui.h) | [01](01-programm-und-anzeige.md) | 11 | 11 | `e0db9386c435bbe85a606141123d57aa7ce2a6ec7e1fdcc76f073a5f77cbb7a9` |
| [src/lubo_ui.cpp](../../src/lubo_ui.cpp) | [01](01-programm-und-anzeige.md) | 388 | 388 | `f40f9cf553f4c87a30472fab41db2c74c17068ba5da0c729300f44ead99de19f` |
| [include/lubo_renderer.h](../../include/lubo_renderer.h) | [01](01-programm-und-anzeige.md) | 31 | 31 | `3d849855f96de01b110a743b8fd2834ffad0dbd5d915e883e78fdc5eef958a49` |
| [src/lubo_renderer.cpp](../../src/lubo_renderer.cpp) | [01](01-programm-und-anzeige.md) | 524 | 524 | `0c6b86e997f9cd870d2d1bfc80177994c9924ac6e30e6d1a10c9f1dd45b850c8` |
| [include/lubo_activity.h](../../include/lubo_activity.h) | [01](01-programm-und-anzeige.md) | 82 | 82 | `61e69e77a62ad561a283af2d3dbf6f50a0c4ab5dba2f3d5317df1a1e0c5f1b9a` |
| [include/chat_poll_schedule.h](../../include/chat_poll_schedule.h) | [01](01-programm-und-anzeige.md) | 51 | 51 | `2be6b8dd4045399268c8390a17acfc63bceed536fcbe4e02759f969512eb2ad8` |
| [include/lubo_display.h](../../include/lubo_display.h) | [01](01-programm-und-anzeige.md) | 49 | 49 | `dfd84b4da09db43d1a56f1a78765c88e9db611eff4a458d4a84c5d6c2b88b6ef` |
| [src/chat_api.cpp](../../src/chat_api.cpp) | [02](02-api-client-und-krypto.md) | 771 | 771 | `35f849d120b8eabc61a1db7ed76cd2aa8f0a88abf058f320d3896c32de00d4c8` |
| [src/chat_crypto.cpp](../../src/chat_crypto.cpp) | [02](02-api-client-und-krypto.md) | 249 | 249 | `d05d22b56079427b46d15f143fa6bde2c916c2d426a7940b8b325ebaa7e39fc1` |
| [include/chat_api.h](../../include/chat_api.h) | [02](02-api-client-und-krypto.md) | 39 | 39 | `e1f020e6a071c8fb80cb2b415ca5aa76801f8f798a3cf6ccd4159300170c080c` |
| [include/chat_crypto.h](../../include/chat_crypto.h) | [02](02-api-client-und-krypto.md) | 12 | 12 | `c3f3740fb36f848e4a5c5ef01861b8c4cf97891dc2bf6514a4c974d490eea43e` |
| [include/chat_api_local.example.h](../../include/chat_api_local.example.h) | [02](02-api-client-und-krypto.md) | 7 | 7 | `254426517d4392b44db961a4f7090782ef6b354eb7f8aa525b795217835c33b7` |
| [include/chat_api_ca.h](../../include/chat_api_ca.h) | [02](02-api-client-und-krypto.md) | 37 | 37 | `24f2626f60a1df4b9fbc0b74c8529d9ecd37a908082f409b619b55b5d9f35f64` |
| [include/chat_keyboard.h](../../include/chat_keyboard.h) | [03](03-tastatur-wlan-pferd.md) | 39 | 39 | `817b9a74209c7b27868fb92dd958716349d97c97b2702e46d140cf21aeeda62a` |
| [include/chat_wifi.h](../../include/chat_wifi.h) | [03](03-tastatur-wlan-pferd.md) | 27 | 27 | `bf1be1b440c8a5b35c677f927eb5b9f83705876a299c56d787adcf810bc2cb37` |
| [include/horse_game.h](../../include/horse_game.h) | [03](03-tastatur-wlan-pferd.md) | 49 | 49 | `6fd8a67899a355ef6f8ab472becc0d8abde1c7930fc3f531e3556f258a5a4ba6` |
| [include/horse_assets.h](../../include/horse_assets.h) | [03](03-tastatur-wlan-pferd.md) | 18 | 18 | `4a6fb834136dd3c30ca0bc8145fbf68e8bb9974cf68bd5af23dccbf16baba758` |
| [src/chat_keyboard.cpp](../../src/chat_keyboard.cpp) | [03](03-tastatur-wlan-pferd.md) | 261 | 261 | `c6967dec9fea13adb4f062cd445374377e295825ae8a1720564cae32095099d1` |
| [src/chat_wifi.cpp](../../src/chat_wifi.cpp) | [03](03-tastatur-wlan-pferd.md) | 398 | 398 | `6ce3f7ae0a7306f0a4fecbce67befb0f5a14b27da829f8fec72fa0990aedda53` |
| [src/horse_game.cpp](../../src/horse_game.cpp) | [03](03-tastatur-wlan-pferd.md) | 232 | 232 | `d00296d2765cbe81064fd355f88ad02ce3cf89e4603c00ce645ce1001d92a4c5` |
| [server/src/app.ts](../../server/src/app.ts) | [04](04-server-und-konfiguration.md) | 298 | 298 | `bd6b9162a4af146f1a14dd0d67f1ad01b9a70ac7f97a63b4cb879a99e60d2e2f` |
| [server/src/messages.ts](../../server/src/messages.ts) | [04](04-server-und-konfiguration.md) | 82 | 82 | `de42e9900a013b69867d4b65567cd221113b3a838b4a36a291984203264ac396` |
| [server/src/mongodb.ts](../../server/src/mongodb.ts) | [04](04-server-und-konfiguration.md) | 187 | 187 | `fdb14e36c8016f778e6daa2c2e305452e9734e9ede891e3c28148d262d311c31` |
| [server/package.json](../../server/package.json) | [04](04-server-und-konfiguration.md) | 28 | 28 | `1bf3e2573142d2bdaf138eea20dde4263fa277c8f4cebd2ee86f6394c6d23d8d` |
| [server/tsconfig.json](../../server/tsconfig.json) | [04](04-server-und-konfiguration.md) | 16 | 16 | `6c7f3a9a1f87d8ff14417e1fa6b1486f3b5f7a2a7018c1291996075725acc9ea` |
| [scripts/configure-chat-api.py](../../scripts/configure-chat-api.py) | [04](04-server-und-konfiguration.md) | 161 | 161 | `e4a8387b897bbd2a2cd48dea63187a6914932cb26d3a40da8fdb9e06cd554b9f` |
| [src/horse_assets.cpp](../../src/horse_assets.cpp) | [05](05-grafikdaten-und-decoder.md) | 4354 | 4354 | `d035f5caeb4e1597de426a3ed0eef55fc8a692e99c42aea07d89ac48ecfa2079` |
| [include/rest_image.h](../../include/rest_image.h) | [05](05-grafikdaten-und-decoder.md) | 356 | 356 | `419a19f1bd98b37a08cb102f5b5efe6ea5fe512b55948e16ae100fe1992dbc70` |
| [chat-test/index.html](../../chat-test/index.html) | [06](06-papas-browser-client.md) | 678 | 678 | `e59b70f5a6353a2c1c3d63795c896ae2c2f96ffbc5bd5cd7c07dd88c0a19342d` |
| [keyboard/keebdeck_basic_i2c/i2c_slave_kbd.h](../../keyboard/keebdeck_basic_i2c/i2c_slave_kbd.h) | [07](07-tastatur-firmware.md) | 12 | 12 | `b58d82becbc001a92d6eb1b748c136067db7e11e2dab2c7d769e258ad95ee5d7` |
| [keyboard/keebdeck_basic_i2c/i2c_slave_kbd.c](../../keyboard/keebdeck_basic_i2c/i2c_slave_kbd.c) | [07](07-tastatur-firmware.md) | 140 | 140 | `9fb01682ec738c15010a4abacec334cf2c0e26ef37635908db9ddca4710c64f8` |
| [keyboard/keebdeck_basic_i2c/keebdeck_basic_i2c.c](../../keyboard/keebdeck_basic_i2c/keebdeck_basic_i2c.c) | [07](07-tastatur-firmware.md) | 25 | 25 | `54280fd588df75481c693eb4e000130a30ccd99b025aeed98df1f71be0959ed5` |
| [keyboard/keebdeck_basic_i2c/keymaps/default/keymap.c](../../keyboard/keebdeck_basic_i2c/keymaps/default/keymap.c) | [07](07-tastatur-firmware.md) | 53 | 53 | `b09f256496b34ed57a346ede4b5319a5d3107adcc89bbf346497153b7979fe42` |
| [keyboard/keebdeck_basic_i2c/config.h](../../keyboard/keebdeck_basic_i2c/config.h) | [07](07-tastatur-firmware.md) | 5 | 5 | `30634a533ed0b0f56350fd3ee7deb39ba17a1453e1850e8735f53d343fae9e0e` |
| [keyboard/keebdeck_basic_i2c/rules.mk](../../keyboard/keebdeck_basic_i2c/rules.mk) | [07](07-tastatur-firmware.md) | 3 | 3 | `948f822699541d00027b16872f3794c9a9f724b5d8bd74944dcbf249d584591c` |
| [keyboard/keebdeck_basic_i2c/keyboard.json](../../keyboard/keebdeck_basic_i2c/keyboard.json) | [07](07-tastatur-firmware.md) | 124 | 124 | `34629cf6f33ba6506bf5054e46d46c6442783fa58e17b84f3d175aadb835d1d0` |

## Was die Prüfung belegt

Der Prüfer kontrolliert Dateiliste, lückenlose Zeilennummern, Reihenfolge, unveränderte Codezellen, vorhandene Erklärungen, Hashes, geschlossene Markdown-Codeblöcke und erreichbare lokale Dateiverweise. Grafikdaten werden zusätzlich beim Erzeugen auf RLE-Laufgrenzen und die vollständige Ausgabegröße geprüft.

Eine Nummernprüfung allein belegt keine fachlich gute Erklärung. Die Funktionsabläufe und Bewertungen wurden deshalb zusätzlich am Quellcode gegengelesen. Die UI-Referenz wurde nach der Aufteilung in Editor, Seitensteuerung und Renderer aktualisiert. Dieser Prüfer selbst verändert keine Firmware, startet keine Geräte oder Server und sendet keine Nachrichten. Software- und Gerätenachweise gehören zum jeweiligen Änderungsbericht; aus einer erfolgreichen Dokumentationsprüfung folgt kein Hardwaretest.

Der maschinenlesbare Bericht liegt in [_build/coverage.json](_build/coverage.json). Neu prüfen mit der vorhandenen PlatformIO-Python-Umgebung:

```powershell
& "$env:USERPROFILE\.platformio\penv\Scripts\python.exe" `
  .\docs\code-handbuch\_build\validate_handbook.py
```

Private Zugangswerte und fremde Bibliotheksquellen gehören nicht zur erklärten Dateiliste. Der genaue Umfang steht in der [Einleitung](README.md).
