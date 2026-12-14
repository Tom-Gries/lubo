# Native I2C-Tests

Aus dem Projektverzeichnis `.\keyboard\tests\run.ps1` mit vorhandenen Visual Studio C++ Build Tools starten. Umfang und Grenzen stehen in [../README.md](../README.md#native-regressionstests).

Die Tests verwenden die öffentlichen FIFO-Funktionen und den tatsächlichen Interrupt-Handler `Vector9C`. FIFO-Zustand und Protokoll werden nicht im Test nachimplementiert; die Stubs bilden lediglich QMK-Aufrufe und STM32-Registerzugriffe nach. Es werden keine Geräte geöffnet oder programmiert.
