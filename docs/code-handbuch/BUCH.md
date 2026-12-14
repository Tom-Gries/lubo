# LuBo verstehen

## Vom ersten Tastendruck bis zur eigenen Weiterentwicklung

Ein Codebuch zum Projektstand vom 14. Dezember 2026, einschließlich der aufgeteilten Benutzeroberfläche.

Beginnen wir mit einer kleinen Szene: Luisa schreibt auf LuBo „Hallo Papa“ und drückt Enter. Eine Sprechblase erscheint. Einige Augenblicke später kann Papa die Nachricht auf seiner Seite lesen.

Zwischen diesen beiden sichtbaren Momenten arbeiten zwei Mikrocontroller, ein Displaytreiber, mehrere Warteschlangen, eine Verschlüsselungsbibliothek, ein Webserver und eine Datenbank zusammen. Jeder Teil besitzt einen eigenen Zustand. Manche Vorgänge dauern Millisekunden, andere mehrere Sekunden. Die Verbindung kann genau in dem Augenblick abbrechen, in dem eine Nachricht schon gespeichert wurde, die Bestätigung aber noch unterwegs ist.

Aus dieser alltäglichen Unsicherheit erklärt sich ein großer Teil des Codes. Du verstehst ihn besser, wenn du neben jeder Anweisung auch ihre Aufgabe im Gesamtablauf erkennst. Dieses Buch folgt deshalb einer Nachricht durch das System. Danach betrachten wir die Grenzen des Entwurfs und entwickeln daraus einen Arbeitsplan für deine nächsten Änderungen.

Die vollständigen Zeilenerklärungen gehören dazu: Im [interaktiven Leser](LESEN.html) kannst du jede einbezogene Quelldatei auswählen und Code und Erklärung nebeneinander lesen. Die [sieben Referenzkapitel](README.md) enthalten dieselben Zeilen als Markdown. Der [Abdeckungsnachweis](ABDECKUNG.md) nennt die 41 erfassten Dateien und ihren Quellstand. Fremde Bibliotheken, private Zugangswerte und das getrennte SWD-Programm sind nicht Teil dieser Zeilenreferenz.

## 1. Drei Geschwindigkeiten bestimmen den Aufbau

Ein Tastendruck ist kurz. LuBo muss ihn zuverlässig erfassen, auch wenn gerade etwas anderes geschieht. Das E-Paper braucht dagegen Zeit, um ein neues Bild physisch aufzubauen. Eine HTTPS-Anfrage hängt zusätzlich von Router, Internet und Server ab. Würden diese Vorgänge streng hintereinander in einer einzigen langen Funktion stattfinden, müsste jede Taste auf Display und Netzwerk warten.

Der Code verteilt die Arbeit deshalb. Ein eigener Tastaturtask liest die Tastatur. Ein API-Worker übernimmt die blockierenden Netzwerkanfragen. Die normale Arduino-Hauptschleife verwaltet Oberfläche, WLAN-Zustände und Spiel. Zwischen diesen Bereichen liegen Warteschlangen.

Eine Queue lässt sich hier als geordnete Übergabe verstehen: Der Tastaturtask legt ein Ereignis hinein, die Hauptschleife nimmt es später heraus. Der API-Worker legt eine empfangene Nachricht hinein, die Oberfläche übernimmt sie beim nächsten Durchlauf. Das übergebene Ereignis ist von dem Moment getrennt, in dem seine Wirkung sichtbar wird.

Diese Trennung ist eine Stärke des Projekts. Sie verlangt aber Disziplin: Der API-Worker darf das UI-eigene Nachrichtenmodell nicht beliebig nebenher verändern. Die öffentliche Schnittstelle in `include/chat_api.h` hält ausdrücklich fest, dass die UI-Funktionen aus dem UI-Task aufgerufen werden. Ein späterer Umbau sollte diese Besitzgrenze erhalten.

Im Controller `src/lubo_ui.cpp` begegnet dir dazu `redraw`. Dieses Flag bedeutet: Ein neues Bild ist erforderlich. Es führt selbst noch keinen Transfer aus. Dadurch können Eingabe und Zustandsänderung zunächst verarbeitet und anschließend gemeinsam dargestellt werden.

Die genaue Umsetzung findest du in [Kapitel 01](01-programm-und-anzeige.md) beim kleinen `main.cpp::loop()`, bei `lubo_ui::update()` und in [Kapitel 03](03-tastatur-wlan-pferd.md) beim Tastaturtask.

## 2. Der Einstieg verbindet kleine Module

Die erste sinnvolle Lesestelle in `src/main.cpp` ist `setup()`. Arduino führt diese Funktion nach einem Neustart einmal aus. Anschließend wird `loop()` ständig erneut aufgerufen.

`setup()` startet Diagnose und Tastatur. Danach richtet `lubo_ui::begin()` Aktivitätstimer, Renderer mit SPI/Display und Pferdemodell ein. Der Chatclient lädt anschließend seinen Cache, und die WLAN-Verbindung beginnt. `lubo_ui::showInitialScreen()` setzt daraus den Inbox-Ausgangsstand und zeichnet die erste passende Ansicht.

