# Aktiven LuBo-Seitencontroller ohne Hardware prüfen

```powershell
.\tests\ui-controller-host\run.ps1
```

Der Test kompiliert die echten `src/lubo_ui.cpp` und `src/chat_editor.cpp` als
getrennte Übersetzungseinheiten. Ausschließlich Arduino-, API-, WLAN-,
Tastatur-, Renderer- und Pferdegrenzen werden ersetzt. Es werden weder Firmware
hochgeladen noch Geräte, Netzwerk oder NVS geöffnet. MSVC wird wie bei den
anderen Hosttests über die vorhandenen Visual Studio C++ Build Tools gesucht.

Jedes Szenario läuft in einem frischen Prozess. Das bildet den einmaligen
Produktionsstart mit statischem Controllerzustand nach, statt für die Tests
einen künstlichen Reset in den Produktcode einzubauen.

| Szenario | Geprüfte Verhaltensgrenze |
| --- | --- |
| `startup` | Cachebaseline erzeugt keinen Briefhinweis; gespeicherter Verlauf bleibt beim automatischen WLAN-Wiederverbinden sichtbar; Entwurf und Cursor bleiben; unveränderte Dienste lösen kein Bild aus. |
| `pending` | Nur erfolgreiche lokale Annahme leert den Entwurf. Neue Eingabe bei laufendem Versand sowie ihr Cursor bleiben nach dessen Bestätigung erhalten. Fehlversuch/pending verändert den Text nicht. Nach erfolgreicher Annahme wird erst das neue Layout berücksichtigt und dann zum neuesten Eintrag gescrollt. Tab und Scrollschritte bleiben verbunden. |
| `game-wifi` | Alle WLAN-Zustände erhalten F6 und öffnen/schließen das Pferd nicht neu. Escape aus dem Spiel führt zunächst zum Chat, erst das zweite startet die WLAN-Suche. F-Seiten bleiben auch beim Scan erreichbar. |
| `wake` | Fünf Minuten ohne frische Taste pausieren Pferd und API-Abrufmodus. Gehaltene Taste weckt nicht. Wake-Taste und ihre Wiederholungen tippen/füttern nicht. Erst die nächste frische Taste wirkt; Shift/Fn-Activity weckt ebenfalls. |
| `inbox` | Cache ist Ausgangsstand. Neues Inboxereignis wird vor dem Revisionskurzschluss gesehen. Spiel-/Ruhebilder und fehlgeschlagene Chatbilder quittieren nichts. Ein fehlgeschlagenes Bild bleibt angefordert und respektiert Renderer-Bereitschaft. Nach erfolgreichem Chatbild wird quittiert; ein während des Transfers eingehendes neues API-Ereignis bleibt beim nächsten Sync neu. Netzwerkempfang weckt nicht auf. |
| `frame` | `onFrameDisplayed()` erhält die Zeit nach dem Transfer. Fehlgeschlagener Transfer, Fehlertext ohne decodiertes Pferdebild und Ruhebild bestätigen keinen Pferdeframe. |
| `password` | Passwort- und Chateditor sind getrennt. Das Verbindungswartebild wird vor `connect()` angefordert. Passwortfehler behält die Eingabe, Escape/Verbindung löscht nur das Passwort; Chatteditor samt Cursor bleibt. |
| `scan` | Ein fehlgeschlagenes erstes Scanbild wird erneut versucht; ein erfolgreich angezeigtes Suchbild wird bei bloßen Statusänderungen nicht erneut übertragen. |
| `wait-retry` | Das direkt aus einer stabilen Passwortseite angeforderte Verbindungswartebild bleibt nach einem Transferfehler angefordert, auch wenn der bereits beobachtete WLAN-Zustand danach gleich bleibt. |

Der Rendererersatz zeichnet keine Pixel und prüft keine echten BUSY-Zeitlimits.
Er stellt gezielt `completed`, `horseFrameDrawn`, Transferdauer und Bereitschaft
bereit, um die Reaktion des echten Controllers auf diese Grenzen zu prüfen.
Die genaue Timer-/Snapshotlogik und das tatsächliche Pferde-Frameverhalten sind
zusätzlich durch `tests/activity-host` und `tests/horse-host` abgedeckt.
GET-Cursor, HTTPS, Verschlüsselung und Datenbank liegen außerhalb dieses
UI-Refactors; diese Tests behaupten keinen Nachweis ihrer Implementierung.
