"""Aktuelle UI-Referenz aus an Originalcode gebundenen redaktionellen Notizen."""
from pathlib import Path
import hashlib
import html
import json
import re

ROOT = Path(__file__).resolve().parents[3]
BUILD = Path(__file__).resolve().parent
OUT = ROOT / "docs/code-handbuch/01-programm-und-anzeige.md"
NOTES = json.loads((BUILD / "ui_refactor_notes.json").read_text(encoding="utf-8"))
FILES = ["platformio.ini", "src/main.cpp", "include/chat_editor.h", "src/chat_editor.cpp", "include/lubo_ui_state.h", "include/lubo_ui.h", "src/lubo_ui.cpp", "include/lubo_renderer.h", "src/lubo_renderer.cpp", "include/lubo_activity.h", "include/chat_poll_schedule.h", "include/lubo_display.h"]

INTRO = """# 01 – Programmeinstieg, Editor, Seitensteuerung und Renderer

[Zum Handbuch](README.md) · [Einführungstutorial](../TUTORIAL-LUBO-API.md)

Stand: 14. Dezember 2026. Die Oberfläche ist in **Editor**, **Seitensteuerung** und **Renderer** aufgeteilt. Der kleine Einstieg `src/main.cpp` verbindet die Dienste. Dieses Kapitel erklärt jede Zeile dieser aktiven Quellen, ihrer Schnittstellen, der Buildkonfiguration und der weiterhin verwendeten Ruhe-/Inbox-/Displayhilfen. Jede Tabellenzeile übernimmt den aktuellen Originalcode; SHA-256 bindet die Erklärung an diesen Dateistand.

## Wer welche Daten besitzt

| Bereich | Besitz und Aufgabe | Übergabe an andere Bereiche |
| --- | --- | --- |
| `chat_editor::Editor` | Text, Bytecursor und Kapazitätsgrenze; je eine unabhängige Instanz für Entwurf und Passwort. | Lesende Text-/Cursorabfragen und begrenzte Änderungsoperationen. Keine API-, Seiten- oder Displayentscheidung. |
| Controller `lubo_ui.cpp` | Genau ein `PageState`, Aktivitätstimer, Inbox-Lesestand, Dienstbeobachtung und Seiten-/Tastenentscheidungen. | Kurzlebiger `FrameState`: konstante Referenz auf die Seite und aktuelle Ruhe-/Ungelesenflags. |
| Renderer `lubo_renderer.cpp` | Display, 15000-Byte-Pferdepuffer, Blasenlayout, Scrollposition, Refreshhistorie und Wiederholungsfrist. | `DisplayResult{completed, horseFrameDrawn}`. Keine Inbox- oder Pferdequittung. |
| `main.cpp` | Arduino-Einstieg und Dienstreihenfolge. | Controlleraufrufe `begin`, `showInitialScreen`, `update`; keine Kopie des Seitenzustands. |

`FrameState` ist keine zweite fortlaufend synchronisierte Zustandsmaschine. Seine Seitenreferenz ist konstant, und die zwei bool-Werte beschreiben nur den aktuellen Zeichenauftrag. Der Controller bleibt der einzige verändernde Besitzer von `PageState`; der Renderer erhält keine schreibbare Editoransicht. Seine eigenen Layout- und Refreshdaten sind Darstellungszustand, keine zweite Kopie des Chatentwurfs.

```mermaid
flowchart LR
    M[main: Dienste aktualisieren] --> C[lubo_ui: Seitensteuerung]
    K[Tastaturqueue] --> C
    C --> E[Editor: Entwurf und Passwort]
    C -->|const PageState und Frameflags| R[Renderer: Layout und Display]
    R -->|DisplayResult| C
    C -->|nur bei completed| I[Inbox quittieren / Pferdeframe bestätigen]
```

## Start- und Erfolgsreihenfolge

`setup` startet Diagnose und Tastatur. `lubo_ui::begin` initialisiert danach Timer, Renderer und Pferdemodell. Erst anschließend laden `chat_api::begin` den lokalen Verlauf und `chat_wifi::begin` den Verbindungszustand. `showInitialScreen` setzt daraus die Inbox-Ausgangslage, synchronisiert Seite und Layout und zeichnet die erste Ansicht. Der Cache ist somit vor dem ersten Chatbild verfügbar.

`loop` ruft WLAN-`update`, API-`update` und Controller-`update` auf. Im Controller folgen Dienstsynchronisierung, Tasten, Ruhefrist, Pferdezeit und angeforderte Frames. Ein Enter leert den Editor nur nach `chat_api::send(...) == true`; ausstehendes Paket, Cursor und Versandbestätigung behalten ihre getrennten Bedeutungen.

`drawScreen` im Controller erfasst die eingehende Sequenz vor dem Transfer und ruft `lubo_renderer::draw` auf. Nur wenn `completed` wahr ist, bestätigt er den tatsächlich gezeichneten Pferdeframe beziehungsweise den wachen Chat. Bei zweimaligem BUSY-Fehler liefert der Renderer ein erfolgloses Ergebnis, verwaltet eine Drei-Sekunden-Frist und der Controller behält `redraw`. Das verhindert eine fälschliche Anzeigequittung und vorzeitig fortgesetzte Animation.

## Leseschlüssel und Lesereihenfolge

Lies zuerst den kurzen Einstieg, danach Editorvertrag und Controllerzustand. Folge einer Taste über `lubo_ui.cpp::handleKey`, `handleChatKey`, die Editoroperation und `chat_api::send`. Für die Anzeige geht es über `syncApi`, `updateChatLayout`, den Frameauftrag und den Renderer zurück zum Transferergebnis.

`const T &` ist ein lesender Verweis ohne umfangreiche Kopie. `String::length` und der Editorcursor zählen Bytes. `return` beendet die Funktion, `&&`/`||` verwenden Kurzschlussauswertung und `constexpr` kennzeichnet feste Werte. Reine Klammerzeilen werden mit ihrem Abschnitt erklärt; Leerzeilen trennen den Code ohne Laufzeitwirkung.
"""

