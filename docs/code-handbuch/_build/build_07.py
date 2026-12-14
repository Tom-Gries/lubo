"""Erzeugt Kapitel 07 mit lückenloser Zuordnung zu den STM32-Quelldateien."""
from pathlib import Path
import hashlib
import html
import json

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "docs/code-handbuch/07-tastatur-firmware.md"
ANNOTATIONS = {}
SECTIONS = {}


def notes(path, text):
    result = {}
    for row in text.strip().splitlines():
        number, explanation = row.split(" ", 1)
        number = int(number)
        if number in result:
            raise ValueError(f"Doppelte Erklärung: {path}:{number}")
        result[number] = explanation
    ANNOTATIONS[path] = result


BASE = "keyboard/keebdeck_basic_i2c/"

notes(BASE + "i2c_slave_kbd.h", r"""
1 Erhält den übernommenen Urheberhinweis für den I²C-Slave von eggfly beziehungsweise TypixDeck.
2 Kennzeichnet die Datei mit dem im Original angegebenen SPDX-Lizenzausdruck GPL-2.0-or-later.
3 Trennt die Herkunftshinweise optisch von der Beschreibung der Schnittstelle; der Kommentar führt nichts aus.
4 Beschreibt den Ausgang der Schnittstelle: Matrix-Tastenereignisse gehen über den Slave an den ESP-Host. Dessen aktuelles PlatformIO-Ziel ist separat konfiguriert.
5 Verweist für Register und Ereignisbits auf die Implementierungsdatei; der Header definiert selbst kein anderes Paketformat.
6 Verhindert mehrfaches Einbinden dieses Headers in derselben Übersetzungseinheit.
8 Liefert uint8_t für Zeile, Spalte und die Einbyte-Registerdaten.
9 Liefert bool für den Druck-/Loslasszustand im C-Code.
11 Deklariert die einmalige Initialisierung von FIFO, Pins, I²C1 und Interrupt.
12 Deklariert das Einreihen eines physischen Matrixereignisses mit Zeile, Spalte und gedrückt/frei; ein QMK-Keycode wird nicht übertragen.
""")
SECTIONS[BASE + "i2c_slave_kbd.h"] = [(1, "Öffentliche Slave-Schnittstelle")]