Diese Reihenfolge ist bewusst gewählt. Der Client kann einen gespeicherten Chat aus dem lokalen Flash laden, bevor eine Internetverbindung besteht. So wird ein bekanntes Gespräch schon mit dem ersten passenden Bildschirmbild verfügbar. Der Benutzer muss seinen bereits vorhandenen Verlauf nicht erneut aus der Datenbank abwarten.

Im C++-Code bezeichnet `chat_api::begin()` die Funktion `begin()` im Namensraum `chat_api`. Die beiden Doppelpunkte ordnen den Namen einem Modul zu. Dadurch können auch Tastatur und WLAN jeweils eine eigene `begin()`-Funktion besitzen. Die zugehörigen Header beschreiben den Vertrag, die `.cpp`-Dateien enthalten seine Umsetzung.

Später führt die Schleife unter anderem diese Schritte aus:

```cpp
chat_wifi::update();
chat_api::update();
lubo_ui::update();
```

Die ersten beiden Aufrufe lassen die Dienste fortschreiten oder übernehmen ihre Ergebnisse. Der Controller synchronisiert anschließend Seite und Chat, verarbeitet Tasten und fordert Bilder an. Das ist eine wichtige Unterscheidung beim Lesen: Ein neues Netzwerkereignis, ein veränderter UI-Zustand und ein tatsächlich angezeigtes Bild sind drei verschiedene Zeitpunkte.

Auch der Name `Screen::Connected` verdient Aufmerksamkeit. In dieser Datei steht er für die Chatseite. Mit einem vorhandenen Cache darf diese Seite während einer automatischen WLAN-Anmeldung sichtbar bleiben. Aus dem Seitennamen allein kannst du deshalb keine erfolgreiche aktuelle Internetverbindung ableiten.

Die Aufteilung in Editor, Seitensteuerung und Renderer ist umgesetzt. `chat_editor::Editor` besitzt Text, Bytecursor und Grenze. `lubo_ui.cpp` besitzt genau einen `PageState`, Timer und Inbox und entscheidet über Eingaben und Seiten. `lubo_renderer.cpp` besitzt Display, Bildpuffer, Layout, Scrollposition und Refreshhistorie. `main.cpp` verbindet nur noch deren Aufrufreihenfolge.

Der Renderer erhält den Seitenzustand als konstante Referenz in einem kurzlebigen `FrameState`. Dessen Ruhe- und Ungelesenflags beschreiben den aktuellen Auftrag; es gibt keine zweite dauerhaft synchronisierte Kopie von Entwurf oder Seitenzustand. `DisplayResult` gibt den Transfererfolg zurück, und der Controller bleibt für Anzeigequittungen zuständig. Die Trennung macht den Displaytransfer allerdings nicht asynchron: Er läuft weiterhin im UI-Task.

## 3. Ein Buchstabe beginnt als Matrixposition

Die KeebDeck-Tastatur besitzt einen eigenen STM32. Dessen Firmware scannt eine Matrix und meldet Änderungen über I²C. Ein übertragenes Ereignis enthält die Information „gedrückt oder losgelassen“ sowie Zeile und Spalte. Es enthält noch keinen fertig übersetzten Buchstaben.

Das ist für Änderungen an der Belegung entscheidend. Eine QMK-Keymap bestimmt das USB-Verhalten der Tastatur. LuBo erhält über die zusätzliche I²C-Verbindung weiterhin Matrixpositionen. Seine Übersetzung in `src/chat_keyboard.cpp` muss also zu einer gewünschten neuen Belegung passen. Ein geändertes USB-Tastenlayout ändert LuBos Textübersetzung nicht automatisch mit.

Der ESP liest zuerst die Anzahl wartender Ereignisse und danach genau diese Anzahl Bytes aus dem FIFO. Dabei ist selbst `0x00` ein gültiger Wert: Er kann das Loslassen von Escape an Matrixposition 0,0 bezeichnen. Wer beim Nachbauen „null bedeutet Ende“ annimmt, würde ein echtes Ereignis unterschlagen.

Eine besonders praktische Anpassung betrifft die drei Kontakte der Leertaste. Der Benutzer erwartet eine einzige Leertaste. Der Decoder fasst die Kontakte entsprechend zusammen. Er erzeugt außerdem Wiederholungen und kennzeichnet sie mit `repeated`. Das Pferd kann dadurch auf einen frischen Druck reagieren, ohne beim Gedrückthalten weitere Karotten abzubuchen.

Auf der Chatseite landet ein Zeichen schließlich im Editor `page.draft`. Er besitzt Eingabeentwurf und Bytecursor im RAM. Links, rechts und Backspace nutzen seine begrenzten Bearbeitungsoperationen; Enter startet die Übernahme als Nachricht. Für die WLAN-Passworteingabe existiert eine unabhängige Editorinstanz mit eigener Grenze und eigenem Cursor.