AFTER = """
## Stärken der aktuellen Aufteilung

- **Kleine Verantwortungsgrenzen:** Der Editor kann ohne WLAN oder Display geprüft werden; der Controller entscheidet über Seiten, der Renderer über Pixel und Transfers.
- **Ein Seitenbesitzer:** `PageState` liegt im Controller. Entwurf und Passwort haben je einen eigenen Editor; die Frameübergabe erzeugt keine zweite bearbeitbare Kopie.
- **Angezeigte Wirklichkeit bleibt entscheidend:** Inbox und Pferdezeit werden ausschließlich im Controller und erst nach `DisplayResult.completed` quittiert. Der ursprüngliche E-Paper-Erfolgsvertrag bleibt erhalten.
- **Übernommene Robustheit:** Cache vor dem ersten Bild, Scrollanker, API-/Pferderevisionen, verbrauchte Wake-Taste, BUSY-Wiederholung und 800 Teststartkarotten bleiben Teil des Ablaufs.
- **Erhalt bei Allokationsfehler:** Der Editor baut den neuen Text separat auf und übernimmt ihn erst nach erfolgreichem Zusammensetzen.

## Grenzen und sinnvolle nächste Schritte

| Grenze | Konkrete Bedeutung | Weiterarbeit |
| --- | --- | --- |
| Byteeditor | Cursor und Backspace arbeiten mit Einzelbytes. Das passt zur vorhandenen ASCII-Tastatur, reicht nicht für beliebige UTF-8-Zeichen. | Zeicheneingabe, Editor und Renderer gemeinsam erweitern. |
| RAM-Entwürfe | Die Modultrennung macht Eingaben nicht dauerhaft. Ein Neustart verliert ungesendete Eingaben; angenommenes Pending bleibt separat im API-Modul gesichert. | Bei Bedarf eine verzögerte Entwurfssicherung ergänzen. |
| Synchroner Renderer | Der Transfer läuft weiterhin im UI-Task. UI und WLANzustandsauswertung warten; Tastatur- und API-Worker laufen weiter. | Unnötige Zwischenframes vermeiden; ein weiterer Renderertask wäre eine eigene Nebenläufigkeitsänderung. |
| Statische Einzelinstanzen | Controller und Renderer besitzen weiterhin jeweils einen statischen Gerätezustand. | Erst bei Bedarf mehrere Instanzen und deren Besitzgrenzen entwerfen. |
| Ungeprüfter Tastaturstart | `setup` wertet `chat_keyboard::begin()` weiterhin nicht aus. | Sichtbaren Eingabefehler anbieten. |
| Geringe Fehlerrückmeldung bei Editorallokation | `insert` meldet false und erhält den alten Text. Der Controller zeigt dafür keine eigene Speichermeldung. | Allokationsfehler von voller Nachricht unterscheiden. |
| Feste Pixel und Schrift | Displaymaße, Blasenbreiten und Fontmessung bleiben im Renderer festgelegt. | Eine gemeinsame Layoutkonfiguration vor einem Display-/Fontwechsel einführen. |
| Layout erkennt Metadatenänderungen | Nachträgliche Textänderung unter derselben Kennung benötigt ein zusätzliches Änderungssignal. | Textrevision oder Textvergleich ergänzen, bevor Editiernachrichten implementiert werden. |
| Begrenzter Verlauf | Scrollen lädt keine älteren Einträge vom Server nach. | Rückwärtsabruf und eigenes UI-Lademodell ergänzen. |

## Konkrete Erweiterungen

**Lernspiel auf F1:** Lege dessen Modell getrennt von Darstellung an und nimm seine Quelle in `build_src_filter` auf. Ergänze Eingabe und Seitenübergänge in `lubo_ui.cpp::handleKey`, laufende Zeitlogik in `lubo_ui::update` und die Zeichenfunktion in `lubo_renderer.cpp::drawFrame`. Escape und Ruhemodus sollen das Modell passend schließen oder pausieren. Die Belohnung über `horse_game::awardCarrots` benötigt ein eindeutig nur einmal verarbeitetes Erfolgskriterium.

**Editorverhalten ändern:** Passe `chat_editor::Editor` und dessen Tests an. Die Controllerentscheidung, wann eine Sendung angenommen ist und wann ein Passwort verworfen werden darf, bleibt außerhalb des Editors. Ein Cursortest behauptet daher keine erfolgreiche Netzwerksendung.

**Schrift oder Blasengröße ändern:** Ändere im Renderer `characterWidth`, `chatText` und die Layoutkonstanten gemeinsam. Prüfe lange Wörter, Leerzeilen, 4096-Byte-Empfangstexte, Cursor am Textende und eine alte Scrollposition. Der Controller sollte dazu keine Pixelberechnung benötigen.

**Ruhefrist ändern:** `SleepTimer::kTimeoutMs` bleibt die Inaktivitätsfrist; `PollSchedule` besitzt davon getrennt die API-Intervalle. Bewahre die Regel, dass die erste Wake-Taste samt Wiederholungen keine Chat- oder Spielaktion auslöst.

**Späteren Startvorrat ändern:** `kHorseStartingCarrots` liegt jetzt in `lubo_ui.cpp`. Für die Testphase bleibt der Wert **800**. Eine spätere Änderung auf fünf betrifft nur neu angelegte Wallets und setzt vorhandene Vorräte nicht zurück.

## Prüfung und weiterhin offene Produktarbeit

Die [Editor-Hosttests](../../tests/editor-host/README.md) prüfen Einfügen, Cursorgrenzen, Löschen, unabhängige Chat-/Passwortinstanzen und 64-/512-Byte-Grenzen. Die [Controllerintegration](../../tests/ui-controller-host/README.md) verwendet die echte Seitensteuerung mit Dienst- und Rendererstubs für die Eingabe- und Anzeigeerfolgsgrenzen. Hosttests belegen keine echte Panelübertragung oder Routerverbindung. Der Firmwarebuild prüft zusätzlich die reale Zusammenstellung der Module; ein Upload ist dafür nicht nötig.

Der lokale Standardtestbefehl steht im [Handbuchüberblick](README.md). Dieser Generator prüft Originalcode, Zeilenabdeckung und die redaktionelle Zuordnung. Er startet keine Firmwaretests und führt keinen Upload aus. Aktuelle ausgeführte Prüfungen gehören in den jeweiligen Änderungsnachweis, nicht rückwirkend in alte Hardwareberichte.

F1–F5 bleiben Produktplatzhalter. Lernaufgaben, Erfolgskriterien und gegen Wiederholung geschützte Belohnungen fehlen weiterhin. Die Trennung in Editor, Seitensteuerung und Renderer ist umgesetzt und gehört nicht mehr zur offenen Arbeit. Weitere mögliche Aufgaben sind persistente Entwürfe, Unicode-Eingabe und bessere sichtbare Start-/Speicherfehler.
"""