notes(BASE + "i2c_slave_kbd.c", r"""
1 Erhält den Urheberhinweis des übernommenen I²C-Slavecodes.
2 Kennzeichnet den im Original festgelegten SPDX-Lizenzausdruck.
3 Trennt den Lizenzkopf von der Herkunfts- und Hardwarebeschreibung.
4 Dokumentiert die Anpassung für KeebDeck Basic am angegebenen Datum.
5 Nennt den festen Upstream-Commit der übernommenen STM32F042-I²Cv2-Implementierung, damit sich die Herkunft nachvollziehen lässt.
6 Dokumentiert PB6 als SCL, PB7 als SDA und die vorgesehenen 4,7-kOhm-Pull-ups des Basic-Designs.
7 Beschreibt die vorgesehene 3,3-V-Busspannung und die noch am konkreten Board zu prüfende Bestückung; die Zeile konfiguriert keine Hardware.
8 Trennt die Pinbeschreibung von der Taktkonfiguration.
9 Beschreibt die erwartete QMK-Plattformkonfiguration mit eingeschaltetem HSI-Oszillator.
10 Ergänzt HSI als I²C1-Kerneltakt und den ausgeschalteten konkurrierenden HAL-I²C1-Treiber; diese Voraussetzungen liegen im vollständigen QMK-Aufbau.
11 Trennt die Taktannahmen vom Registerprotokoll.
12 Dokumentiert die siebenbittige Slaveadresse 0x1F und die Herkunft des Protokolls aus TypixDeck.
13 Warnt, dass dieselbe Adresse keine Kompatibilität zum BBQ10-Protokoll bedeutet.
14 Beschreibt den Zugriff: zuerst einen Registerzeiger schreiben, danach ein oder mehrere Bytes lesen.
15 Dokumentiert ID-Register null mit der festen Kennung 0x6B.
16 Dokumentiert Register eins als Zahl wartender Ereignisse mit höchstens 31 nutzbaren Einträgen.
17 Dokumentiert Register zwei als Entnahme eines Ereignisses je gelesenem Byte; bei leerem FIFO wird null geliefert.
18 Definiert zwei wichtige Regeln: kein automatisches Weiterzählen des Registerzeigers und kein Zurücksetzen durch STOP.
19 Trennt Registerbeschreibung und Bitformat der Ereignisse.
20 Definiert Druckstatus in Bit sieben, Matrixzeile in Bits vier bis sechs und Matrixspalte in den unteren vier Bits.
21 Erklärt den Sonderfall Escape-Loslassen an Matrixposition null/null: Das vollständig kodierte Ereignis ist selbst das Byte 0x00.
22 Fordert deshalb den Host auf, COUNT zuerst zu lesen und exakt diese Ereigniszahl zu entnehmen.
23 Verbietet die falsche Interpretation eines Nullbytes als Ende oder als ungültiges Ereignis.
24 Trennt das Datenformat von der Entscheidung gegen eine separate Interruptleitung.
25 Erklärt den Pinfkonflikt: PA13 gehört im Basic zur ersten Matrixspalte und darf nicht als zusätzlicher Interruptausgang belegt werden.
26 Legt Polling des FIFO-Zählers fest und dokumentiert die Übernahme der bestehenden FIFO-/ISR-Logik.
27 Trennt die Interruptentscheidung von den Taktannahmen.
28 Dokumentiert, dass der feste TIMINGR-Wert für die übernommenen 8 MHz I²C1-Kerneltakt ausgelegt ist.
29 Begrenzt die Aussage des Codes: Reale Busfunktion bei 100 beziehungsweise 400 kHz muss an Hardware geprüft werden; der Kommentar ist kein Messergebnis.
31 Bindet QMK-Grundtypen, Tastenereignisse und die ChibiOS-Systemfunktionen ein.
32 Bindet Hardwareabstraktion, STM32-Register, Pinmodi, Takt- und Interruptfunktionen ein.
33 Prüft die Implementierung gegen die öffentliche Slave-Schnittstelle.
35 Legt die siebenbittige I²C-Adresse fest; die Registerdarstellung mit verschobenem Wert folgt erst in der Initialisierung.
36 Legt die feste Protokollkennung fest, die der ESP beim Erkennen des Keyboards erwartet.
38 Benennt die Registernummer für das ID-Byte.
39 Benennt die Registernummer für die aktuell wartende Ereignisanzahl.
40 Benennt die Registernummer, deren Lesen jeweils ein FIFO-Ereignis verbraucht.
42 Reserviert 32 Ringpositionen; Moduloarithmetik erlaubt prinzipiell auch andere Längen, aber eine Position bleibt als Leer/Voll-Unterscheidung unbenutzt.
44 Legt den privaten Ringpuffer an; volatile hält die Zugriffe zwischen Hauptkontext und ISR sichtbar, ersetzt aber keine Synchronisation.
45 Hält den Schreibindex des Ereigniserzeugers; der statische Wert beginnt beim Programmstart mit null.
46 Hält den Leseindex des I²C-Interruptverbrauchers; Gleichheit mit head bedeutet leer.
47 Merkt das zuletzt vom Master geschriebene Register, unabhängig von einzelnen STOP-Bedingungen.
49 Definiert die interne Berechnung der aktuellen Ringbelegung; inline erlaubt eine direkte Einbettung des kurzen Aufrufs.
50 Berechnet den Abstand von tail zu head modulo 32; das Ergebnis liegt zwischen null und 31 und wird als Byte geliefert.
51 Schließt fifo_count nach Rückgabe der Belegung.
53 Erhält den Upstream-Benachrichtigungshook als Funktionsstelle, obwohl auf dem Basic keine GPIO-Ausgabe erfolgt.
54 Definiert den absichtlich leeren Benachrichtigungshook, den Erzeuger und Verbraucher weiter aufrufen dürfen.
55 Begründet die Anpassung erneut mit der Belegung PA13 als erste Matrixspalte.
56 Legt fest, dass kein Ersatz-Interruptpin nötig ist, weil der ESP das COUNT-Register abfragt.
57 Schließt den Hook ohne Hardwarewirkung.
59 Beginnt den öffentlichen Erzeugerpfad: QMK liefert Zeile, Spalte und Druckzustand.
60 Kodiert den Druckstatus als 0x80, begrenzt die Zeile auf drei und die Spalte auf vier Bits und kombiniert sie mit bitweisem Oder.
61 Betritt den ChibiOS-Systemlock, damit die anschließende Veröffentlichung des FIFO-Eintrags zum Interruptkontext koordiniert ist.
62 Berechnet die nächste Ringposition mit Umlauf von der letzten Position zu null.
63 Erkennt einen freien Platz daran, dass der nächste Schreibindex nicht den Leseindex erreicht; andernfalls wird das neue Ereignis ohne Statusmeldung verworfen.
64 Schreibt das vollständige Ereignisbyte an die aktuelle noch freie Schreibposition.
65 Veröffentlicht erst danach den weitergerückten Schreibindex, damit ein Leser kein noch ungeschriebenes Ereignis sieht.
66 Schließt den Nur-bei-Platz-Zweig; im Vollfall bleiben FIFO und Schreibindex unverändert.
67 Ruft den auf diesem Board wirkungslosen Benachrichtigungshook auch nach einem verworfenen Ereignis auf.
68 Verlässt den Systemlock und gibt die vorher gesperrte Verarbeitung wieder frei.
69 Schließt den Erzeugerpfad ohne Rückgabe eines Erfolgs- oder Überlaufwerts.
71 Definiert die interne Ereignisentnahme, die ausschließlich aus der I²C-ISR aufgerufen wird.
72 Prüft leeren FIFO durch Gleichheit von Schreib- und Leseindex.
73 Liefert bei leerem FIFO null, ohne einen Index zu verändern; das Byte ist allein nicht von einem echten Escape-Release unterscheidbar.
74 Schließt die Leerprüfung, sodass der folgende Zugriff nur bei vorhandenem Ereignis erfolgt.
75 Liest das nächste FIFO-Byte an der aktuellen Verbraucherposition.
76 Rückt den Verbraucherindex mit Ringumlauf um eins vor und gibt damit genau einen Platz frei.
77 Ruft den leeren Basic-Benachrichtigungshook nach der Entnahme auf.
78 Liefert das zuvor gelesene Ereignisbyte an die Registerantwort zurück.
79 Schließt die interne FIFO-Entnahme.
81 Dokumentiert die STM32F0-Zuordnung von I²C1 zu IRQ23 und dem Vektoroffset 0x9C.
82 Definiert mit dem ChibiOS-OSAL-Makro den Interrupt-Handler Vector9C für I²C1.
83 Führt den vorgeschriebenen OSAL-Eintritt in die Interruptbehandlung aus.
85 Liest die I²C-Statusflags einmal in einen lokalen Snapshot; die folgenden unabhängigen if-Zweige können mehrere darin gesetzte Flags behandeln.
87 Prüft, ob die Slaveadresse gerade erkannt wurde.
88 Prüft innerhalb der Adressphase die Richtung: DIR bedeutet Slave sendet zum lesenden Master.
89 Begründet, warum vor dem neuen Lesetransfer ein alter Senderegisterinhalt verworfen wird.
90 Setzt das TXE-Bit in ISR, um den vorhandenen TXDR-Inhalt für die neue Senderphase zu leeren.
91 Schließt die richtungsabhängige Senderegisterbereinigung.
92 Bestätigt die Adresserkennung durch Schreiben von ADDRCF ins Interrupt-Clear-Register.
93 Schließt den ADDR-Zweig.
94 Prüft, ob ein vom Master geschriebenes Byte im Empfangsregister vorliegt.
95 Dokumentiert, dass Master-Schreiben ausschließlich der Wahl des Registerzeigers dient.
96 Erklärt, dass auch weitere Schreibbytes nur den Zeiger erneut überschreiben; es gibt hier keine schreibbaren Datenregister.
97 Übernimmt das Byte aus RXDR als neuen Registerzeiger; es wird nicht als Taste oder FIFO-Inhalt interpretiert.
98 Schließt den Empfangs-/Registerwahlzweig.
99 Prüft, ob der Master ein weiteres Sendebyte vom Slave benötigt.
100 Reserviert eine lokale Bytevariable für die zu liefernde Registerantwort.
101 Wählt die Antwort anhand des zuletzt geschriebenen Registerzeigers.
102 Liefert für das ID-Register stets 0x6B und beendet diesen switch-Zweig.
103 Liefert für COUNT den momentanen FIFO-Abstand, ohne ein Ereignis zu entfernen.
104 Liefert für POP ein Ereignis und verbraucht es; bei leerem FIFO liefert die Hilfsfunktion null.
105 Liefert für unbekannte Registernummern 0xFF als festgelegten Ersatzwert.
106 Schließt die Registerauswahl; jeder Zweig hat v gesetzt.
107 Schreibt das ausgewählte Antwortbyte in TXDR und bedient damit die aktuelle Sendeanforderung.
108 Schließt den TXIS-Zweig; der Registerzeiger wird dabei absichtlich nicht erhöht.
109 Prüft die NACK-Flagge, etwa wenn der Master das letzte Byte seines Lesevorgangs nicht mehr bestätigt.
110 Löscht die NACK-Flagge durch ihr vorgesehenes Clearbit, damit sie den Handler nicht erneut auslöst.
111 Schließt die NACK-Behandlung.
112 Prüft eine empfangene STOP-Bedingung am Ende eines Bustelegramms.
113 Löscht nur die STOP-Flagge; FIFO und Registerzeiger bleiben erhalten.
114 Schließt die STOP-Behandlung.
116 Führt den vorgeschriebenen OSAL-Austritt aus der Interruptbehandlung aus.
117 Schließt den gesamten I²C1-Interrupt-Handler.
119 Beginnt die einmalige Slaveinitialisierung nach dem QMK-Keyboardstart.
120 Setzt beide Ringindizes gemeinsam auf null; alte Ereignisse sind danach logisch verworfen.
121 Setzt das Startregister auf ID, damit ein erstes Lesen ohne vorherige Registerwahl die Kennung liefert.
123 Aktiviert den APB1-Takt des I²C1-Peripherieblocks; das zweite Argument steuert die Makrooption für den Takt im Low-Power-Kontext.
124 Setzt I²C1 über das APB1-Resetbit in einen definierten Ausgangszustand zurück.
126 Dokumentiert die Pins und Alternate Function eins mit Open-Drain; die nötigen Pull-ups kommen von der Platine.
127 Schaltet PB6 in die I²C1-Alternativfunktion und Open-Drain für SCL.
128 Schaltet PB7 entsprechend für SDA; PA13 wird nicht als Interruptpin angerührt.
130 Deaktiviert das I²C-Peripherie-Enable PE während der folgenden Registerkonfiguration.
131 Setzt den festen übernommenen Timingregisterwert für die dokumentierte 8-MHz-Kerntaktannahme; diese Zuweisung misst keine tatsächliche Busgeschwindigkeit.
132 Löscht das erste eigene Adressregister, bevor Adresse und Aktivierung neu geschrieben werden.
133 Aktiviert Own Address eins und schreibt die siebenbittige Slaveadresse an die vom Register verlangte um ein Bit verschobene Position.
134 Aktiviert I²C1 sowie Interruptquellen für Adresse, Empfang und Sendeanforderung.
135 Aktiviert zusätzlich STOP- und NACK-Interrupts; weitere Busfehlerquellen werden hier nicht gesondert behandelt.
137 Aktiviert den I²C1-Interrupt im NVIC mit Priorität drei, damit die gesetzten Peripheriequellen den Handler auslösen können.
139 Dokumentiert abschließend den Pinvertrag: PA13 bleibt beim QMK-Matrixtreiber.
140 Schließt die Slaveinitialisierung.
""")
SECTIONS[BASE + "i2c_slave_kbd.c"] = [(1, "Herkunft, Hardwareannahmen und vollständiger Protokollvertrag"), (31, "Abhängigkeiten, Registerkonstanten und FIFO-Zustand"), (49, "fifo_count und int_line_update"), (59, "kbd_i2c_push_event: Ereignis erzeugen"), (71, "fifo_pop_isr: Ereignis verbrauchen"), (81, "Vector9C: I²C-Interrupt behandeln"), (119, "kbd_i2c_slave_init: Hardware starten")]