Das funktioniert gut mit den aktuell vom Decoder gelieferten Zeichen. Um später beliebigen UTF-8-Text direkt eingeben zu können, reicht eine neue Schrift allein nicht aus. Ein Umlaut kann aus mehreren Bytes bestehen. Der Editor müsste dann beim Bewegen und Löschen ganze Zeichen respektieren. Die heutige Bytebehandlung gehört zu den konkreten Grenzen des Codes.

Die vollständige Ereigniskette erklären [Kapitel 07](07-tastatur-firmware.md), [Kapitel 03](03-tastatur-wlan-pferd.md) und anschließend `handleKey()` in [Kapitel 01](01-programm-und-anzeige.md).

## 4. Enter gibt ein erstes Versprechen

Betrachten wir den entscheidenden Moment. `handleChatKey()` im Controller ruft `chat_api::send(page.draft.text())` auf. Nur wenn diese Funktion `true` zurückgibt, leert der Controller den Editor und übernimmt die neue eigene Sprechblase.

Was hat der Client bis dahin geschafft? Er hat die Eingabe geprüft, ein verschlüsseltes Paket erzeugt, dieses Paket dauerhaft gespeichert und den Sendeauftrag übernommen. Die Sprechblase kann damit sofort erscheinen, obwohl die Netzwerkarbeit noch bevorsteht.

Das ist das erste Versprechen: LuBo hat die Nachricht lokal angenommen. Die später eintreffende API-Antwort gibt ein zweites Versprechen: Der Server kennt die gespeicherte Nachricht. Eine erfolgreiche Darstellung auf Papas Seite wäre ein weiterer Vorgang. Eine Lesebestätigung implementiert die API derzeit nicht.

Diese Bedeutungen solltest du bei jeder Weiterentwicklung sauber auseinanderhalten. Sonst kann etwa eine neue Oberfläche bereits „zugestellt“ anzeigen, obwohl sie lediglich einen lokalen Auftrag in die Queue gelegt hat.

Der dauerhafte Sendeplatz heißt `chat-api/pending`. Darin steht das fertige verschlüsselte Paket. Bis zum lokalen Abschluss bleibt dieses Paket erhalten. Bei einem Neustart lädt LuBo es wieder und setzt den Versand fort. Solange der Platz belegt ist, darf kein zweiter Versand ihn ersetzen.

Diese Entscheidung macht das Verhalten gut überschaubar. Ihre Grenze ist im Alltag ebenfalls deutlich: Man kann bereits einen neuen Entwurf schreiben, aber jeweils nur eine ausstehende Nachricht verwalten. Eine umfangreichere Outbox müsste mehrere Einträge mit jeweils eigener Kennung, eigenem Status und eigenem Abschluss speichern.

Neue Nachrichten lassen sich zudem nur bei bestehender WLAN-Verbindung annehmen. Das folgt auch aus der Kryptoimplementierung, die die Verbindung als Voraussetzung für ihre Zufallsversorgung prüft. Eine künftige Offline-Outbox braucht deshalb eine bewusst ausgearbeitete Verschlüsselungs- und Entropielösung. Die Bedingung zu entfernen wäre noch keine fertige Offlinefunktion.

Die Einzelheiten stehen in [Kapitel 02](02-api-client-und-krypto.md) bei `send()`, `storePending()` und `sendPending()`.

## 5. Drei Geheimnisse haben unterschiedliche Aufgaben

Ein API-Token erlaubt den Zugriff auf den Server. Der gemeinsame Nachrichtenschlüssel ver- und entschlüsselt die Texte. Die WLAN-Zugangsdaten ermöglichen dem Gerät den Zugang zum Router. Diese Werte gehören zu verschiedenen Ebenen und können unabhängig voneinander falsch sein.

Das Gerätetoken ordnet der Server Luisa zu, Papas Token Papa. Der Absender wird aus dem geprüften HTTP-Header bestimmt. Ein Client darf kein frei gewähltes `senderId` in sein Sendeobjekt schreiben.

Für die Textverschlüsselung verwenden beide Clients denselben 32-Byte-Schlüssel und AES-256-GCM. LuBo erzeugt zu einer neuen Nachricht eine zufällige 12-Byte-Nonce. Neben den verschlüsselten Bytes entsteht ein 16-Byte-Tag. Beim Entschlüsseln prüft GCM diesen Tag, bevor der Inhalt als regulärer Text verwendet wird.

Nonce, Ciphertext und Tag stehen als Base64 im JSON. Base64 ist eine Textdarstellung für Binärdaten. Du kannst sie zurück in Bytes übersetzen; damit ist der Text noch nicht entschlüsselt. Diese Unterscheidung hilft, die verschiedenen Hilfsfunktionen im Kryptocode richtig einzuordnen.

