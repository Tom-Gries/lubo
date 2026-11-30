# Lubo – aktueller Arbeitsschritt

Stand: 30. November 2026

Aktuell gibt es zwei getrennte Bausteine: ein lokales LVGL-9.4-Beispiel fuer das vorhandene ESP32-/E-Ink-Display und einen Hono-Nachrichtenserver.

Das UI zeigt zehn unterschiedlich lange, abwechselnd links und rechts ausgerichtete Textboxen. Die erste erscheint sofort, danach wird alle zehn Sekunden eine weitere hinzugefuegt. Flexbox, Textumbruch, automatische Hoehen und begrenztes Scrollen uebernimmt LVGL. Scrolltasten an GPIO32/4 und der serielle Monitor steuern den Verlauf. Ein Eingabefeld bleibt unten stehen. Die Schrift unterstuetzt Umlaute; die UI-Logik liegt in einem eigenen Modul.

Die Firmware enthaelt in diesem Stand keine Netzwerk-, Einstellungs- oder API-Funktionen. Der fruehere HTML-/Layout-Abruf wurde aus der Firmware entfernt. Einrichtung und Build stehen in der README.md.

Der Server soll vorerst ausschliesslich verschluesselte Nachrichten annehmen, in MongoDB speichern und neue Nachrichten seit einer Fortsetzungsmarke ausgeben. Wiederholungen sollen keine doppelten Eintraege erzeugen. Der gemeinsame Nachrichtenschluessel bleibt auf den Clients; Server-Zugangstokens sind davon getrennt.

Die Verbindung der ESP-Firmware mit der Nachrichten-API und Papas Webchat folgen spaeter.