notes(BASE + "keebdeck_basic_i2c.c", r"""
1 Erhält den Urheberhinweis für die ursprüngliche Basic-Tastaturintegration von Solder Party.
2 Erhält zusätzlich den Urheberhinweis für den übernommenen TypixDeck-I²C-Anteil.
3 Kennzeichnet den im Original angegebenen SPDX-Lizenzausdruck GPL-2.0-or-later.
4 Trennt Lizenzkopf und Anpassungsbeschreibung ohne Laufzeitwirkung.
5 Dokumentiert den Einbau der I²C-Erweiterung in die ursprüngliche 6-mal-12-Matrix am angegebenen Datum.
6 Beschreibt, dass Keymap und USB-Pinremap beibehalten und die I²C-Ereignishooks ergänzt wurden.
8 Bindet Hardwaredefinitionen wie SYSCFG und dessen USB-Remapbit ein.
9 Bindet QMK-Ereignistypen sowie Keyboard-/Userhooks ein.
10 Bindet die zwei öffentlichen I²C-Slavefunktionen ein.
12 Definiert den QMK-Boardinitialisierungshook für die boardspezifische USB-Verdrahtung.
13 Dokumentiert das auf diesem Board nötige Umschalten der USB-Signale von den Standardpins auf PA9/PA10.
14 Setzt das Remapbit per Oder-Zuweisung in SYSCFG, ohne andere CFGR1-Einstellungen zu löschen.
15 Schließt die boardspezifische USB-Initialisierung.
17 Definiert den Keyboardhook nach der allgemeinen QMK-Initialisierung.
18 Startet den I²C-Slave mit geleertem FIFO, gewählten Pins und aktiviertem Handler.
19 Ruft danach den optionalen Userhook auf, damit dessen vorhandene Startlogik weiterhin ausgeführt wird.
20 Schließt den Keyboard-Post-Init-Hook.
22 Definiert den Hook für QMK-Tastenereignisse; keycode gehört zum QMK-Pfad und record enthält die Matrixposition.
23 Stellt zuerst die rohe Zeile, Spalte und Druckinformation in den I²C-FIFO; der nachfolgende USB-Keymapfilter kann diese Kopie nicht mehr unterdrücken.
24 Übergibt das ursprüngliche QMK-Keycode-/Record-Paar an den Userhook und übernimmt dessen bool-Rückgabe für die weitere QMK-Verarbeitung.
25 Schließt den Keyboard-Ereignishook.
""")
SECTIONS[BASE + "keebdeck_basic_i2c.c"] = [(1, "Herkunft und QMK-Abhängigkeiten"), (12, "board_init: USB-Pinremap"), (17, "keyboard_post_init_kb: Slave starten"), (22, "process_record_kb: Matrixereignis und Userhook")]