def structural(code, context):
    value = code.strip()
    if not value:
        return "Leerzeile zur Trennung benachbarter Anweisungen; keine Laufzeitwirkung."
    if value == "{":
        return f"Öffnet den angekündigten Block in „{context}“; die Schlussklammer beendet dessen Gültigkeitsbereich."
    if value in ("}", "};"):
        return f"Schließt den zugehörigen Block in „{context}“" + (" und beendet die Typdefinition." if value.endswith(";") else ".")
    if value == "else":
        return f"Beginnt in „{context}“ die Alternative zur unmittelbar vorherigen if-Bedingung."
    if value.startswith("//"):
        return "Quellkommentar: " + value[2:].strip() + " Der Kommentar selbst wird nicht ausgeführt."
    return None


def main():
    output = [INTRO]
    count = 0
    for path in FILES:
        raw = (ROOT / path).read_bytes()
        lines = raw.decode("utf-8-sig").splitlines()
        annotations = NOTES[path]
        digest = hashlib.sha256(raw.replace(b'\r\n', b'\n')).hexdigest()
        output += [f"\n## Datei: {path}\n", f"[Original öffnen](../../{path}) · {len(lines)} Zeilen · SHA-256 (LF-normalisiert): `{digest}`\n"]
        context = "Abhängigkeiten und Zustandsdefinitionen"
        output += [f"\n### {context}\n", "| Zeile | Code | Erklärung |\n| --- | --- | --- |"]
        used = set()
        for number, code in enumerate(lines, 1):
            signature = re.match(r"^\s*(?:(?:const\s+)?[\w:&<>]+\s+)+([\w:]+)\([^;]*", code)
            if signature and not code.strip().startswith(("if", "for", "while", "switch", "return", "const auto", "const bool", "const int", "const size")):
                context = signature[1]
                output += [f"\n### {context} (ab Originalzeile {number})\n", "| Zeile | Code | Erklärung |\n| --- | --- | --- |"]
            entry = annotations.get(str(number))
            if entry:
                if entry["code"] != code:
                    raise ValueError(f"Geänderte redaktionelle Zuordnung {path}:{number}: {entry['code']!r} != {code!r}")
                explanation = entry["explanation"]
                used.add(str(number))
            else:
                explanation = structural(code, context)
                if explanation is None:
                    raise ValueError(f"Fehlende konkrete Erklärung {path}:{number}: {code}")
            cell = html.escape(code, quote=False).replace("|", "&#124;")
            output.append(f"| {number} | <code>{cell}</code> | {explanation.replace('|', '&#124;')} |")
        if used != set(annotations):
            raise ValueError(f"Überzählige Anmerkungen {path}: {set(annotations) - used}")
        count += len(lines)
    output += [AFTER, f"\n## Abdeckungsnachweis\n\nDieses Kapitel erklärt **{count} Originalzeilen in {len(FILES)} Dateien**. Jede konkrete Erklärung ist an ihre tatsächliche Codezeile gebunden. Geänderte Logik ohne redaktionelle Aktualisierung bricht die Erzeugung ab. Die zentrale [Abdeckungsprüfung](ABDECKUNG.md) gleicht zusätzlich alle Kapitel mit den aktuellen Quellen ab.\n"]
    OUT.write_text("\n".join(output) + "\n", encoding="utf-8", newline="\n")
    print(f"{OUT.name}: {count} Originalzeilen in {len(FILES)} Dateien erklärt.")


if __name__ == "__main__":
    main()