Das öffentliche `keyId` lautet in der aktuellen Version `shared-key-v1`. Es benennt den verwendeten Schlüssel, enthält ihn aber nicht. Die Anwendung besitzt heute keinen Schlüsselbund, mit dem sie automatisch alte und neue Schlüsselversionen verwaltet.

Die Verschlüsselung ist eine klare Stärke, ihre Aussage muss dennoch präzise bleiben. Der aktuelle Code übergibt keine zusätzlichen authentifizierten Daten, AAD. Der GCM-Tag prüft den verschlüsselten Inhalt unter dem gemeinsamen Schlüssel. Absender, Zeit und Sequenz sind in diesem Format nicht zusätzlich durch diesen Tag gebunden. Weil beide Teilnehmer den Schlüssel teilen, ist der Tag auch keine getrennte persönliche Signatur eines Teilnehmers.

HTTPS ergänzt diesen Schutz auf der Transportebene. Der ESP prüft das Serverzertifikat mit einem hinterlegten öffentlichen Vertrauensanker und wartet auf eine passende Uhrzeit aus NTP. Der Server sieht weiterhin Metadaten wie Absender, Zeitpunkt, Reihenfolge und Paketgröße.

Ein weiterer praktischer Punkt folgt aus dem Build: Der private Header wird in die Firmware eingebunden. Seine Werte sind damit Bestandteil des gebauten Images. Dass eine Datei von Git ausgeschlossen ist, sagt etwas über versehentliche Veröffentlichung im Repository aus. Den Schutz eines auslesbaren Geräts müsste man zusätzlich planen.

## 6. Der schwierige Fall ist eine verlorene Antwort

Stell dir folgenden Ablauf vor. LuBo schickt seine Nachricht. Die Datenbank speichert sie erfolgreich. Genau danach bricht das WLAN ab. LuBo erhält keine Bestätigung.

Jetzt weiß der Client nicht, ob die Speicherung stattgefunden hat. Ein erneuter Versuch ist nötig. Eine neue Nachrichtenkennung würde aus Sicht des Servers jedoch eine weitere Nachricht bezeichnen. Papa könnte denselben Text zweimal erhalten.

Deshalb sichert LuBo das vollständige Paket schon vor dem ersten Versuch. Jeder Retry verwendet dieselbe `clientMessageId`, dieselbe Nonce und dieselben verschlüsselten Bytes. Der Server sucht nach der Kombination aus Absender und Clientkennung. Findet er ein identisches Paket, liefert er den vorhandenen Eintrag zurück. Findet er unter derselben Kennung einen anderen Inhalt, meldet er einen Konflikt.

Dieses Verhalten wird als Idempotenz bezeichnet. Es ist hier eine der wichtigsten Verbindungen zwischen Client- und Servercode. Der Client muss die Identität erhalten; der Server muss sie eindeutig speichern und mit dem Paket vergleichen. Einseitig wäre die Lösung unvollständig.

Die POST-Antwort ist deshalb bei einer neuen Nachricht `201`, bei einer identischen Wiederholung `200`. Beide können einen erfolgreichen Abschluss ermöglichen. `409` bedeutet dagegen, dass dieselbe Kennung bereits mit einem anderen Paket verwendet wurde.

Auf LuBo prüft `sendPending()` die zurückgegebenen Paketfelder gegen die gesicherte Sendung. Erst danach wird der lokale Pending-Eintrag entfernt. Scheitert dieser lokale Abschluss, bleibt der Versand noch blockiert, obwohl die Speicherung auf dem Server bereits erfolgt sein kann. Auch das ist ein Grund, `pending` als eigenen Zustand ernst zu nehmen.

## 7. Der Server verwaltet Form, Zugang und Reihenfolge

Der API-Server besteht im Kern aus drei Dateien. `app.ts` verbindet HTTP und Anwendung, `messages.ts` definiert den Nachrichtenvertrag und `mongodb.ts` setzt die Speicherung um.

`createApp()` liest und prüft zunächst die Konfiguration. Die eigentliche Hono-Anwendung wird anschließend als Standardexport bereitgestellt. Vor einer Nachrichtenroute laufen Middleware-Schritte: Header setzen, Browserzugriff behandeln, Konfiguration prüfen und das Bearer-Token auswerten.

Die POST-Route akzeptiert nur ein passendes JSON-Paket. Zod prüft Version, UUID, Schlüsselkennung und die zulässigen Größen. Zusätzliche Felder werden abgewiesen. Das ist eine Laufzeitprüfung für Daten, die aus dem Netzwerk kommen. Die TypeScript-Typen allein könnten solche fremden Daten nicht verlässlich prüfen.

Im normalen Betrieb ist `store` ein `MongoMessageStore`. Die Tests können stattdessen einen ausdrücklich eingesetzten Testspeicher verwenden. Diese kleine Schnittstelle ist eine gute Grundlage für verständliche Tests. Sie erklärt zugleich deren Grenze: Ein bestandener HTTP-Test mit Fake-Speicher belegt keine echte Transaktion gegen MongoDB.