notes(BASE + "keymaps/default/keymap.c", r"""
1 Erhält den Urheberhinweis der originalen Basic-Standardkeymap.
2 Kennzeichnet deren SPDX-Lizenzausdruck GPL-2.0-or-later.
4 Bindet den durch QMK ausgewählten Keyboardheader einschließlich LAYOUT und Tastencodes ein.
6 Beginnt eine Aufzählung eigener QMK-Keycodes für die zusätzlichen Leertastenkontakte.
7 Legt KC_SPC2 ab SAFE_RANGE außerhalb der schon verwendeten Standard-Keycodes an.
8 Vergibt den nächsten eigenen Wert für den dritten Leertastenkontakt KC_SPC3.
9 Schließt die Aufzählung eigener Keycodes mit dem bei einer C-Typdeklaration nötigen Semikolon.
11 Definiert unveränderliche QMK-Keymaps im Programmspeicher; die Dimensionen verwenden die vom Keyboard generierten Matrixgrößen.
12 Beginnt die Grundebene null über das LAYOUT-Makro, das die folgenden Positionen auf die Matrix abbildet.
13 Belegt die oberste Matrixreihe mit Escape, F1, reserviertem transparentem Platz, F2 bis F6, Backspace, Minus, linker Klammer und Enter.
14 Belegt die nächste Reihe mit Gravis, Ziffern eins bis null und Gleichheitszeichen.
15 Belegt die dritte Matrixreihe in der tatsächlichen Basic-Reihenfolge E, Q, W, Tab, R bis P und rechter Klammer.
16 Belegt den ersten Kontakt mit MO(1), also gehaltener Fn-Ebene eins; die übrigen Positionen enthalten A bis L, Semikolon und Apostroph.
17 Belegt die fünfte Reihe mit linker Shifttaste, Z bis M, Komma, Punkt, Schrägstrich und Pfeil nach oben.
18 Belegt die letzte Reihe mit Modifikatoren, Backslash, drei getrennten Space-Keycodes, rechtem Alt, Pfeilen links/unten/rechts und rechter Shifttaste.
19 Schließt die LAYOUT-Argumentliste der Grundebene und trennt sie von der nächsten Ebene.
20 Beginnt Ebene eins, die durch Halten von MO(1) auf der Grundebene aktiviert wird.
21 Lässt die meisten oberen Positionen transparent zur darunterliegenden Ebene; Backspace wird Delete und Minus wird F11.
22 Macht die Ziffernpositionen zu F1 bis F10 und die Gleichheitsposition zu F12; Gravis bleibt transparent.
23 Lässt die gesamte dritte Reihe unverändert durch die darunterliegende Ebene bestimmen.
24 Lässt auch die mittlere Buchstabenreihe transparent; Fn benötigt keine eigene neue Textbelegung.
25 Lässt die fünfte Reihe transparent, außer dass die Aufwärtspfeilposition Page Up erzeugt.
26 Belegt die drei Leertastenkontakte mit Helligkeitswechsel BL_STEP und die Pfeilpositionen mit Home, Page Down und End; Modifikatoren bleiben transparent.
27 Schließt die LAYOUT-Argumentliste von Ebene eins.
28 Schließt die vollständige Initialisierung des zweiebenigen Keymaparrays.
30 Beschreibt den Zweck des folgenden USB-Filters: Mehrere gedrückte Space-Kontakte sollen nicht mehrere logische USB-Leerzeichen auslösen.
31 Definiert den Userhook der Keymap; er erhält bereits den von QMK für die aktive Ebene bestimmten Keycode.
32 Merkt die Zahl aktuell gedrückter Space-Kontakte über mehrere Ereignisse hinweg.
34 Wählt Sonderverarbeitung anhand des QMK-Keycodes und nicht anhand der Matrixposition.
35 Beginnt die gemeinsame Behandlung des normalen Spacecodes ohne eigenen abschließenden break.
36 Nimmt KC_SPC2 in denselben Fall auf, damit der zweite Dome logisch zur selben Taste gehört.
37 Nimmt auch KC_SPC3 in den gemeinsamen Leertastenfall auf.
38 Unterscheidet neu gedrückte Kontakte von losgelassenen Kontakten.
39 Prüft, ob dies der erste gerade gedrückte Kontakt der logischen Leertaste ist.
40 Meldet nur bei diesem ersten Kontakt einen USB-Space-Druck über register_code.
42 Zählt den neuen gedrückten Kontakt unabhängig davon, ob es der erste, zweite oder dritte war.
43 Schließt den Druckzweig und beginnt den Loslasszweig desselben Spaceereignisses.
44 Verringert die Zahl gehaltener Space-Kontakte; es gibt hier keine zusätzliche Unterlaufprüfung, gepaarte QMK-Ereignisse werden vorausgesetzt.
46 Prüft, ob nach diesem Loslassen kein weiterer Space-Kontakt mehr gehalten wird.
47 Meldet dann genau ein USB-Space-Loslassen über unregister_code.
48 Schließt den Loslasszweig der Spacebehandlung.
49 Unterbindet für die drei Space-Keycodes die weitere Standardverarbeitung, da register/unregister sie bereits als eine logische Taste behandelt haben.
50 Schließt die Keycode-Fallunterscheidung; alle anderen Keycodes wurden darin nicht verändert.
52 Gibt alle anderen Tastencodes für die normale weitere QMK-Verarbeitung frei.
53 Schließt den Keymap-Userhook.
""")
SECTIONS[BASE + "keymaps/default/keymap.c"] = [(1, "Abhängigkeiten und eigene Space-Keycodes"), (11, "keymaps: Grundebene und gehaltene Fn-Ebene"), (30, "process_record_user: Spacekontakte im USB-Pfad zusammenführen")]

notes(BASE + "config.h", r"""
1 Verhindert mehrfaches Einbinden dieses QMK-Konfigurationsheaders.
3 Dokumentiert die Anforderung, Matrixabtastung und I²C-Ereignisse schon mit reiner 3,3-V-Versorgung aktiv zu halten.
4 Erweitert diese Anforderung auf fehlenden USB-Host beziehungsweise einen zuvor verbundenen suspendierten Host.
5 Definiert den QMK-Schalter NO_USB_STARTUP_CHECK; die wirksame USB-/Suspendbehandlung ergibt sich zusammen mit dem festgelegten QMK-Core, nicht aus einem eigenen Loop in dieser Datei.
""")
SECTIONS[BASE + "config.h"] = [(1, "Betrieb ohne aktiven USB-Host")]

notes(BASE + "rules.mk", r"""
1 Aktiviert Link Time Optimization im QMK-Build; der Linker kann über Übersetzungseinheiten hinweg optimieren.
3 Ergänzt die zusätzliche I²C-Slaveimplementierung in der Quellenliste; Keyboard- und Keymapdatei werden über die üblichen QMK-Regeln gefunden.
""")
SECTIONS[BASE + "rules.mk"] = [(1, "QMK-Bauoptionen")]