Beim Speichern erzeugt der Server eine Datenbankkennung, einen Zeitpunkt und eine globale Sequenz für den gemeinsamen Chat. Zählererhöhung und Nachricht werden in einer Transaktion verbunden. Diese beiden Änderungen werden gemeinsam sichtbar oder gemeinsam verworfen.

Warum ist der Zähler so wichtig? Ohne die gemeinsame Speicherung könnte Sequenz 14 bereits sichtbar sein, während 13 noch auf ihren Eintrag wartet. Ein Client, der seine Position schon auf 14 setzt, würde die später auftauchende 13 übergehen. Der gemeinsame transaktionale Zähler bewahrt die für den Empfang nötige Reihenfolge.

Die Datenbank besitzt außerdem eindeutige Indizes für Sequenz und die Kombination aus Absender und Clientkennung. Eine vorherige Suche allein würde konkurrierende Erstversuche nicht ausreichend absichern: Zwei Anfragen könnten gleichzeitig feststellen, dass noch kein Eintrag existiert. Der eindeutige Index liefert hier die letzte verbindliche Entscheidung.

Die API kann jedoch nur die Form des verschlüsselten Pakets prüfen. Ein syntaktisch korrektes Paket mit falschem GCM-Tag kann sie ohne Nachrichtenschlüssel nicht erkennen. Diese Prüfung bleibt Aufgabe des empfangenden Clients.

Die vollständige Requeststrecke und jede Datenbankanweisung stehen in [Kapitel 04](04-server-und-konfiguration.md).

## 8. Ein Cursor ist eine Leseposition

Der Empfang arbeitet mit einer einfachen Frage: Welche Nachrichten besitzen eine höhere Sequenz als die zuletzt verarbeitete Position?

LuBo fragt beispielsweise `GET /api/v1/messages?after=12&limit=1`. Die Antwort enthält höchstens eine Nachricht für diese Seite. `nextCursor` zeigt auf die letzte wirklich ausgelieferte Sequenz. `hasMore` kündigt weitere Seiten an.

Der Server liest intern einen Datensatz mehr, als er ausliefert. So kann er entscheiden, ob weitere Nachrichten vorhanden sind. Dieser Zusatzdatensatz darf den zurückgegebenen Cursor noch nicht erhöhen, denn der Client hat ihn noch gar nicht erhalten.

Eine besonders leicht zu übersehende Regel lautet: Der Cursor des Empfangs wird nicht aus einer POST-Bestätigung übernommen. Nehmen wir an, LuBo kennt Sequenz 12, Papa schreibt 13 und LuBos eigene nächste Nachricht erhält 14. Würde die Sendebestätigung den Empfang direkt auf 14 setzen, würde LuBo Papas 13 überspringen. Der getrennte GET-Cursor verhindert genau diesen Fehler.

Im wachen Zustand plant LuBo Abrufe im Abstand von fünf Sekunden nach dem jeweiligen Abschluss. Ein Rückstand wird mit kurzen 50-ms-Pausen weitergeladen. Im Ruhemodus beträgt der normale Abstand zehn Minuten. Das sind geplante Pausen; die eigentliche Dauer der HTTP-Anfrage kommt hinzu.

Hier zeigt sich eine Grenze des kleinen Clients: Er fragt nur eine Nachricht pro Seite ab. Ohne gültigen Cache beginnt er bei null. Ein sehr langer Serververlauf verursacht damit viele einzelne HTTPS-Anfragen, auch wenn am Ende nur sechs Einträge in den sichtbaren RAM-Verlauf passen.

Eine spätere Verbesserung könnte einen begrenzten Initialabruf der jüngsten Nachrichten anbieten. Sie müsste weiterhin unterscheiden zwischen sichtbarem Ausschnitt und der Position, bis zu der neue Nachrichten tatsächlich verarbeitet wurden.

## 9. Ein Stromausfall stellt Fragen an den Speicher

LuBo verwendet NVS für dauerhafte Daten. Dort liegen erfolgreiche WLAN-Zugangsdaten, das Pending-Paket, ein begrenzter Chatcache und das Karottenkonto.

Der Cache enthält höchstens sechs verschlüsselte Nachrichtenpakete und hat zusätzlich ein Limit von 3584 Bytes. Lange Nachrichten können also dazu führen, dass weniger als sechs Pakete hinein passen. Die Nachrichtentexte bleiben als Ciphertext gespeichert; Metadaten und Cursor sind im Cache lesbar vorhanden.

Verlauf und Cursor werden gemeinsam als ein Blob geschrieben. Dadurch kann ein Neustart nicht versehentlich einen neueren separat geschriebenen Cursor mit einem älteren Verlauf kombinieren. Beim Laden prüft der Client Format, Reihenfolge, Entschlüsselbarkeit und die Zuordnung zur aktuellen Konfiguration.