notes(BASE + "keyboard.json", r"""
1 Öffnet das gesamte JSON-Objekt der QMK-Keyboarddefinition; JSON enthält Daten für den Build und keine direkt laufende C-Funktion.
2 Öffnet die Konfiguration der Tastaturhintergrundbeleuchtung.
3 Wählt STM32-Pin PA15 als Backlight-Ausgang; dies ist keine zusätzliche I²C-Interruptleitung.
4 Konfiguriert acht Helligkeitsstufen für die QMK-Hintergrundbeleuchtung.
5 Wählt den softwarebasierten QMK-Backlighttreiber.
6 Schließt das Backlightobjekt; das Komma trennt es vom folgenden obersten Konfigurationsfeld.
7 Legt stm32-dfu als QMK-Bootloadertyp fest; dieses Feld führt selbst keinen Bootloaderwechsel und keinen Flashvorgang aus.
8 Legt die Matrixscanrichtung ROW2COL für die generierte QMK-Konfiguration fest.
9 Öffnet die Vorgabe für die Anzahl dynamischer Keymapebenen.
10 Legt dafür zwei Ebenen fest; auch die hier vorhandene statische Keymap definiert die Grund- und die Fn-Ebene.
11 Schließt das Objekt für die dynamische Keymapkonfiguration.
12 Öffnet die beim QMK-Build ein- oder auszuschaltenden Funktionsmerkmale.
13 Schaltet die Backlightunterstützung ein; Pin und Stufen stehen weiter oben.
14 Aktiviert QMK-Bootmagic und damit dessen Startkombinationsfunktionen; der konkrete Ablauf liegt im QMK-Core.
15 Aktiviert die QMK-Commandfunktion für die dort definierten Tastaturbefehle.
16 Aktiviert die QMK-Konsole für Diagnoseausgaben; sie ist vom I²C-Ereignisprotokoll getrennt.
17 Deaktiviert zusätzliche USB-System-/Medientastencodes des Extrakey-Features.
18 Deaktiviert die QMK-Maustastenfunktion.
19 Deaktiviert NKRO im USB-Pfad; die I²C-Seite bleibt trotzdem ein FIFO einzelner Matrixereignisse.
20 Schließt das Objekt der Feature-Schalter.
21 Setzt den von QMK verwendeten Keyboardnamen auf KeebDeck Basic.
22 Nennt solderparty als Maintainer der zugrundeliegenden Keyboarddefinition.
23 Setzt den Herstellertext auf Solder Party.
24 Öffnet die Definition der physischen Matrixpins.
25 Aktiviert die Ghosting-bezogene Matrixkonfiguration für den QMK-Aufbau; dieses Flag ersetzt keine Auswertung der realen Schaltung.
26 Ordnet zwölf Matrixspalten den Pins PA13, PA14, PB3, PA1 bis PA7 sowie PB0 und PB1 zu; PA13 und PA14 stehen daher im Tastaturbetrieb für die Matrix in Verwendung.
27 Ordnet sechs Matrixzeilen den Pins PA0, PF1, PF0, PB8, PB5 und PB4 zu.
28 Schließt die Matrixpindefinition; PB6 und PB7 bleiben für den zusätzlichen I²C-Slave außerhalb dieser Liste.
29 Wählt den STM32F042 als Zielprozessor für den QMK-Build; der ESP aus dem Hauptprojekt ist ein anderer Mikrocontroller.
30 Hinterlegt die Produkt-Webadresse als Metadatum; es wird von dieser Zeile keine Netzwerkanfrage ausgeführt.
31 Öffnet die Metadaten des USB-Geräts.
32 Setzt die im USB-Descriptor angegebene Geräteversion auf 1.0.0.
33 Setzt die konfigurierte USB-Produktkennung auf den Hexwert 0x1209; das ist keine I²C-Adresse.
34 Setzt die konfigurierte USB-Herstellerkennung auf den Hexwert 0xC182.
35 Schließt die USB-Metadaten.
36 Öffnet Vorgaben für die beim Start anzuwendenden Tastatureinstellungen.
37 Öffnet darin die Backlight-Standardeinstellung.
38 Setzt die voreingestellte Hintergrundbeleuchtung auf Stufe drei.
39 Schließt die Backlight-Standardeinstellung ohne weiteres gleichrangiges Feld in settings.
40 Schließt das gesamte Settingsobjekt.
41 Öffnet die Definition der benannten Tastaturlayouts.
42 Öffnet das hier einzige Layout mit dem Namen LAYOUT, auf das die C-Keymap Bezug nimmt.
43 Öffnet dessen geordnete Liste von Layoutpositionen; ihre Reihenfolge bestimmt die Argumentfolge des LAYOUT-Makros.
121 Schließt die Liste mit allen 72 Matrix-/Layoutpositionen.
122 Schließt die konkrete LAYOUT-Definition.
123 Schließt das übergeordnete Layoutobjekt.
124 Schließt die gesamte gültige JSON-Keyboarddefinition ohne abschließendes Semikolon.
""")
SECTIONS[BASE + "keyboard.json"] = [(1, "Hardware, USB- und QMK-Features"), (41, "LAYOUT: alle 72 Positionen einzeln zuordnen")]

# Die Beschreibung jeder Matrixposition nennt ihren konkreten Namen aus der
# mitgelieferten Grundebene. JSON-Zeile und Koordinaten werden aus der Quelle
# gelesen, damit kein handkopierter Code von der echten Definition abweicht.
POSITION_NAMES = [
    ["Escape", "F1", "reservierter transparenter Platz", "F2", "F3", "F4", "F5", "F6", "Backspace", "Minus", "linke eckige Klammer", "Enter"],
    ["Gravis", "Ziffer 1", "Ziffer 2", "Ziffer 3", "Ziffer 4", "Ziffer 5", "Ziffer 6", "Ziffer 7", "Ziffer 8", "Ziffer 9", "Ziffer 0", "Gleichheitszeichen"],
    ["E", "Q", "W", "Tab", "R", "T", "Y", "U", "I", "O", "P", "rechte eckige Klammer"],
    ["Fn / gehaltene Ebene 1", "A", "S", "D", "F", "G", "H", "J", "K", "L", "Semikolon", "Apostroph"],
    ["linke Shifttaste", "Z", "X", "C", "V", "B", "N", "M", "Komma", "Punkt", "Schrägstrich", "Pfeil nach oben"],
    ["linkes Ctrl", "linkes GUI", "linkes Alt", "Backslash", "Leertastenkontakt 1", "Leertastenkontakt 2 / KC_SPC2", "Leertastenkontakt 3 / KC_SPC3", "rechtes Alt", "Pfeil nach links", "Pfeil nach unten", "Pfeil nach rechts", "rechte Shifttaste"],
]
layout_path = BASE + "keyboard.json"
for number, source in enumerate((ROOT / layout_path).read_text(encoding="utf-8-sig").splitlines(), 1):
    if source.strip().startswith('{"matrix":'):
        entry = json.loads(source.strip().removesuffix(","))
        row, col = entry["matrix"]
        ANNOTATIONS[layout_path][number] = (
            f"Ordnet die Grundebenenposition „{POSITION_NAMES[row][col]}“ der Matrixzeile {row}, "
            f"Spalte {col} und der Layoutkoordinate x={entry['x']}, y={entry['y']} zu. "
            "Die Matrixkoordinate gelangt in das I²C-Ereignis; die Layoutkoordinate beschreibt dessen Darstellung im QMK-Layout."
        )

INTRO = """# STM32-Tastaturfirmware – jede Quellzeile erklärt

Dieses Kapitel erklärt die **separate Firmware auf dem KeebDeck Basic**, nicht den ESP-Tastaturdecoder aus Kapitel [03](03-tastatur-wlan-pferd.md). Der Quellumfang ist `keyboard/keebdeck_basic_i2c/` mit sieben Dateien und **362 Originalzeilen**. Jede Originalzeile erscheint in einer Tabellenzeile, einschließlich Leerzeilen, Kommentaren, Klammern, Make-Regeln und JSON. Der angegebene SHA-256-Wert identifiziert pro Datei den erklärten Stand vom 13. Dezember 2026.

Auf dem STM32 scannt QMK die 6 × 12 Tastenmatrix. Die Ergänzung kopiert ein eintreffendes Matrixereignis mit Zeile, Spalte und Druckzustand in einen I²C-FIFO. Parallel läuft die normale QMK-Keymap mit ihren USB-Tastencodes weiter. Der ESP liest dagegen **Matrixkoordinaten, keine QMK-Keycodes und keine fertigen Buchstaben**. Sein eigener Decoder in `src/chat_keyboard.cpp` muss daraus Text, Shift, Fn und Bedienaktionen machen.

## Zwei Programme und zwei Verarbeitungspfade

```mermaid
flowchart LR
    M[Physische Matrix 6 × 12] --> Q[QMK auf STM32F042]
    Q --> H[process_record_kb]
    H --> F[I²C-FIFO: 31 Ereignisse]
    F --> E[ESP-Polling und eigener Decoder]
    H --> U[process_record_user und QMK-Keymap]
    U --> P[USB-HID zum PC]
```

In `process_record_kb` wird der I²C-Auftrag **vor** `process_record_user` erzeugt. Deshalb verhindert der USB-Filter für drei Space-Kontakte keine I²C-Matrixereignisse. USB und ESP müssen die Kontakte jeweils selbst zu einer logischen Leertaste zusammenführen. Ein `return false` aus dem Userhook betrifft die weitere QMK-Verarbeitung, nicht die schon gespeicherte I²C-Kopie.

Dasselbe gilt für Fn: Die USB-Keymap enthält unter anderem Delete, F7 bis F12 und Home/Page-Up/Page-Down/End. Auf I²C werden weiterhin ihre Positionen übertragen. Der aktuelle ESP-Decoder bildet nur die dort ausdrücklich behandelten Kombinationen nach. Eine Änderung nur an der QMK-Keymap ändert darum nicht automatisch LuBos Texteingabe.

## Das vollständige I²C-Protokoll

Der STM32 ist Slave an der **7-Bit-Adresse 0x1F**. SCL liegt auf PB6 und SDA auf PB7. Der Master schreibt zuerst ein Byte als Registerzeiger und liest danach Daten. Der Zeiger bleibt über STOP erhalten und zählt beim Mehrbytelesen nicht automatisch weiter.

| Register | Lesen bewirkt |
| --- | --- |
| `0x00` | Liefert immer die feste Kennung `0x6B`. |
| `0x01` | Liefert die Zahl wartender Ereignisse, null bis 31; entfernt noch kein Ereignis. |
| `0x02` | Entfernt und liefert pro Byte das nächste Ereignis; leer liefert null. |
| andere | Liefert `0xFF`. |

Die Ereignisbits bedeuten `gedrückt = (b & 0x80) != 0`, `Zeile = (b >> 4) & 7`, `Spalte = b & 15`. Das reale Basic verwendet Zeilen null bis fünf und Spalten null bis elf. Das Protokoll hat keine gesonderten Felder für Zeichen oder Modifikatoren.

**Null ist ein gültiges Ereignis.** Escape liegt auf Matrixposition (0,0): Drücken ergibt `0x80`, Loslassen `0x00`. Ein Host muss COUNT lesen und genau diese Anzahl POP-Bytes auswerten. Er darf null weder überspringen noch als Ende erkennen. Während er liest, können neue Ereignisse dazukommen; sie werden bei der nächsten COUNT-Abfrage berücksichtigt.

Das Protokoll besitzt trotz derselben Adresse keine BBQ10-Kompatibilität. Eine fremde Bibliothek kann andere Register erwarten. Der hier passende Hostablauf ist direkt in [chat_keyboard.cpp:193](../../src/chat_keyboard.cpp#L193) umgesetzt.

## Was der Ringpuffer leistet und wo er Daten verliert

Das Array besitzt 32 Positionen. `head == tail` steht für leer; für voll muss eine Position frei bleiben. Daher passen **31 Ereignisse**, nicht 32. Ein Tastendruck samt Loslassen benötigt gewöhnlich zwei Ereignisse; mehrere Kontakte oder gleichzeitige Tasten benötigen entsprechend mehr.

Wenn `next == tail` ist, verwirft `kbd_i2c_push_event` das **neu eintreffende** Ereignis. Ältere Reihenfolge und Daten bleiben erhalten, aber es gibt keinen Überlaufzähler, Statusbit, Fehlerregister oder Rückgabewert. Der Host kann diesen Verlust nicht zuverlässig erkennen. Geht ein Loslassereignis verloren, kann sein lokaler Shift-/Fn-/Held-Zustand falsch bleiben oder eine Wiederholung weiterlaufen. Der unabhängige ESP-Tastaturtask mit regelmäßiger Abfrage senkt dieses Risiko, kann es aber prinzipiell nicht ausschließen.

Die spätere 128-Ereignisqueue des ESP ist ein **anderer** Puffer. Deren definierter Escape-Abbruch bei Überlauf repariert keinen schon zuvor unbemerkt übergelaufenen STM32-FIFO. Für robustere Wiederherstellung wären eine Protokollerweiterung mit Überlaufstatus und/oder eine aktuelle Matrixzustandsabfrage konkrete Ansatzpunkte.

## Belastbare Stärken

| Stärke | Wirkung und Fundstelle |
| --- | --- |
| Kleine Ergänzung bestehender QMK-Hooks | Board- und Userhooks bleiben aufgerufen; I²C wird als zusätzlicher Pfad eingebaut; [keebdeck_basic_i2c.c:12](../../keyboard/keebdeck_basic_i2c/keebdeck_basic_i2c.c#L12), [17](../../keyboard/keebdeck_basic_i2c/keebdeck_basic_i2c.c#L17), [22](../../keyboard/keebdeck_basic_i2c/keebdeck_basic_i2c.c#L22). |
| Keine Speicherallokation im Ereignispfad | FIFO und Indizes sind statisch; push/pop brauchen keine Heapblöcke; [i2c_slave_kbd.c:42](../../keyboard/keebdeck_basic_i2c/i2c_slave_kbd.c#L42). |
| FIFO-Übergabe ist koordiniert | Der Erzeuger schreibt das Byte vor head und verwendet einen Systemlock. Der Verbraucher arbeitet in der ISR; [i2c_slave_kbd.c:59](../../keyboard/keebdeck_basic_i2c/i2c_slave_kbd.c#L59). |
| Protokoll berücksichtigt das Nullereignis ausdrücklich | Dokumentation und ESP-COUNT-Lesen behandeln Escape-Release als gültige Daten; [i2c_slave_kbd.c:20](../../keyboard/keebdeck_basic_i2c/i2c_slave_kbd.c#L20). |
| Kein Konflikt mit erster Matrixspalte | Der frühere Interruptausgang ist auf Basic absichtlich wirkungslos; PB6/PB7 dienen I²C, PA13 bleibt Matrix; [i2c_slave_kbd.c:53](../../keyboard/keebdeck_basic_i2c/i2c_slave_kbd.c#L53), [126](../../keyboard/keebdeck_basic_i2c/i2c_slave_kbd.c#L126). |
| USB-Space wird separat zusammengeführt | Nur erster Druck und letztes Loslassen erzeugen einen logischen USB-Spacezustand; [keymap.c:30](../../keyboard/keebdeck_basic_i2c/keymaps/default/keymap.c#L30). |
| Native Tests greifen den echten Handler an | [i2c_fifo_test.c](../../keyboard/tests/i2c_fifo_test.c) nutzt die echten Slave- und Boardquellen mit Registerstubs, einschließlich 72 Positionen, Überlauf, Ringumlauf, STOP, NACK, Nullereignis und Userhookweitergabe. Das ist prüfbare Logik, keine bloß nachgebaute Musterimplementierung. |

## Schwächen, Annahmen und offene Verbesserungen

| Grenze | Folge und möglicher nächster Schritt |
| --- | --- |
| Unbemerkter FIFO-Überlauf | Verlust des neuesten Ereignisses ohne Hostwarnung; [i2c_slave_kbd.c:63](../../keyboard/keebdeck_basic_i2c/i2c_slave_kbd.c#L63). Ein neues Statusregister oder ein lesbarer Überlaufzähler mit definierter Rücksetzregel würde Verlust erkennbar machen. |
| Keine vollständige Zustandsabfrage | Das Protokoll liefert Änderungen, aber keinen aktuellen Matrixsnapshot. Ein verlorener Release lässt sich dadurch nicht sicher rekonstruieren; Registerauswahl in [i2c_slave_kbd.c:101](../../keyboard/keebdeck_basic_i2c/i2c_slave_kbd.c#L101). Eine Snapshot-Erweiterung müsste mit dem ESP gemeinsam definiert werden. |
| Feste Adresse und begrenztes Bitformat | Adresse 0x1F ist fest, Zeilen haben drei und Spalten vier Bits. `push_event` maskiert Werte, prüft aber nicht die reale Basic-Grenze 6 × 12; [i2c_slave_kbd.c:35](../../keyboard/keebdeck_basic_i2c/i2c_slave_kbd.c#L35), [60](../../keyboard/keebdeck_basic_i2c/i2c_slave_kbd.c#L60). Ein anderes Board braucht passende Grenzen und einen abgestimmten Host. |
| Hardware- und Coreannahmen | Fester TIMINGR-Wert, HSI-Kerntakt und ausgeschalteter HAL-I²C1-Treiber müssen zum vollständigen QMK-/ChibiOS-Build passen; [i2c_slave_kbd.c:9](../../keyboard/keebdeck_basic_i2c/i2c_slave_kbd.c#L9), [131](../../keyboard/keebdeck_basic_i2c/i2c_slave_kbd.c#L131). Ein anderer Takt erfordert eine neue Registerberechnung und Messung. |
| Nur ein Teil der Busfehler ist ausdrücklich behandelt | Die ISR behandelt ADDR, RXNE, TXIS, NACKF und STOPF. Separate Pfade für Busfehler, Arbitration-Loss oder Overrun sind hier nicht vorhanden; [i2c_slave_kbd.c:85](../../keyboard/keebdeck_basic_i2c/i2c_slave_kbd.c#L85). Ein definierter Fehler-/Recoverypfad wäre eine mögliche Erweiterung. |
| Polling ist Voraussetzung | Kein zusätzlicher Interruptausgang; ein langsamer oder angehaltener Host leert den kleinen FIFO nicht. Änderungen am Host müssen dessen unabhängige Abfrage erhalten; [i2c_slave_kbd.c:25](../../keyboard/keebdeck_basic_i2c/i2c_slave_kbd.c#L25). |
| USB-Keymap und ESP-Layout können auseinanderlaufen | Nur die Matrixpositionen werden übertragen. Neue QMK-Belegung oder Fn-Aktionen benötigen entsprechende Hostdecoderänderungen, wenn LuBo dasselbe Verhalten erhalten soll; [keebdeck_basic_i2c.c:23](../../keyboard/keebdeck_basic_i2c/keebdeck_basic_i2c.c#L23). |
| USB-Spacezähler vertraut gepaarten Ereignissen | `space_press_count--` hat keine Unterlaufprüfung und der Zähler kein explizites Resetprotokoll; [keymap.c:32](../../keyboard/keebdeck_basic_i2c/keymaps/default/keymap.c#L32), [44](../../keyboard/keebdeck_basic_i2c/keymaps/default/keymap.c#L44). Der normale QMK-Ablauf liefert gepaarte Ereignisse; künstliche/fehlerhafte Sequenzen sollten bei einer Erweiterung gesondert behandelt werden. |
| Tests simulieren Register und Hooks | Die nativen Tests beweisen keine Buspegel, Pull-up-Bestückung, echte Interruptlatenz oder vollständige QMK-/ChibiOS-Laufzeit. Außerdem ist der separate Space-Userhook nicht derselbe Gegenstand wie der getestete Slave-/Boardhook; Details stehen in [keyboard/tests/README.md](../../keyboard/tests/README.md). |

Die Quellkommentare nennen reale 100-/400-kHz-Abnahme und Betrieb ohne USB als Hardwareprüfungen. Dieser Dokumentationsauftrag führt keine neue solche Messung aus. Ein vorhandener Projektnachweis oder die Bestätigung funktionierender Eingabe ersetzt insbesondere keine neue 400-kHz-Grenzmessung.

## Weiterverwenden: konkrete Arbeitsabläufe

### Einen anderen I²C-Host anschließen

1. Implementiere denselben Slavezugriff mit siebenbittiger Adresse 0x1F und zuerst gesetztem Registerzeiger. Beachte die vorhandene 3,3-V-Pin-/Pull-up-Auslegung; die Pinbelegung steht im Quellkopf und in [keyboard/README.md](../../keyboard/README.md).
2. Prüfe ID 0x6B. Lies COUNT und behandle Werte über 31 oder einen fehlgeschlagenen Buszugriff als Fehler.
3. Lies exakt COUNT Bytes aus POP. Bei blockweisem Lesen bleibt der Registerzeiger auf POP, sodass jedes weitere Byte eine weitere Entnahme ist.
4. Verarbeite auch 0x00 und begrenze Zeile/Spalte auf 6 × 12, bevor du in Tabellen zugreifst. Merke gedrückte Modifikatoren und fasse die drei Spacepositionen zusammen.
5. Frage unabhängig von langsamen Displayoperationen ab. Setze lokale Heldzustände nach Kommunikationsabbruch zurück; ein erkannter Busabbruch ist von unbemerktem FIFO-Überlauf zu unterscheiden.

### Das Protokoll um einen Überlaufstatus erweitern

1. Vergib eine bisher freie Registernummer und definiere genau, ob das Lesen nur anzeigt oder auch quittiert. Ändere bestehende ID-/COUNT-/POP-Bedeutungen nicht stillschweigend.
2. Setze den Status im Vollzweig von `kbd_i2c_push_event`, ohne die älteren FIFO-Einträge umzuschreiben. Lege für einen Zähler eine Sättigungs- oder Umlaufregel fest.
3. Erweitere den Register-switch der ISR um die neue Antwort. Zugriff aus Erzeuger und ISR muss koordiniert bleiben; ein zusätzliches `volatile` allein ist kein vollständiger Synchronisationsplan.
4. Erweitere den ESP-Decoder um Statusprüfung und einen definierten Recoveryablauf. Nur lokale Heldzustände zu löschen zeigt dem Host noch nicht, welche Tasten weiterhin physisch gehalten werden; dafür wäre ein Snapshot oder eine bewusste Freigaberegel nötig.
5. Ergänze einen nativen Test, der 31 Einträge füllt, einen weiteren verwirft, den neuen Status liest, quittiert und anschließend wieder korrekt Ereignisse verarbeitet.

### Keymap, Hardware oder Build anpassen

Eine USB-Belegung wird in `keymaps/default/keymap.c` geändert. Ein neues ESP-Zeichen benötigt zusätzlich eine passende Änderung in dessen `kPlain`/`kShift` beziehungsweise `translate`. Behalte für dieselbe Platine die 6 × 12 Matrixzuordnung und das USB-Remap bei, solange sich die physische Verdrahtung nicht ändert. Eine andere Platine braucht eine eigene geprüfte Definition; eine Firmware für eine ähnlich benannte 6 × 11 Tastatur ist nicht automatisch passend.

Der STM32-Build erfolgt im vollständigen, auf den dokumentierten Stand festgelegten QMK-Quellbaum. Die Buildvorbereitung steht in [keyboard/README.md](../../keyboard/README.md); `rules.mk` bindet hier nur die Zusatzquelle ein. Das PlatformIO-Ziel des Hauptprojekts baut die ESP-Anwendung und ersetzt diesen QMK-Build nicht. Vorhandene Herkunfts- und Lizenzdateien bleiben Teil des weiterverwendeten Quellpakets; siehe [keyboard/LICENSE-GPL-2.0.txt](../../keyboard/LICENSE-GPL-2.0.txt).

Die vorhandene Logik lässt sich aus dem Projektordner mit `./keyboard/tests/run.ps1` gegen Registerstubs prüfen. Dafür werden die vorhandenen Visual Studio C++ Build Tools verwendet. Dieser Test öffnet und programmiert keine Geräte. Ein ARM/QMK-Build und ein realer Bustest prüfen andere Eigenschaften und dürfen nicht als durch diesen Hosttest erledigt gelten.

Die nachfolgenden Tabellen erläutern jede Originalzeile. Für diesen Auftrag werden nur Dokumentationsdateien erzeugt; es erfolgt kein Firmwareupload, kein Flashen und keine Änderung von STM32-Optionbytes.
"""