Diese Zuordnung heißt im Code `scope` und hängt von API-Adresse, Token und Schlüssel ab. Wechselt eine dieser Grundlagen, soll ein alter lokaler Ausschnitt nicht ungeprüft als aktueller Verlauf gelten.

Ein gescheiterter Cache-Schreibvorgang muss den Empfang in der laufenden Sitzung nicht anhalten. Falls danach keine neuere erfolgreiche Sicherung folgt, beginnt der nächste Start wieder beim älteren gespeicherten Cursor. Dann liefert der Server die fehlenden Nachrichten erneut. Du kannst diese Wiederholung als gewollte Wiederherstellung verstehen.

Es gibt allerdings einen schwierigen Sonderfall. Ein formgültiges Paket, das sich nicht entschlüsseln lässt, wird im laufenden Empfang als unlesbarer Eintrag verarbeitet. Der Cursor schreitet fort. Enthält der gespeicherte Cache beim Neustart noch diesen Eintrag, wird der Cache beim Entschlüsselungscheck nicht übernommen. Ein späteres robusteres Fehlermodell könnte solche dauerhaft problematischen Pakete ausdrücklich behandeln, statt ihre Folgen nur über Cacheverwerfung abzufangen.

Auch der Speicheraufwand verdient beim Ausbau Aufmerksamkeit. Der Code schreibt beim Sichern eines empfangenen Pakets den Cache neu. Eine Bündelung könnte Schreibarbeit reduzieren, vergrößert aber den Bereich, der nach einem Stromausfall erneut geladen werden muss. Dafür gibt es keinen universell richtigen Wert; die Entscheidung hängt vom gewünschten Wiederherstellungsverhalten ab.

## 10. Das Display bestätigt die Wirklichkeit

Der Bildpuffer im RAM und das Bild auf dem E-Paper sind zwei verschiedene Zustände. `drawScreen()` im Controller stellt den lesenden Frameauftrag zusammen. Der Renderer füllt in `drawFrame()` den Puffer mit der ausgewählten Seite und überträgt ihn mit `display.display(...)` an das Panel.

Die Darstellung arbeitet meist mit Teilaktualisierungen. Vollrefreshs reinigen Bildreste beim ersten Bild, bei Seitenwechseln und nach einem Intervall. Für das animierte Pferd ist dieses Intervall länger; die Reinigung wartet außerdem auf eine neutrale Idle-Pose.

Die kleine Klasse `LuBoDisplayPanel` passt die Randsteuerung an. Sie liegt im eigenen Projekt und überschreibt gezielt Refreshmethoden. Das ist wartbarer, als eine Änderung direkt in den heruntergeladenen Bibliotheksdateien zu verstecken, die ein späterer Neuaufbau ersetzen könnte.

Nach einem fehlgeschlagenen BUSY-Check versucht der Renderer einen Reset und erneuten Volltransfer. Bleibt das Panel beschäftigt, setzt er seine Wiederholungsfrist und liefert `DisplayResult.completed == false`. Der Controller behält dann den Zeichenauftrag und quittiert weder Inbox noch Pferdezeit. Erst ein erfolgreiches Ergebnis erlaubt diese Modelländerungen.

Genau diese Bestätigung braucht das Pferd. Seine Haltezeit von mindestens 500 ms beginnt erst mit `onFrameDisplayed()` nach dem Transfer. Würde die Zeit schon beim Anfordern des Frames laufen, könnte ein langsames E-Paper die Zwischenbilder zeitlich überholen.

Der Nachrichtenhinweis folgt demselben Grundgedanken. Vor dem Zeichnen wird die höchste bekannte Eingangssequenz festgehalten. Nach erfolgreicher Übertragung des Chatbilds wird genau dieser Stand als lokal angezeigt bestätigt. Währenddessen später eintreffende Nachrichten bleiben dadurch weiter neu.

Im Ruhemodus bleibt das Bild erhalten, während die Display-Ansteuerung abgeschaltet wird. Der ESP geht dabei nicht in vollständigen Tiefschlaf. Tastatur und WLAN müssen weiterhin arbeiten können. Die erste Taste weckt und wird verbraucht; sie schreibt deshalb keinen unbeabsichtigten Buchstaben.

## 11. Das Pferd ist ein eigenes kleines Modell

Die Pferdelogik besitzt vier Zustände: Wake, Idle, Eat und Happy. Beim Öffnen beginnt Wake, danach folgt Idle. Eine angenommene Fütterung führt über Eat und Happy zurück zu Idle.

`feed()` nimmt eine Fütterung nur bei aktivem, nicht pausiertem Spiel im Idle-Zustand und vorhandenem Vorrat an. Zuerst wird der verringerte Vorrat dauerhaft gespeichert. Danach beginnt die Animation. Damit bleibt die sichtbare Reaktion an eine tatsächlich gesicherte Buchung gekoppelt.