def escaped(value):
    return html.escape(value, quote=False).replace("|", "&#124;")


def build():
    document = [INTRO]
    order = [BASE + name for name in ["i2c_slave_kbd.h", "i2c_slave_kbd.c", "keebdeck_basic_i2c.c", "keymaps/default/keymap.c", "config.h", "rules.mk", "keyboard.json"]]
    report = {"chapter": OUT.relative_to(ROOT).as_posix(), "hashNormalization": "CRLF -> LF", "files": []}
    total = 0
    for path in order:
        raw = (ROOT / path).read_bytes()
        lines = raw.decode("utf-8-sig").splitlines()
        digest = hashlib.sha256(raw.replace(b'\r\n', b'\n')).hexdigest()
        annotations = ANNOTATIONS[path]
        headings = dict(SECTIONS[path])
        document += [f"\n## Datei: {path}\n", f"Quelle: [{path}](../../{path}) · **{len(lines)} Zeilen** · SHA-256 (LF-normalisiert): `{digest}`\n"]
        used = set()
        covered = []
        heading = ""
        for number, line in enumerate(lines, 1):
            if number in headings:
                heading = headings[number]
                document += [f"\n### {heading}\n", "| Zeile | Code | Erklärung |\n| --- | --- | --- |"]
            if not line.strip():
                code = "<em>Leerzeile</em>"
                explanation = f"Leerzeile: trennt die Codeabschnitte innerhalb von „{heading}“ ohne Laufzeitwirkung."
            else:
                if number not in annotations:
                    raise ValueError(f"FEHLENDE konkrete Zeilenerklärung: {path}:{number}: {line}")
                code = f"<code>{escaped(line)}</code>"
                explanation = annotations[number]
                used.add(number)
            document.append(f"| {number} | {code} | {explanation} |")
            covered.append(number)
        if used != set(annotations):
            raise ValueError(f"Unbenutzte Erklärung: {path}: {set(annotations) - used}")
        if covered != list(range(1, len(lines) + 1)):
            raise ValueError(f"Unvollständige Abdeckung: {path}")
        total += len(lines)
        report["files"].append({"path": path, "lines": len(lines), "covered": len(covered), "sha256": digest})
    if total != 362:
        raise ValueError(f"Geänderter Quellumfang: erwartet 362, erhalten {total}")
    report["totalLines"] = total
    document += [f"\n## Abdeckungsnachweis\n\nDieses Kapitel erklärt **{total} von {total} Originalzeilen** in sieben Dateien. Jede Quellzeile ist mit ihrer Originalnummer und unverändertem, HTML-maskiertem Code enthalten. Die Generierung bricht bei fehlender oder doppelt vergebener konkreter Erklärung ab. Generator: [_build/build_07.py](_build/build_07.py). Maschinenlesbare Quelldateiliste und SHA-256 (LF-normalisiert): [_build/07-coverage.json](_build/07-coverage.json).\n"]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(document) + "\n", encoding="utf-8")
    (OUT.parent / "_build/07-coverage.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"output": str(OUT), "files": len(order), "coveredLines": total, "bytes": OUT.stat().st_size}, ensure_ascii=False))


if __name__ == "__main__":
    build()