Der Startwert von 800 Karotten gilt derzeit ausdrücklich für die Testphase. Er wird nur beim erstmaligen Anlegen verwendet. Ein bereits gespeicherter Stand hat Vorrang. Die spätere Änderung der Konstante auf fünf würde deshalb vorhandene Geräte nicht automatisch auf fünf zurücksetzen.

Für die Lernspiele gibt es bereits `awardCarrots(amount)`. Diese Funktion ist ein brauchbarer Anschluss, aber noch kein vollständiges Belohnungssystem. Das Lernspiel muss selbst feststellen, wann eine Aufgabe erfolgreich gelöst wurde und ob diese Belohnung schon vergeben ist. Sonst kann wiederholtes Bestätigen oder erneutes Öffnen dieselbe Leistung mehrfach auszahlen.

Auch die Bilder sind Teil des Entwurfs. Die Pferdeframes liegen komprimiert im Flash und werden in einen wiederverwendeten 15.000-Byte-Puffer entpackt. Ein RLE-Paar beschreibt Anzahl und Bitmapwert. Der Decoder prüft unter anderem die Zielkapazität, die Laufgrenzen und die genaue Endgröße. [Kapitel 05](05-grafikdaten-und-decoder.md) erklärt diese Logik und ordnet jede generierte Datenzeile ihrem tatsächlichen Bildbereich zu.

## 12. Papa hat denselben Vertrag, aber andere Grenzen

Papas HTML-Datei verwendet Web Crypto für AES-GCM. Die Bibliothek liefert Ciphertext und Tag zusammen. Der Client trennt die letzten 16 Bytes als `tag` ab und setzt beide Teile beim Entschlüsseln wieder zusammen. So bleibt das Paket zu LuBos mbedTLS-Implementierung kompatibel.

Der Browser lädt bis zu 50 Nachrichten pro Seite und behält die dargestellten Blasen im DOM. Er synchronisiert regelmäßige und manuelle Abrufe und merkt eine Sitzungsgeneration. Eine verspätete Antwort aus einer alten Verbindung darf dadurch nicht in eine neu verbundene Sitzung schreiben.

Diese Sorgfalt ist eine Stärke. Gleichzeitig ist die Browserseite beim Wiederanlauf deutlich einfacher als LuBo: Token, Schlüssel, Cursor und Pending-Paket liegen nur im RAM. Nach einem Neuladen muss Papa erneut verbinden. Eine zuvor unklar abgeschlossene Sendung besitzt dann ihr altes lokales Retrypaket nicht mehr.

Auch die Antwortprüfung ist weniger streng als auf dem ESP. Die Browserseite vertraut stärker auf den regulären Serververtrag und vergleicht eine erfolgreiche POST-Antwort nicht Feld für Feld mit dem ausstehenden Paket. Wer daraus eine dauerhafte Alltagsanwendung machen möchte, findet hier einen sinnvollen nächsten Verbesserungsbereich.

Ein gehosteter Nachfolger könnte denselben HTTP-Vertrag verwenden. Die aktuelle CORS-Freigabe ist allerdings auf lokale Dateien mit `Origin: null` zugeschnitten. Für eine normale HTTPS-Webseite müsste deren tatsächliche Origin bewusst ergänzt werden.

Die gesamte Datei, einschließlich HTML und CSS, ist in [Kapitel 06](06-papas-browser-client.md) erläutert.

## 13. Was ich an diesem Code beibehalten würde

Die zuverlässige Nachrichtenidentität ist das stärkste zusammenhängende Konzept des Projekts. Lokales Pending, unveränderte Wiederholung, Serververgleich und eindeutiger Index greifen ineinander. Ebenso wichtig ist die Trennung von Sendesequenz und Empfangscursor. Beide Eigenschaften sollten bei neuen Oberflächen und Outboxfunktionen erhalten bleiben.

Auch die Trennung langsamer Arbeit durch Tasks und Queues passt zur Hardware. Die Zustandsmaschinen für WLAN und Pferd sind kleine, nachvollziehbare Modelle. Der gemeinsam gespeicherte Cache mit Cursor und die Displaybestätigung zeigen, dass Neustart und physische Ausgabe im Entwurf berücksichtigt wurden.

Die vorhandenen Größenlimits sind ebenfalls nützlich. Der ESP ist ein begrenztes System. Neue Funktionen müssen sich an einem tatsächlichen Speicherbudget orientieren. Eine Vergrößerung des Verlaufs oder ein zusätzlicher Bildpuffer ist deshalb immer auch eine RAM-Entscheidung.

Bei der Weiterentwicklung würde ich zuerst die Bediengrenzen bearbeiten: mehrere wartende Nachrichten, ein gespeicherter Entwurf und ein bewusst begrenzter Zugriff auf ältere Nachrichten. Die Aufteilung in Editor, Seitensteuerung und Renderer ist umgesetzt. Als nächster Schritt bleiben sichtbarere Startfehler: Beispielsweise wird der Rückgabewert von `chat_keyboard::begin()` in `setup()` derzeit nicht ausgewertet.

Für einen größeren Einsatz wären danach Zugangswechsel, Schlüsselversionen, eine Chatidentität und Betriebsdiagnose wichtig. Die jetzige API ist auf einen gemeinsamen Chat und zwei Tokens zugeschnitten. Es gibt keine anwendungsseitige Ratebegrenzung und keine Verwaltungsroute für Löschen oder Aufbewahrung. Das sind klar benennbare Grenzen, ohne dass man dem vorhandenen privaten Chat dafür bereits einen beobachteten Fehler unterstellen muss.

## 14. Aus offenen Stellen wird ein Arbeitsplan

F1 bis F5 sind die offensichtlich offenen Produktteile. Für ein erstes Lernspiel würde ich eine einzelne kleine Aufgabe vollständig durchziehen: Aufgabe zeigen, Eingabe prüfen, Erfolg darstellen, einmalig belohnen, Escape und Ruhemodus sauber behandeln. Erst danach lohnt sich eine größere Aufgabensammlung.

Die Schnittstellen dafür sind bereits vorhanden. Eine neue `.cpp`-Datei kommt in den `build_src_filter`. `lubo_ui.cpp::handleKey()` leitet Eingaben an den Spielzustand weiter, `lubo_ui::update()` lässt dessen Logik fortschreiten und der Renderer zeichnet in `drawFrame()` den aktuellen Zustand. `awardCarrots()` übernimmt die dauerhafte Veränderung des Vorrats. Das Lernspiel selbst bleibt für seine Fortschritts- und Belohnungsregeln verantwortlich.

Für eine technische Verbesserung solltest du ebenfalls eine vollständige Strecke wählen. Eine Mehrfach-Outbox betrifft Speicherformat, API-Worker und UI gleichzeitig. Ein reiner Schriftwechsel betrifft Zeichenmessung und Zeichnen gemeinsam. Eine Protokolländerung an AAD betrifft alle Clients und die Versionierung. Diese Zusammenhänge sind wichtiger als die Anzahl geänderter Zeilen.

Die ausführliche [Entwicklungsübersicht](README.md) enthält dafür Ansatzstellen, Auswirkungen und sinnvolle Prüfungen. Sie trennt ausdrücklich vorhandene Funktionen, festgehaltene spätere Änderungen und meine Empfehlungen. Historische Absätze im Projektplan sind dabei kein verlässliches alleinstehendes Bild des heutigen Codes: Sie beschreiben auch frühere Stadien, in denen heute vorhandene Funktionen noch fehlten.

## 15. Wie du mit dem Projekt weiterarbeitest

Für die bestehende Firmware verwendest du die PlatformIO-Konfiguration im Projektordner. Auf diesem Rechner ist die vorhandene Umgebung direkt erreichbar:

```powershell
& "$env:USERPROFILE\.platformio\penv\Scripts\platformio.exe" run
```

Dieser Befehl baut die Anwendung. Ein Upload ist ein eigener Vorgang. Für die lokale API-Konfiguration gibt es `scripts/configure-chat-api.py`. Es erhält bestehende Einstellungen; ein später geändertes Token in `server/.env` wird bei bereits vorhandener JSON-Konfiguration nicht automatisch übernommen. Vor einem Zugangstausch solltest du deshalb den im Serverkapitel erklärten Zusammenhang zwischen JSON, privatem Header und Servervariablen verstehen.

Die Serverarbeit findet im Ordner `server` statt. `pnpm check` prüft Format und Regeln, `pnpm test` die vorhandenen HTTP-Tests und `pnpm build` den TypeScript-Code. Für einen echten lokalen Start mit `pnpm exec vercel dev --local` brauchst du außerdem eine passende MongoDB-Konfiguration.

Im Projektordner bündelt `scripts/test.ps1` die vorhandenen lokalen Prüfungen, einschließlich Editor und Controllerintegration, sowie den Firmware-Build. `-Server` ergänzt die Serverprüfungen. Der optionale Gerätetest `-Device` startet die installierte Firmware zweimal neu und prüft unter anderem Cache und Cursor. Er ist eine eigene Geräteaktion; die Dokumentationsprüfung führt ihn nicht aus.

Ein bestandener Build beantwortet die Frage, ob sich der Code übersetzen lässt. Ein Hosttest prüft konkrete Logik unter nachgebildeten Bedingungen. Ein echter Datenbanktest prüft den Speicherbetrieb. Ein Gerätetest zeigt Verhalten auf der angeschlossenen Hardware. Wenn du diese Nachweise auseinanderhältst, kannst du eine Änderung begründen, ohne ihr mehr Zuverlässigkeit zuzuschreiben, als tatsächlich geprüft wurde.

Für deine nächste Änderung nimmst du am besten einen vollständigen Weg durch dieses Buch und die Zeilenreferenz: vom auslösenden Ereignis über den veränderten Zustand bis zur gespeicherten oder sichtbaren Wirkung. Dort liegt das Arbeitswissen, mit dem du LuBo eigenständig weiterbauen kannst.
