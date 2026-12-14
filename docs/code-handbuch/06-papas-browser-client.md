# Papas Browser-Client: jede Zeile erklärt

Die lokale Datei `chat-test/index.html` ist eine eigenständige Testoberfläche für denselben Chat wie LuBo. Sie enthält HTML für die Bedienung, CSS für die Gestaltung und ein JavaScript-Modul für Verschlüsselung, API-Anfragen und Verlauf. Es werden keine externen JavaScript-Bibliotheken geladen. Die Datei ist im Projekt von Git ausgeschlossen; dieses Kapitel erklärt den tatsächlich lokal vorhandenen Stand.

Papa verwendet seinen eigenen API-Token und denselben gemeinsamen Nachrichtenschlüssel wie der ESP. Der Token wird als Bearer-Header an die API geschickt. Der Nachrichtenschlüssel wird für AES-256-GCM ausschließlich im Client verwendet. In der dokumentierten Quelldatei stehen keine eingebetteten echten Tokens oder geheimen Nachrichtenschlüssel. Die Tabellen zeigen daher sämtliche Originalzeilen ohne Redigierung privater Werte.

Jede Originalzeile hat genau eine Tabellenzeile, einschließlich Leerzeilen und schließender Klammern. HTML-Quelltext wird escaped angezeigt, damit er im Handbuch nicht selbst als Formular ausgeführt wird. Der Quellhash verwendet SHA-256 (LF-normalisiert); vor der Berechnung werden CRLF-Zeilenenden zu LF, ohne die erklärten Codezeilen zu ändern.

Der wichtigste Ablauf ist: Zugangsformular absenden → URL, Token und Schlüssel prüfen → vorhandenen Chat über GET laden → erst danach Senden freigeben. Ein neuer Text wird verschlüsselt, als `pending` gemerkt und per POST gesendet. Der folgende GET lädt ihn wie jede andere Nachricht in den Verlauf. Eine POST-Antwort setzt den GET-Cursor nicht direkt weiter.

Für die Nebenläufigkeit wirken drei Mechanismen zusammen: `working` sperrt parallele Bedienaktionen, `pollTask` hält das Promise eines laufenden Hintergrundabrufs und `generation` kennzeichnet die aktuelle Sitzungsepoche. Der Identifier heißt im vorhandenen Code `generation`; er erfüllt die Aufgabe eines Session-Epoch-Zählers. Nach einem Zugangswandel darf ein Ergebnis aus einer älteren Generation keine neue Sitzung verändern.

## Datei: chat-test/index.html

Quelle: [chat-test/index.html](../../chat-test/index.html) · 678 Originalzeilen · SHA-256 (LF-normalisiert): `e59b70f5a6353a2c1c3d63795c896ae2c2f96ffbc5bd5cd7c07dd88c0a19342d`

### Dokument, Metadaten und Beginn des Stylesheets

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 1 | <code>&lt;!doctype html&gt;</code> | Aktiviert den HTML5-Standardmodus statt historischer Browser-Kompatibilitätsmodi. |
| 2 | <code>&lt;html lang=&quot;de&quot;&gt;</code> | Öffnet das HTML-Dokument und legt Deutsch als Sprache für Browser und Vorlesesoftware fest. |
| 3 | <code>  &lt;head&gt;</code> | Öffnet den Kopfbereich mit Metadaten, Seitentitel und CSS; dieser Bereich ist kein sichtbarer Chatinhalt. |
| 4 | <code>    &lt;meta charset=&quot;utf-8&quot; /&gt;</code> | Legt UTF-8 für Umlaute und Sonderzeichen der Seite fest. |
| 5 | <code>    &lt;meta name=&quot;viewport&quot; content=&quot;width=device-width, initial-scale=1&quot; /&gt;</code> | Passt die Darstellungsbreite an das Gerät an und verhindert eine künstlich breite Desktopansicht auf kleinen Bildschirmen. |
| 6 | <code>    &lt;title&gt;Lubo · Nachrichten testen&lt;/title&gt;</code> | Setzt den Titel des Browsertabs auf Lubo und den Testzweck. |
| 7 | <code>    &lt;style&gt;</code> | Beginnt das direkt eingebettete Stylesheet; für die Darstellung muss keine externe CSS-Datei geladen werden. |
### CSS: Grundschrift, Farben und Seitenlayout

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 8 | <code>:root {</code> | Beginnt die globalen Standardwerte am Dokumentwurzelelement. |
| 9 | <code>  font:</code> | Beginnt die mehrzeilige Schrift-Kurzschreibweise für Größe, Zeilenhöhe und Schriftfamilien. |
| 10 | <code>    16px / 1.5 system-ui,</code> | Wählt 16 Pixel Schriftgröße, Zeilenhöhe 1,5 und zunächst die Systemschrift. |
| 11 | <code>    -apple-system,</code> | Nennt die Apple-Systemschrift als nächste Schriftalternative. |
| 12 | <code>    BlinkMacSystemFont,</code> | Nennt BlinkMacSystemFont als weitere Systemschriftalternative. |
| 13 | <code>    &quot;Segoe UI&quot;,</code> | Nennt Segoe UI, falls vorherige Systemschriftoptionen nicht greifen. |
| 14 | <code>    sans-serif;</code> | Beendet die Schriftliste mit einer allgemeinen serifenlosen Ersatzschrift. |
| 15 | <code>  color: #182c35;</code> | Setzt die dunkelblaue Standardtextfarbe der Seite. |
| 16 | <code>  background: #f1f5f7;</code> | Setzt den sehr hellen Hintergrund außerhalb der weißen Karten. |
| 17 | <code>  accent-color: #007c72;</code> | Legt die grünliche Akzentfarbe für unterstützte native Formularelemente fest. |
| 18 | <code>}</code> | Schließt die globalen Wurzelstile. |
| 19 | <code>* {</code> | Öffnet eine Regel für jedes Element der Seite. |
| 20 | <code>  box-sizing: border-box;</code> | Rechnet bei Breiten und Höhen Rahmen und Innenabstand mit ein; Eingaben laufen so nicht durch zusätzliches Padding aus ihrer Spalte. |
| 21 | <code>}</code> | Schließt die allgemeine Boxgrößenregel. |
| 22 | <code>body {</code> | Beginnt die Formatierung des Dokumentkörpers. |
| 23 | <code>  margin: 0;</code> | Entfernt den standardmäßigen Außenabstand des Browsers. |
| 24 | <code>}</code> | Schließt die body-Regel. |
| 25 | <code>main {</code> | Beginnt das Layout des zentralen Hauptinhalts. |
| 26 | <code>  width: min(100% - 32px, 760px);</code> | Begrenzt die Inhaltsbreite auf 760 Pixel und lässt auf kleinen Fenstern insgesamt 32 Pixel seitlichen Platz. |
| 27 | <code>  margin: 44px auto;</code> | Zentriert main horizontal und gibt oben und unten 44 Pixel Außenabstand. |
| 28 | <code>}</code> | Schließt die main-Regel. |
| 29 | <code>header {</code> | Beginnt die Regel für den Einleitungskopf. |
| 30 | <code>  margin-bottom: 28px;</code> | Trennt den Kopf mit 28 Pixeln vom ersten Kartenbereich. |
| 31 | <code>}</code> | Schließt die header-Regel. |
### CSS: Marke, Überschriften und sekundäre Texte

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 32 | <code>.brand {</code> | Beginnt die Formatierung des Markennamens Lubo. |
| 33 | <code>  font-size: 1.25rem;</code> | Vergrößert die Marke auf das 1,25-Fache der Grundschriftgröße. |
| 34 | <code>  font-weight: 800;</code> | Setzt die Marke besonders fett. |
| 35 | <code>  color: #007c72;</code> | Färbt die Marke im grünen Seitenakzent. |
| 36 | <code>  letter-spacing: -0.04em;</code> | Rückt die Markenbuchstaben etwas enger zusammen. |
| 37 | <code>}</code> | Schließt die Markenregel. |
| 38 | <code>h1 {</code> | Beginnt die Formatierung der Hauptüberschrift. |
| 39 | <code>  margin: 10px 0 6px;</code> | Setzt zehn Pixel Abstand davor und sechs Pixel danach. |
| 40 | <code>  font-size: clamp(1.65rem, 5vw, 2.3rem);</code> | Skaliert die Überschrift mit der Fensterbreite, hält sie aber zwischen 1,65 und 2,3 rem. |
| 41 | <code>  letter-spacing: -0.04em;</code> | Verringert auch den Buchstabenabstand der Hauptüberschrift. |
| 42 | <code>  line-height: 1.15;</code> | Verwendet eine engere Zeilenhöhe für mehrzeilige Überschriften. |
| 43 | <code>}</code> | Schließt die h1-Regel. |
| 44 | <code>header p,</code> | Beginnt eine gemeinsame Farbauswahl für den Einleitungsabsatz. |
| 45 | <code>.hint,</code> | Nimmt die erläuternden Hinweise in dieselbe Farbregel auf. |
| 46 | <code>footer {</code> | Nimmt die Fußzeile auf und öffnet die gemeinsame Deklaration. |
| 47 | <code>  color: #526672;</code> | Färbt diese sekundären Texte gedeckter als normalen Chattext. |
| 48 | <code>}</code> | Schließt die gemeinsame Regel für Einleitung, Hinweise und Fußzeile. |
| 49 | <code>header p {</code> | Beginnt die ergänzende Abstandregel des Einleitungsabsatzes. |
| 50 | <code>  margin: 0;</code> | Entfernt dessen Standardaußenabstand; die Überschrift steuert die Abstände. |
| 51 | <code>}</code> | Schließt die Regel des Einleitungsabsatzes. |
### CSS: Karten und Formularbeschriftungen

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 52 | <code>.card {</code> | Beginnt die gemeinsame Gestaltung der Einrichtungs- und Chatkarte. |
| 53 | <code>  background: white;</code> | Gibt beiden Karten einen weißen Hintergrund. |
| 54 | <code>  border: 1px solid #d9e3e8;</code> | Zeichnet einen dünnen hellen Rand um jede Karte. |
| 55 | <code>  border-radius: 16px;</code> | Rundet die Kartenecken mit 16 Pixeln Radius. |
| 56 | <code>  padding: 22px;</code> | Legt 22 Pixel Innenabstand zwischen Kartenrand und Inhalt fest. |
| 57 | <code>  margin-bottom: 18px;</code> | Trennt aufeinanderfolgende Karten um 18 Pixel. |
| 58 | <code>}</code> | Schließt die Kartenregel. |
| 59 | <code>summary {</code> | Beginnt die Formatierung des aufklappbaren Einrichtungs-Titels. |
| 60 | <code>  cursor: pointer;</code> | Zeigt beim Darüberfahren einen Handcursor als Hinweis auf die Klickfunktion. |
| 61 | <code>  font-weight: 650;</code> | Hebt den aufklappbaren Titel durch erhöhte Schriftstärke hervor. |
| 62 | <code>}</code> | Schließt die summary-Regel. |
| 63 | <code>#connection {</code> | Beginnt die Abstandregel des Formulars mit API-Zugangsdaten. |
| 64 | <code>  margin-top: 18px;</code> | Trennt das Formular um 18 Pixel von der Aufklappüberschrift. |
| 65 | <code>}</code> | Schließt die Regel des Zugangsformulars. |
| 66 | <code>label {</code> | Beginnt die gemeinsame Formatierung aller Formularbeschriftungen. |
| 67 | <code>  display: block;</code> | Stellt Beschriftungen in einer eigenen Zeile über dem jeweiligen Feld dar. |
| 68 | <code>  font-size: 0.9rem;</code> | Verkleinert die Beschriftung auf 0,9 rem. |
| 69 | <code>  font-weight: 600;</code> | Macht die Beschriftung etwas fetter als normalen Fließtext. |
| 70 | <code>  margin: 14px 0 6px;</code> | Schafft 14 Pixel davor und sechs Pixel zwischen Beschriftung und Eingabe. |
| 71 | <code>}</code> | Schließt die label-Regel. |
### CSS: Eingaben, Schaltflächen und Tastaturfokus

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 72 | <code>input,</code> | Beginnt die gemeinsame Schriftauswahl für einzeilige Eingaben. |
| 73 | <code>textarea,</code> | Nimmt mehrzeilige Texteingaben auf. |
| 74 | <code>button {</code> | Nimmt Schaltflächen auf und öffnet die gemeinsame Regel. |
| 75 | <code>  font: inherit;</code> | Lässt alle drei Arten die Seitenschrift statt unterschiedlicher Browser-Standardschriften verwenden. |
| 76 | <code>}</code> | Schließt die gemeinsame Formularschriftregel. |
| 77 | <code>input,</code> | Beginnt die gemeinsame Darstellung einzeiliger Eingaben. |
| 78 | <code>textarea {</code> | Nimmt das Nachrichtenfeld textarea in dieselbe Regel auf. |
| 79 | <code>  width: 100%;</code> | Lässt diese Felder die ganze verfügbare Breite ihres Containers nutzen. |
| 80 | <code>  padding: 11px 12px;</code> | Setzt elf Pixel vertikalen und zwölf Pixel horizontalen Innenabstand. |
| 81 | <code>  border: 1px solid #aebfc8;</code> | Gibt Eingabefeldern einen sichtbaren graublauen Rahmen. |
| 82 | <code>  border-radius: 8px;</code> | Rundet ihre Ecken mit acht Pixeln Radius. |
| 83 | <code>  color: inherit;</code> | Verwendet für Eingabetext dieselbe Textfarbe wie im umgebenden Inhalt. |
| 84 | <code>  background: #fff;</code> | Setzt den Feldhintergrund auf Weiß. |
| 85 | <code>}</code> | Schließt die gemeinsame Eingabefeldregel. |
| 86 | <code>textarea {</code> | Beginnt die besondere Formatierung des mehrzeiligen Nachrichtenfelds. |
| 87 | <code>  resize: vertical;</code> | Erlaubt manuelles Vergrößern in vertikaler Richtung, ohne das horizontale Layout zu verziehen. |
| 88 | <code>  min-height: 76px;</code> | Hält mindestens 76 Pixel Höhe für den Entwurf frei. |
| 89 | <code>}</code> | Schließt die textarea-Regel. |
| 90 | <code>button {</code> | Beginnt die Standardgestaltung aller Schaltflächen. |
| 91 | <code>  padding: 10px 15px;</code> | Gibt Schaltflächen zehn Pixel Innenabstand vertikal und fünfzehn Pixel horizontal. |
| 92 | <code>  border: 1px solid transparent;</code> | Reserviert einen ein Pixel breiten Rahmen zunächst unsichtbar; sekundäre Knöpfe erhalten später eine sichtbare Farbe. |
| 93 | <code>  border-radius: 8px;</code> | Rundet Schaltflächenecken um acht Pixel. |
| 94 | <code>  font-weight: 600;</code> | Hebt den Schaltflächentext mit Schriftstärke 600 hervor. |
| 95 | <code>  background: #007c72;</code> | Färbt primäre Schaltflächen im grünen Seitenakzent. |
| 96 | <code>  color: #fff;</code> | Setzt den Text darauf in Weiß. |
| 97 | <code>  cursor: pointer;</code> | Zeigt für benutzbare Schaltflächen einen Handcursor. |
| 98 | <code>}</code> | Schließt die Standard-Schaltflächenregel. |
| 99 | <code>input:focus-visible,</code> | Beginnt die gemeinsame Fokusmarkierung für einzeilige Eingaben. |
| 100 | <code>textarea:focus-visible,</code> | Nimmt das Nachrichtenfeld in diese Tastaturfokus-Regel auf. |
| 101 | <code>button:focus-visible,</code> | Nimmt Schaltflächen in dieselbe Fokusmarkierung auf. |
| 102 | <code>summary:focus-visible {</code> | Nimmt den aufklappbaren Titel auf und öffnet die gemeinsame Fokusregel. |
| 103 | <code>  outline: 3px solid #7ed4c8;</code> | Zeichnet einen drei Pixel breiten sichtbaren Fokusrahmen für die Tastaturbedienung. |
| 104 | <code>  outline-offset: 3px;</code> | Setzt den Fokusrahmen drei Pixel vom eigentlichen Elementrand ab. |
| 105 | <code>}</code> | Schließt die gemeinsame Fokusregel. |
| 106 | <code>button:hover {</code> | Beginnt den Hoverzustand normaler Schaltflächen. |
| 107 | <code>  background: #00675f;</code> | Verdunkelt deren Grün beim Darüberfahren. |
| 108 | <code>}</code> | Schließt die allgemeine Hoverregel. |
| 109 | <code>button.secondary {</code> | Beginnt die alternative Gestaltung sekundärer Schaltflächen wie Kopieren und Aktualisieren. |
| 110 | <code>  background: #f4f8f9;</code> | Gibt ihnen einen sehr hellen statt kräftig grünen Hintergrund. |
| 111 | <code>  color: #294852;</code> | Verwendet darauf dunklen Text. |
| 112 | <code>  border-color: #d6e1e6;</code> | Macht ihren zuvor transparent reservierten Rahmen hellgrau sichtbar. |
| 113 | <code>}</code> | Schließt die Gestaltung sekundärer Schaltflächen. |
| 114 | <code>button.secondary:hover {</code> | Beginnt deren eigenen Hoverzustand. |
| 115 | <code>  background: #e8f0f3;</code> | Verdunkelt den hellen Hintergrund sekundärer Schaltflächen etwas. |
| 116 | <code>}</code> | Schließt die sekundäre Hoverregel. |
| 117 | <code>button:disabled {</code> | Beginnt die Darstellung gesperrter Schaltflächen. |
| 118 | <code>  opacity: 0.5;</code> | Macht gesperrte Schaltflächen halbtransparent. |
| 119 | <code>  cursor: default;</code> | Ersetzt den Handcursor durch den normalen Cursor, um die Sperre sichtbar zu machen. |
| 120 | <code>}</code> | Schließt die disabled-Regel; das tatsächliche Sperren übernimmt das HTML-Attribut beziehungsweise JavaScript. |
### CSS: Aktionen, Chatkopf und leere Liste

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 121 | <code>.actions {</code> | Beginnt das Layout der Schaltflächengruppe im Einrichtungsformular. |
| 122 | <code>  display: flex;</code> | Ordnet die Schaltflächen mit Flexbox nebeneinander an. |
| 123 | <code>  gap: 8px;</code> | Lässt acht Pixel Abstand zwischen den Schaltflächen. |
| 124 | <code>  flex-wrap: wrap;</code> | Erlaubt einen Zeilenumbruch, wenn die Gruppe nicht in eine Zeile passt. |
| 125 | <code>  margin-top: 14px;</code> | Trennt die Gruppe um 14 Pixel vom vorherigen Eingabefeld. |
| 126 | <code>}</code> | Schließt die Regel der Aktionsgruppe. |
| 127 | <code>.hint {</code> | Beginnt die Formatierung erläuternder Hinweise. |
| 128 | <code>  font-size: 0.875rem;</code> | Verkleinert Hinweise auf 0,875 rem. |
| 129 | <code>  margin: 14px 0 0;</code> | Setzt nur oberhalb des Hinweises 14 Pixel Außenabstand. |
| 130 | <code>}</code> | Schließt die Hinweisregel. |
| 131 | <code>.chat-heading {</code> | Beginnt die Anordnung von Nachrichtenüberschrift und Aktualisieren-Schaltfläche. |
| 132 | <code>  display: flex;</code> | Stellt die beiden Elemente in eine Flexzeile. |
| 133 | <code>  align-items: center;</code> | Richtet sie vertikal mittig zueinander aus. |
| 134 | <code>  justify-content: space-between;</code> | Schiebt Überschrift und Schaltfläche an die beiden Seiten der Zeile. |
| 135 | <code>  gap: 12px;</code> | Erzwingt mindestens zwölf Pixel Abstand zwischen ihnen. |
| 136 | <code>}</code> | Schließt die Chatkopfregel. |
| 137 | <code>h2 {</code> | Beginnt die Formatierung der Nachrichtenüberschrift h2. |
| 138 | <code>  font-size: 1rem;</code> | Hält diese Überschrift auf normaler Grundschriftgröße. |
| 139 | <code>  margin: 0;</code> | Entfernt ihren Standardaußenabstand. |
| 140 | <code>}</code> | Schließt die h2-Regel. |
| 141 | <code>#messages {</code> | Beginnt das Layout der Nachrichtenliste. |
| 142 | <code>  display: flex;</code> | Verwendet Flexbox für die darin eingefügten Sprechblasen. |
| 143 | <code>  flex-direction: column;</code> | Ordnet die Nachrichten untereinander an. |
| 144 | <code>  gap: 14px;</code> | Trennt aufeinanderfolgende Nachrichten um 14 Pixel. |
| 145 | <code>  list-style: none;</code> | Entfernt die sichtbare Nummerierung der semantisch weiterhin geordneten Liste. |
| 146 | <code>  padding: 20px 0;</code> | Gibt der Liste oben und unten 20 Pixel Innenabstand. |
| 147 | <code>  margin: 0;</code> | Entfernt den Standardaußenabstand einer HTML-Liste. |
| 148 | <code>  min-height: 200px;</code> | Hält mindestens 200 Pixel Listenhöhe frei, auch bei leerem Chat. |
| 149 | <code>  max-height: 420px;</code> | Begrenzt die sichtbare Liste auf höchstens 420 Pixel Höhe. |
| 150 | <code>  overflow-y: auto;</code> | Aktiviert vertikales Scrollen, wenn mehr Nachrichten enthalten sind. |
| 151 | <code>}</code> | Schließt die Nachrichtenlistenregel. |
| 152 | <code>.empty {</code> | Beginnt die Gestaltung von Platzhaltern für einen leeren Chat. |
| 153 | <code>  margin: auto;</code> | Nutzt automatische Abstände zum Zentrieren des Platzhalters im Flexbereich. |
| 154 | <code>  color: #657985;</code> | Färbt den Platzhalter in einem zurückhaltenden Graublau. |
| 155 | <code>  text-align: center;</code> | Zentriert seinen Text horizontal. |
| 156 | <code>}</code> | Schließt die Leerzustandsregel. |
### CSS: Sprechblasen und Metadaten

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 157 | <code>.bubble {</code> | Beginnt die Standardgestaltung einer eingehenden Sprechblase. |
| 158 | <code>  align-self: flex-start;</code> | Richtet eine normale Blase links im Nachrichtenbereich aus. |
| 159 | <code>  max-width: 86%;</code> | Beschränkt ihre Breite auf 86 Prozent des Listenbereichs. |
| 160 | <code>  padding: 11px 14px;</code> | Gibt ihr elf Pixel vertikalen und vierzehn Pixel horizontalen Innenabstand. |
| 161 | <code>  border-radius: 12px 12px 12px 3px;</code> | Rundet drei Ecken stärker und die linke untere Ecke nur wenig, als angedeutete Sprechblasenrichtung. |
| 162 | <code>  background: #edf2f5;</code> | Wählt einen hellen graublauen Blasenhintergrund. |
| 163 | <code>  overflow-wrap: anywhere;</code> | Erlaubt Umbruch auch in langen Wörtern oder URLs, damit die Blase nicht horizontal überläuft. |
| 164 | <code>}</code> | Schließt die Standard-Sprechblasenregel. |
| 165 | <code>.bubble.papa {</code> | Beginnt die abweichende Darstellung von Nachrichten mit der Klasse papa. |
| 166 | <code>  align-self: flex-end;</code> | Richtet Papas Blasen rechts aus; die Logik ist fest auf diese Rolle bezogen. |
| 167 | <code>  background: #d9f1eb;</code> | Färbt Papas Blasen hellgrün. |
| 168 | <code>  border-radius: 12px 12px 3px 12px;</code> | Verlegt die kleine Ecke nach rechts unten, passend zur rechten Ausrichtung. |
| 169 | <code>}</code> | Schließt die Papa-Sprechblasenregel. |
| 170 | <code>.bubble p {</code> | Beginnt die Regel für den eigentlichen Text innerhalb jeder Blase. |
| 171 | <code>  white-space: pre-wrap;</code> | Erhält Zeilenumbrüche und Leerraum des Texts, lässt ihn aber weiterhin umbrechen. |
| 172 | <code>  margin: 0;</code> | Entfernt Standardabsätze um den Nachrichtentext. |
| 173 | <code>}</code> | Schließt die Regel des Blasentexts. |
| 174 | <code>.bubble small {</code> | Beginnt die Formatierung der Metadatenzeile unter dem Text. |
| 175 | <code>  display: block;</code> | Stellt Absender und Zeit in einer eigenen Zeile dar. |
| 176 | <code>  margin-top: 5px;</code> | Schafft fünf Pixel Abstand zum Nachrichtentext. |
| 177 | <code>  color: #526672;</code> | Färbt die Metadaten gedeckter als den Inhalt. |
| 178 | <code>  font-size: 0.8rem;</code> | Verkleinert sie auf 0,8 rem. |
| 179 | <code>}</code> | Schließt die Metadatenregel. |
### CSS: Entwurf, Status und zugängliche Beschriftung

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 180 | <code>#compose {</code> | Beginnt das Layout von Nachrichtenfeld und Senden-Schaltfläche. |
| 181 | <code>  display: flex;</code> | Ordnet beide mit Flexbox nebeneinander an. |
| 182 | <code>  align-items: flex-end;</code> | Richtet die Schaltfläche unten am mehrzeiligen Eingabefeld aus. |
| 183 | <code>  gap: 10px;</code> | Lässt zehn Pixel Abstand zwischen Textfeld und Schaltfläche. |
| 184 | <code>  border-top: 1px solid #e4ebee;</code> | Trennt den Eingabebereich durch eine dünne Linie vom Chatverlauf. |
| 185 | <code>  padding-top: 18px;</code> | Setzt oberhalb der Eingabeelemente 18 Pixel Innenabstand nach der Trennlinie. |
| 186 | <code>}</code> | Schließt das Eingabeformularlayout. |
| 187 | <code>#status {</code> | Beginnt die Gestaltung der Statuszeile unter den Karten. |
| 188 | <code>  min-height: 1.5em;</code> | Reserviert mindestens eine Textzeile Höhe, um Layoutsprünge zu verringern. |
| 189 | <code>  font-size: 0.9rem;</code> | Setzt den Status etwas kleiner als normalen Text. |
| 190 | <code>  color: #32645c;</code> | Färbt normale Statusmeldungen grünlich. |
| 191 | <code>}</code> | Schließt die normale Statusregel. |
| 192 | <code>#status.error {</code> | Beginnt die spezielle Gestaltung einer als Fehler markierten Statusmeldung. |
| 193 | <code>  color: #a32e35;</code> | Färbt Fehlerstatus rot; JavaScript schaltet dafür die Klasse error um. |
| 194 | <code>}</code> | Schließt die Fehlerstatusregel. |
| 195 | <code>footer {</code> | Beginnt die zusätzliche Größenregel der Fußzeile. |
| 196 | <code>  font-size: 0.875rem;</code> | Verkleinert deren Text auf 0,875 rem. |
| 197 | <code>}</code> | Schließt die Fußzeilenregel. |
| 198 | <code>.sr-only {</code> | Beginnt die Hilfsklasse für visuell versteckte, für Vorlesesoftware weiter vorhandene Beschriftungen. |
| 199 | <code>  position: absolute;</code> | Nimmt das Element aus dem normalen Layoutfluss. |
| 200 | <code>  width: 1px;</code> | Begrenzt seine Breite auf einen Pixel. |
| 201 | <code>  height: 1px;</code> | Begrenzt seine Höhe ebenfalls auf einen Pixel. |
| 202 | <code>  padding: 0;</code> | Entfernt Innenabstände, die den versteckten Bereich sonst vergrößern könnten. |
| 203 | <code>  overflow: hidden;</code> | Verbirgt Inhalt außerhalb der winzigen Box. |
| 204 | <code>  clip: rect(0, 0, 0, 0);</code> | Schneidet den sichtbaren Bereich vollständig zusammen; das Label bleibt semantisch im Dokument. |
| 205 | <code>  white-space: nowrap;</code> | Verhindert Zeilenumbrüche innerhalb dieses versteckten Labels. |
| 206 | <code>}</code> | Schließt die sr-only-Regel. |
### CSS: schmale Bildschirme und Ende des Kopfs

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 207 | <code>@media (max-width: 520px) {</code> | Öffnet Anpassungen für Fenster mit höchstens 520 Pixel Breite. |
| 208 | <code>  main {</code> | Beginnt die schmale Variante des Hauptinhalts. |
| 209 | <code>    margin-top: 24px;</code> | Verringert dessen oberen Abstand von 44 auf 24 Pixel. |
| 210 | <code>  }</code> | Schließt die schmale main-Regel. |
| 211 | <code>  .card {</code> | Beginnt die schmale Kartenvariante. |
| 212 | <code>    padding: 16px;</code> | Verringert den Karteninnenabstand von 22 auf 16 Pixel. |
| 213 | <code>  }</code> | Schließt die schmale Kartenregel. |
| 214 | <code>  .chat-heading {</code> | Beginnt die schmale Anordnung des Chatkopfs. |
| 215 | <code>    align-items: flex-start;</code> | Richtet die darin enthaltenen Elemente links statt vertikal mittig aus. |
| 216 | <code>    flex-direction: column;</code> | Stellt Überschrift und Aktualisieren-Schaltfläche untereinander. |
| 217 | <code>  }</code> | Schließt die schmale Chatkopfregel. |
| 218 | <code>  .chat-heading button {</code> | Beginnt die Anpassung der Aktualisieren-Schaltfläche im schmalen Chatkopf. |
| 219 | <code>    width: 100%;</code> | Lässt diese Schaltfläche die gesamte verfügbare Breite nutzen. |
| 220 | <code>  }</code> | Schließt die schmale Schaltflächenregel. |
| 221 | <code>}</code> | Schließt den gesamten Mediaquery für kleine Fenster. |
| 222 | — | Leerzeile; trennt Schritte im Abschnitt „CSS: schmale Bildschirme und Ende des Kopfs“ optisch und hat keine ausgeführte Logik. |
| 223 | <code>    &lt;/style&gt;</code> | Beendet das eingebettete Stylesheet. |
| 224 | <code>    </code> | Leerzeile; trennt Schritte im Abschnitt „CSS: schmale Bildschirme und Ende des Kopfs“ optisch und hat keine ausgeführte Logik. |
| 225 | <code>  &lt;/head&gt;</code> | Schließt den Metadatenkopf nach der Stildefinition. |
### HTML: sichtbare Einleitung und Zugang einrichten

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 226 | <code>  &lt;body&gt;</code> | Öffnet den sichtbaren Dokumentkörper. |
| 227 | <code>    &lt;main&gt;</code> | Öffnet den zentralen Hauptinhalt und damit den von CSS begrenzten Inhaltsbereich. |
| 228 | <code>      &lt;header&gt;</code> | Beginnt die Einleitung mit Marke, Überschrift und kurzer Funktionsbeschreibung. |
| 229 | <code>        &lt;span class=&quot;brand&quot;&gt;Lubo&lt;/span&gt;</code> | Zeigt den mit brand gestalteten Namen Lubo. |
| 230 | <code>        &lt;h1&gt;Ein kleiner Chat für euch.&lt;/h1&gt;</code> | Zeigt die sichtbare Hauptüberschrift der Testseite. |
| 231 | <code>        &lt;p&gt;Nachrichten senden, abrufen und die Verbindung testen.&lt;/p&gt;</code> | Erläutert knapp den Zweck: senden, abrufen und Verbindung testen. |
| 232 | <code>      &lt;/header&gt;</code> | Schließt den Einleitungskopf. |
| 233 | — | Leerzeile; trennt Schritte im Abschnitt „HTML: sichtbare Einleitung und Zugang einrichten“ optisch und hat keine ausgeführte Logik. |
| 234 | <code>      &lt;details class=&quot;card&quot; open&gt;</code> | Öffnet die zunächst aufgeklappte Einrichtungskarte; details erlaubt späteres Ein- und Ausklappen ohne eigenen Togglecode. |
| 235 | <code>        &lt;summary&gt;Zugang einrichten&lt;/summary&gt;</code> | Definiert den anklickbaren Titel dieser Einrichtungskarte. |
| 236 | <code>        &lt;form id=&quot;connection&quot;&gt;</code> | Beginnt das Verbindungsformular; JavaScript fängt dessen submit-Ereignis ab. |
| 237 | <code>          &lt;label for=&quot;api&quot;&gt;API-Adresse&lt;/label&gt;</code> | Verknüpft die Beschriftung API-Adresse über for mit dem Feld api. |
| 238 | <code>          &lt;input id=&quot;api&quot; type=&quot;url&quot; value=&quot;https://lubo-lake.vercel.app&quot; required /&gt;</code> | Erstellt ein Pflicht-URL-Feld mit öffentlicher Produktionsadresse als Vorgabe; hier steht kein Zugangstoken. |
| 239 | <code>          &lt;label for=&quot;token&quot;&gt;API-Token&lt;/label&gt;</code> | Beschriftet das geheime API-Tokenfeld über dessen ID. |
| 240 | <code>          &lt;input id=&quot;token&quot; type=&quot;password&quot; autocomplete=&quot;off&quot; spellcheck=&quot;false&quot; required placeholder=&quot;PAPA_API_TOKEN oder DEVICE_API_TOKEN&quot; /&gt;</code> | Erstellt das maskierte Pflicht-Tokenfeld, schaltet Autovervollständigung und Rechtschreibprüfung aus und nennt nur Platzhalternamen. |
| 241 | <code>          &lt;label for=&quot;key&quot;&gt;Gemeinsamer Nachrichtenschlüssel&lt;/label&gt;</code> | Beschriftet das Feld des gemeinsamen Nachrichtenschlüssels. |
| 242 | <code>          &lt;input id=&quot;key&quot; type=&quot;password&quot; autocomplete=&quot;off&quot; spellcheck=&quot;false&quot; required pattern=&quot;[a-fA-F0-9]{64}&quot; minlength=&quot;64&quot; maxlength=&quot;64&quot; placeholder=&quot;64 Hexzeichen · bleibt im Browser&quot; /&gt;</code> | Erstellt ein maskiertes Pflichtfeld für genau 64 Hexzeichen; HTML-Prüfung ergänzt die spätere JavaScript-Prüfung. |
| 243 | <code>          &lt;div class=&quot;actions&quot;&gt;</code> | Öffnet die flexibel umbrechende Schaltflächengruppe. |
| 244 | <code>            &lt;button id=&quot;generate&quot; type=&quot;button&quot; class=&quot;secondary&quot;&gt;Schlüssel erzeugen&lt;/button&gt;</code> | Erstellt einen normalen Button zur lokalen Schlüsselgenerierung; type button verhindert versehentliches Formularabsenden. |
| 245 | <code>            &lt;button id=&quot;copy&quot; type=&quot;button&quot; class=&quot;secondary&quot;&gt;Schlüssel kopieren&lt;/button&gt;</code> | Erstellt den Button zum Kopieren des eingetragenen Schlüssels. |
| 246 | <code>            &lt;button type=&quot;submit&quot;&gt;Verbinden und laden&lt;/button&gt;</code> | Erstellt den Submitbutton, der Verbinden und anfängliches Laden auslöst. |
| 247 | <code>          &lt;/div&gt;</code> | Schließt die Aktionsgruppe. |
| 248 | <code>          &lt;p class=&quot;hint&quot;&gt;Zum Testen von Papa und Luisa: zwei Tabs, unterschiedliche API-Tokens, derselbe Nachrichtenschlüssel. Bewahre den Schlüssel auf; nach dem Neuladen musst du ihn erneut eingeben.&lt;/p&gt;</code> | Erklärt den Zwei-Tab-Test und den gemeinsamen Schlüssel; weist auf dessen fehlende dauerhafte Speicherung nach Neuladen hin. |
| 249 | <code>        &lt;/form&gt;</code> | Schließt das Zugangsformular. |
| 250 | <code>      &lt;/details&gt;</code> | Schließt den aufklappbaren Einrichtungsbereich. |
| 251 | — | Leerzeile; trennt Schritte im Abschnitt „HTML: sichtbare Einleitung und Zugang einrichten“ optisch und hat keine ausgeführte Logik. |
### HTML: Nachrichtenliste, Entwurf und Status

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 252 | <code>      &lt;section class=&quot;card chat&quot; aria-label=&quot;Chatverlauf&quot;&gt;</code> | Öffnet die Chatkarte und gibt ihr für assistive Technik die Bezeichnung Chatverlauf. |
| 253 | <code>        &lt;div class=&quot;chat-heading&quot;&gt;</code> | Beginnt die gemeinsame Zeile für Nachrichtenüberschrift und Aktualisieren. |
| 254 | <code>          &lt;h2&gt;Nachrichten&lt;/h2&gt;</code> | Setzt die Bereichsüberschrift Nachrichten. |
| 255 | <code>          &lt;button id=&quot;refresh&quot; type=&quot;button&quot; class=&quot;secondary&quot; disabled&gt;Neue Nachrichten abrufen&lt;/button&gt;</code> | Erstellt den zunächst gesperrten manuellen Abrufbutton; er wird erst nach erfolgreicher Verbindung freigegeben. |
| 256 | <code>        &lt;/div&gt;</code> | Schließt den Chatkopf. |
| 257 | <code>        &lt;ol id=&quot;messages&quot; aria-label=&quot;Nachrichten&quot; aria-live=&quot;polite&quot;&gt;</code> | Öffnet die geordnete Nachrichtenliste; aria-live polite kündigt neue Inhalte ohne dringliche Unterbrechung an. |
| 258 | <code>          &lt;li class=&quot;empty&quot;&gt;Verbinde dich, um den Chat zu laden.&lt;/li&gt;</code> | Zeigt den anfänglichen Hinweis, dass zuerst eine Verbindung nötig ist. |
| 259 | <code>        &lt;/ol&gt;</code> | Schließt die zunächst nur mit Platzhalter gefüllte Nachrichtenliste. |
| 260 | <code>        &lt;form id=&quot;compose&quot;&gt;</code> | Öffnet das Formular für einen ausgehenden Text. |
| 261 | <code>          &lt;label for=&quot;message&quot; class=&quot;sr-only&quot;&gt;Deine Nachricht&lt;/label&gt;</code> | Gibt dem Textfeld eine für Vorlesesoftware erreichbare, visuell versteckte Beschriftung. |
| 262 | <code>          &lt;textarea id=&quot;message&quot; rows=&quot;2&quot; maxlength=&quot;4096&quot; placeholder=&quot;Schreib eine Nachricht …&quot; required disabled&gt;&lt;/textarea&gt;</code> | Erstellt ein zweizeiliges, zunächst gesperrtes Pflichtfeld; maxlength begrenzt die HTML-Eingabelänge, die spätere Kryptofunktion prüft zusätzlich UTF-8-Bytes. |
| 263 | <code>          &lt;button id=&quot;send&quot; type=&quot;submit&quot; disabled&gt;Senden&lt;/button&gt;</code> | Erstellt den zunächst gesperrten Submitbutton zum Senden. |
| 264 | <code>        &lt;/form&gt;</code> | Schließt das Nachrichtenformular. |
| 265 | <code>      &lt;/section&gt;</code> | Schließt die Chatkarte. |
| 266 | — | Leerzeile; trennt Schritte im Abschnitt „HTML: Nachrichtenliste, Entwurf und Status“ optisch und hat keine ausgeführte Logik. |
| 267 | <code>      &lt;p id=&quot;status&quot; role=&quot;status&quot; aria-live=&quot;polite&quot;&gt;Noch nicht verbunden.&lt;/p&gt;</code> | Erstellt die Statuszeile samt zugänglicher Liveankündigung und anfänglicher Meldung ohne Verbindung. |
| 268 | <code>      &lt;footer&gt;Nachrichten werden vor dem Senden im Browser verschlüsselt.&lt;/footer&gt;</code> | Zeigt den Hinweis auf clientseitige Verschlüsselung vor dem Senden. |
| 269 | <code>    &lt;/main&gt;</code> | Schließt den sichtbaren Hauptinhalt. |
| 270 | <code>    &lt;script type=&quot;module&quot;&gt;</code> | Startet JavaScript als Modul; seine Variablen werden dadurch nicht als normale globale Fenstereigenschaften angelegt. |
### JavaScript: UTF-8 und Base64

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 271 | <code>const encoder = new TextEncoder();</code> | Erzeugt den UTF-8-Encoder, der Text vor der AES-Verschlüsselung in Bytes umwandelt. |
| 272 | <code>const decoder = new TextDecoder(&#x27;utf-8&#x27;, { fatal: true });</code> | Erzeugt einen UTF-8-Decoder, der bei ungültigen Textbytes einen Fehler wirft, statt unbemerkt Ersatzzeichen einzusetzen. |
| 273 | — | Leerzeile; trennt Schritte im Abschnitt „JavaScript: UTF-8 und Base64“ optisch und hat keine ausgeführte Logik. |
| 274 | <code>function toBase64(bytes) {</code> | Definiert die Umwandlung eines kleinen Bytearrays in einen Base64-String. |
| 275 | <code>  return btoa(String.fromCharCode(...bytes));</code> | Macht aus den Bytewerten einen binären String und codiert ihn mit btoa; das ist Transportkodierung, keine Verschlüsselung. |
| 276 | <code>}</code> | Schließt die Base64-Ausgabefunktion. |
| 277 | — | Leerzeile; trennt Schritte im Abschnitt „JavaScript: UTF-8 und Base64“ optisch und hat keine ausgeführte Logik. |
| 278 | <code>function fromBase64(value) {</code> | Definiert die Gegenrichtung von Base64 zu Bytes. |
| 279 | <code>  return Uint8Array.from(atob(value), (character) =&gt; character.charCodeAt(0));</code> | Decodiert mit atob und überträgt jeden Zeichenwert in ein Uint8Array für Web Crypto. |
| 280 | <code>}</code> | Schließt die Base64-Eingabefunktion. |
| 281 | — | Leerzeile; trennt Schritte im Abschnitt „JavaScript: UTF-8 und Base64“ optisch und hat keine ausgeführte Logik. |
### generateKey() und importKey(): gemeinsamer Nachrichtenschlüssel

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 282 | <code>function generateKey() {</code> | Beginnt die lokale Erzeugung eines neuen gemeinsamen Nachrichtenschlüssels. |
| 283 | <code>  return Array.from(crypto.getRandomValues(new Uint8Array(32)), (byte) =&gt;</code> | Füllt 32 Bytes mit dem kryptografischen Browserzufall und beginnt deren Umwandlung in Hexzeichen. |
| 284 | <code>    byte.toString(16).padStart(2, &#x27;0&#x27;),</code> | Schreibt jedes Byte als zweistellige Hexzahl mit gegebenenfalls führender Null. |
| 285 | <code>  ).join(&#x27;&#x27;);</code> | Fügt die 32 Hexpaare ohne Trennzeichen zu 64 Hexzeichen zusammen. |
| 286 | <code>}</code> | Beendet generateKey; es sendet den Schlüssel nicht an den Server. |
| 287 | — | Leerzeile; trennt Schritte im Abschnitt „generateKey() und importKey(): gemeinsamer Nachrichtenschlüssel“ optisch und hat keine ausgeführte Logik. |
| 288 | <code>function importKey(hex) {</code> | Beginnt den Import eines eingetragenen Hexschlüssels in die Web-Crypto-Schlüsselverwaltung. |
| 289 | <code>  if (!/^[a-fA-F0-9]{64}$/.test(hex)) {</code> | Verlangt exakt 64 Hexzeichen ohne Leerraum innerhalb des Schlüssels. |
| 290 | <code>    throw new Error(</code> | Beginnt die Ausnahme für einen falsch formatierten Schlüssel. |
| 291 | <code>      &#x27;Der Nachrichtenschlüssel muss aus genau 64 Hexzeichen bestehen.&#x27;,</code> | Beschreibt die verlangte Länge und Hexdarstellung, ohne den eingetragenen Wert zu zeigen. |
| 292 | <code>    );</code> | Schließt den Fehlerkonstruktor für das Schlüsselformat. |
| 293 | <code>  }</code> | Schließt den ungültigen Schlüsselzweig. |
| 294 | <code>  const bytes = Uint8Array.from(hex.match(/../g), (pair) =&gt;</code> | Teilt den Hexstring in Zeichenpaare und beginnt daraus ein Bytearray zu bilden. |
| 295 | <code>    Number.parseInt(pair, 16),</code> | Wandelt jedes Hexpaar als Zahl zur Basis 16 in genau einen Bytewert um. |
| 296 | <code>  );</code> | Beendet die Konstruktion des 32-Byte-Schlüsselarrays. |
| 297 | <code>  return crypto.subtle.importKey(&#x27;raw&#x27;, bytes, &#x27;AES-GCM&#x27;, false, [</code> | Importiert rohe Bytes für AES-GCM; false macht das resultierende CryptoKey-Objekt nicht exportierbar und öffnet die erlaubten Verwendungen. |
| 298 | <code>    &#x27;encrypt&#x27;,</code> | Erlaubt diesem CryptoKey die Verschlüsselung. |
| 299 | <code>    &#x27;decrypt&#x27;,</code> | Erlaubt diesem CryptoKey auch die Entschlüsselung. |
| 300 | <code>  ]);</code> | Schließt den asynchronen Importaufruf und gibt dessen Promise zurück. |
| 301 | <code>}</code> | Beendet importKey; das ursprüngliche Hexfeld wird dadurch nicht automatisch gelöscht. |
| 302 | — | Leerzeile; trennt Schritte im Abschnitt „generateKey() und importKey(): gemeinsamer Nachrichtenschlüssel“ optisch und hat keine ausgeführte Logik. |
### encryptMessage(): Text zu API-Paket

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 303 | <code>async function encryptMessage(text, key) {</code> | Beginnt die asynchrone Erzeugung eines verschlüsselten API-Pakets für einen neuen Text. |
| 304 | <code>  const bytes = encoder.encode(text);</code> | Codiert den Nachrichtentext in UTF-8-Bytes; deren Anzahl kann von der Zeichenzahl abweichen. |
| 305 | <code>  if (bytes.length === 0 &#124;&#124; bytes.length &gt; 4096) {</code> | Verwirft einen leeren Byteinhalt oder mehr als 4096 Bytes. |
| 306 | <code>    throw new Error(&#x27;Die Nachricht ist leer oder zu lang.&#x27;);</code> | Wirft eine verständliche Längenmeldung, bevor Nonce und Paket erzeugt werden. |
| 307 | <code>  }</code> | Schließt die Textlängenprüfung. |
| 308 | <code>  const nonce = crypto.getRandomValues(new Uint8Array(12));</code> | Erzeugt eine neue zufällige 12-Byte-Nonce für diesen Verschlüsselungsvorgang. |
| 309 | <code>  const encrypted = new Uint8Array(</code> | Beginnt die Umwandlung des Web-Crypto-Ergebnisses in ein bequem adressierbares Bytearray. |
| 310 | <code>    await crypto.subtle.encrypt(</code> | Wartet auf AES-GCM-Verschlüsselung des Texts. |
| 311 | <code>      { name: &#x27;AES-GCM&#x27;, iv: nonce, tagLength: 128 },</code> | Legt AES-GCM, die Nonce als iv und einen 128-Bit-Tag fest; additionalData/AAD wird nicht übergeben. |
| 312 | <code>      key,</code> | Übergibt den zuvor importierten gemeinsamen CryptoKey. |
| 313 | <code>      bytes,</code> | Übergibt den als UTF-8 codierten Klartext. |
| 314 | <code>    ),</code> | Schließt den asynchronen Verschlüsselungsaufruf. |
| 315 | <code>  );</code> | Beendet die Bytearrayumwandlung; Web Crypto liefert Ciphertext mit anschließend angehängtem Tag. |
| 316 | <code>  return {</code> | Beginnt das exakt zur API passende verschlüsselte JSON-Paket. |
| 317 | <code>    encryptionVersion: 1,</code> | Setzt die aktuell unterstützte Verschlüsselungsversion 1. |
| 318 | <code>    clientMessageId: crypto.randomUUID(),</code> | Erzeugt die zufällige Client-Nachrichtenkennung für Duplikaterkennung bei Wiederholungen. |
| 319 | <code>    keyId: &#x27;shared-key-v1&#x27;,</code> | Setzt die öffentliche Schlüsselkennung shared-key-v1, nicht den geheimen AES-Schlüssel. |
| 320 | <code>    nonce: toBase64(nonce),</code> | Codiert die Nonce als Base64 für JSON. |
| 321 | <code>    ciphertext: toBase64(encrypted.subarray(0, -16)),</code> | Nimmt alle Ergebnisbytes außer den letzten 16 als Ciphertext und codiert sie in Base64. |
| 322 | <code>    tag: toBase64(encrypted.subarray(-16)),</code> | Nimmt die letzten 16 Ergebnisbytes als GCM-Tag und codiert sie gesondert. |
| 323 | <code>  };</code> | Schließt und liefert das sechs Felder umfassende Nachrichtenpaket. |
| 324 | <code>}</code> | Beendet encryptMessage; wiederholtes Aufrufen würde eine neue Kennung und Nonce erzeugen. |
| 325 | — | Leerzeile; trennt Schritte im Abschnitt „encryptMessage(): Text zu API-Paket“ optisch und hat keine ausgeführte Logik. |
### decryptMessage(): GCM prüfen und Text zurückgewinnen

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 326 | <code>async function decryptMessage(message, key) {</code> | Beginnt die asynchrone Entschlüsselung eines empfangenen Nachrichtenobjekts. |
| 327 | <code>  const nonce = fromBase64(message.nonce);</code> | Decodiert die empfangene Nonce aus Base64. |
| 328 | <code>  const ciphertext = fromBase64(message.ciphertext);</code> | Decodiert den empfangenen Ciphertext aus Base64. |
| 329 | <code>  const tag = fromBase64(message.tag);</code> | Decodiert den empfangenen GCM-Tag aus Base64. |
| 330 | <code>  if (</code> | Beginnt die Ablehnung eines nicht unterstützten Verschlüsselungsformats. |
| 331 | <code>    message.encryptionVersion !== 1 &#124;&#124;</code> | Erkennt eine von 1 abweichende Verschlüsselungsversion. |
| 332 | <code>    nonce.length !== 12 &#124;&#124;</code> | Erkennt eine Noncelänge ungleich zwölf Bytes. |
| 333 | <code>    tag.length !== 16</code> | Erkennt eine Taglänge ungleich sechzehn Bytes. |
| 334 | <code>  ) {</code> | Öffnet den gemeinsamen Fehlerzweig bei mindestens einer solchen Abweichung. |
| 335 | <code>    throw new Error(&#x27;Unbekanntes Nachrichtenformat.&#x27;);</code> | Meldet ein unbekanntes Nachrichtenformat, bevor Web Crypto aufgerufen wird. |
| 336 | <code>  }</code> | Schließt die Formatfehlerprüfung. |
| 337 | <code>  const encrypted = new Uint8Array(ciphertext.length + tag.length);</code> | Reserviert ein Bytearray, in das Ciphertext und Tag gemeinsam passen. |
| 338 | <code>  encrypted.set(ciphertext);</code> | Kopiert den Ciphertext an den Anfang des Arrays. |
| 339 | <code>  encrypted.set(tag, ciphertext.length);</code> | Hängt den Tag unmittelbar hinter den Ciphertext, wie Web Crypto es erwartet. |
| 340 | <code>  const plain = await crypto.subtle.decrypt(</code> | Wartet auf authentifizierte GCM-Entschlüsselung; ein unpassender Schlüssel oder Tag führt zu einer Ausnahme. |
| 341 | <code>    { name: &#x27;AES-GCM&#x27;, iv: nonce, tagLength: 128 },</code> | Verwendet dieselben Parameter wie beim Senden: AES-GCM, zwölf Noncebytes und 128-Bit-Tag ohne AAD. |
| 342 | <code>    key,</code> | Übergibt den gemeinsamen Schlüssel der erfassten Sitzung. |
| 343 | <code>    encrypted,</code> | Übergibt das zusammengesetzte Ciphertext-Tag-Array. |
| 344 | <code>  );</code> | Schließt den Entschlüsselungsaufruf. |
| 345 | <code>  return decoder.decode(plain);</code> | Decodiert den authentifizierten Klartext streng als UTF-8 und gibt den Text zurück. |
| 346 | <code>}</code> | Beendet decryptMessage; die öffentliche keyId wird in dieser Funktion nicht gesondert geprüft. |
| 347 | — | Leerzeile; trennt Schritte im Abschnitt „decryptMessage(): GCM prüfen und Text zurückgewinnen“ optisch und hat keine ausgeführte Logik. |
### DOM-Referenzen und flüchtiger Sitzungszustand

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 348 | <code>const apiInput = document.querySelector(&#x27;#api&#x27;);</code> | Merkt sich das DOM-Eingabefeld für die API-Adresse. |
| 349 | <code>const connection = document.querySelector(&#x27;#connection&#x27;);</code> | Merkt sich das Verbindungsformular zum Registrieren seiner Ereignisse. |
| 350 | <code>const tokenInput = document.querySelector(&#x27;#token&#x27;);</code> | Merkt sich das maskierte API-Tokenfeld. |
| 351 | <code>const keyInput = document.querySelector(&#x27;#key&#x27;);</code> | Merkt sich das maskierte Feld des gemeinsamen Nachrichtenschlüssels. |
| 352 | <code>const compose = document.querySelector(&#x27;#compose&#x27;);</code> | Merkt sich das Nachrichtenformular für den Sendefluss. |
| 353 | <code>const messageInput = document.querySelector(&#x27;#message&#x27;);</code> | Merkt sich das Textfeld des ausgehenden Entwurfs. |
| 354 | <code>const messages = document.querySelector(&#x27;#messages&#x27;);</code> | Merkt sich die Nachrichtenliste, in die später DOM-Knoten eingefügt werden. |
| 355 | <code>const status = document.querySelector(&#x27;#status&#x27;);</code> | Merkt sich die Statuszeile für inform. |
| 356 | <code>const refresh = document.querySelector(&#x27;#refresh&#x27;);</code> | Merkt sich den manuellen Aktualisieren-Button. |
| 357 | <code>const send = document.querySelector(&#x27;#send&#x27;);</code> | Merkt sich den Senden-Button zur Freigabe und Sperre. |
| 358 | <code>let key;</code> | Reserviert den importierten CryptoKey; vor einer Verbindung ist er undefiniert. |
| 359 | <code>let token = &#x27;&#x27;;</code> | Beginnt ohne aktiven API-Token im Sitzungsspeicher. |
| 360 | <code>let apiBase = &#x27;&#x27;;</code> | Beginnt ohne ausgewählte API-Basisadresse. |
| 361 | <code>let cursor = 0;</code> | Setzt den flüchtigen Empfangscursor auf null, sodass zunächst der ganze Serververlauf geladen werden kann. |
| 362 | <code>let connected = false;</code> | Kennzeichnet die Seite zunächst als nicht verbunden. |
| 363 | <code>let working = false;</code> | Hält fest, ob gerade eine manuell ausgelöste Aktion läuft; verhindert überlappende Bedienaktionen. |
| 364 | <code>let pending;</code> | Reserviert den noch unbestätigten Text samt exakt verschlüsseltem Paket für einen manuellen Retry. |
| 365 | <code>let generation = 0;</code> | Initialisiert die Sitzungsgeneration als Epoche; ein Zugangswandel macht ältere asynchrone Ergebnisse ungültig. |
| 366 | <code>let activeRequest;</code> | Reserviert den AbortController der derzeit laufenden Anfrage. |
| 367 | <code>let pollTimer;</code> | Reserviert die Kennung des nächsten geplanten Polltimers. |
| 368 | <code>let pollTask;</code> | Reserviert das Promise eines aktuell laufenden automatischen Abrufs. |
| 369 | <code>let refreshRequested = false;</code> | Merkt sich, ob während einer anderen Aktion ein möglichst baldiger weiterer Abruf angefordert wurde. |
| 370 | <code>let pollHadError = false;</code> | Merkt sich einen früheren Pollfehler, damit nach Erholung eine Wieder-verbunden-Meldung erscheint. |
| 371 | <code>const pollIntervalMs = 5000;</code> | Legt den normalen Abstand zwischen abgeschlossenen Abrufen und dem nächsten Timer auf fünf Sekunden fest. |
| 372 | <code>const shown = new Set();</code> | Erzeugt ein Set bereits angezeigter Server-IDs, damit erneut gelieferte Nachrichten keine zweite Blase erhalten. |
| 373 | — | Leerzeile; trennt Schritte im Abschnitt „DOM-Referenzen und flüchtiger Sitzungszustand“ optisch und hat keine ausgeführte Logik. |
### Sitzungsschnappschüsse und Generation als Epoche

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 374 | <code>class SessionChangedError extends Error {}</code> | Definiert eine eigene Ausnahme für Ergebnisse aus einer inzwischen abgelösten Sitzung. |
| 375 | — | Leerzeile; trennt Schritte im Abschnitt „Sitzungsschnappschüsse und Generation als Epoche“ optisch und hat keine ausgeführte Logik. |
| 376 | <code>function currentSession() {</code> | Beginnt das Erfassen eines konsistenten Sitzungsschnappschusses für eine asynchrone Operation. |
| 377 | <code>  return { generation, apiBase, token, key };</code> | Gibt Generation, API-Adresse, Token und Schlüssel der aktuellen Sitzung als eigenes Objekt zurück. |
| 378 | <code>}</code> | Beendet currentSession; spätere Änderungen an den globalen Variablen ändern diesen Schnappschuss nicht. |
| 379 | — | Leerzeile; trennt Schritte im Abschnitt „Sitzungsschnappschüsse und Generation als Epoche“ optisch und hat keine ausgeführte Logik. |
| 380 | <code>function assertCurrent(session) {</code> | Definiert die Prüfung, ob eine Operation noch zu den aktuellen Zugangsdaten gehört. |
| 381 | <code>  if (session.generation !== generation) throw new SessionChangedError();</code> | Wirft SessionChangedError, wenn die erfasste Generation nicht mehr der aktuellen Epoche entspricht. |
| 382 | <code>}</code> | Schließt assertCurrent. |
| 383 | — | Leerzeile; trennt Schritte im Abschnitt „Sitzungsschnappschüsse und Generation als Epoche“ optisch und hat keine ausgeführte Logik. |
### stopPolling() und schedulePoll(): genau einen Abruf planen

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 384 | <code>function stopPolling() {</code> | Beginnt das Stoppen eines noch geplanten automatischen Abrufs. |
| 385 | <code>  clearTimeout(pollTimer);</code> | Löscht den Timeout, falls eine gültige Timerkennung vorhanden ist. |
| 386 | <code>  pollTimer = undefined;</code> | Entfernt die gespeicherte Timerkennung; eine schon laufende Anfrage wird dadurch nicht abgebrochen. |
| 387 | <code>}</code> | Schließt stopPolling. |
| 388 | — | Leerzeile; trennt Schritte im Abschnitt „stopPolling() und schedulePoll(): genau einen Abruf planen“ optisch und hat keine ausgeführte Logik. |
| 389 | <code>function schedulePoll(delay = pollIntervalMs) {</code> | Beginnt die Planung eines einzelnen nächsten Abrufs; ohne Argument gelten fünf Sekunden. |
| 390 | <code>  stopPolling();</code> | Löscht zuerst den bisherigen Timer, damit sich keine mehreren Polltimer ansammeln. |
| 391 | <code>  if (connected &amp;&amp; !document.hidden)</code> | Plant nur bei aktiver Verbindung und sichtbarem Dokument einen neuen Abruf. |
| 392 | <code>    pollTimer = setTimeout(() =&gt; {</code> | Legt einen Timeout mit der angegebenen Verzögerung an. |
| 393 | <code>      pollTimer = undefined;</code> | Entfernt beim Ablauf die Timerkennung, weil dieser Timer dann verbraucht ist. |
| 394 | <code>      void refreshAutomatically();</code> | Startet den asynchronen Abruf ohne dessen Promise im Timercallback abzuwarten; dessen eigene Funktion behandelt Fehler. |
| 395 | <code>    }, delay);</code> | Schließt den Timeoutcallback und übergibt die gewünschte Verzögerung. |
| 396 | <code>}</code> | Beendet schedulePoll; es verwendet bewusst keinen starren setInterval-Takt. |
| 397 | — | Leerzeile; trennt Schritte im Abschnitt „stopPolling() und schedulePoll(): genau einen Abruf planen“ optisch und hat keine ausgeführte Logik. |
### disconnect() und inform(): Sitzung beenden, Status anzeigen

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 398 | <code>function disconnect() {</code> | Beginnt das Ungültigmachen einer aktiven oder gerade aufgebauten Sitzung. |
| 399 | <code>  ++generation;</code> | Erhöht die Generation; alle zuvor erfassten Sitzungsschnappschüsse sind ab jetzt veraltet. |
| 400 | <code>  connected = false;</code> | Markiert die Sitzung als nicht verbunden. |
| 401 | <code>  key = undefined;</code> | Entfernt die aktive CryptoKey-Referenz der Sitzung; das Formularfeld bleibt davon unabhängig bestehen. |
| 402 | <code>  token = &#x27;&#x27;;</code> | Leert die aktive Tokenvariable. |
| 403 | <code>  pending = undefined;</code> | Verwirft ein unbestätigtes Retrypaket dieser Sitzung. |
| 404 | <code>  refreshRequested = false;</code> | Löscht einen noch gemerkten sofortigen Abrufwunsch. |
| 405 | <code>  pollHadError = false;</code> | Setzt den Pollfehlermerker für die alte Sitzung zurück. |
| 406 | <code>  stopPolling();</code> | Stoppt deren nächsten geplanten Polltimer. |
| 407 | <code>  activeRequest?.abort();</code> | Bricht eine gerade laufende Fetchanfrage ab, falls ein Controller existiert. |
| 408 | <code>}</code> | Beendet disconnect; es löscht an dieser Stelle weder DOM-Verlauf noch den alten Cursor. |
| 409 | — | Leerzeile; trennt Schritte im Abschnitt „disconnect() und inform(): Sitzung beenden, Status anzeigen“ optisch und hat keine ausgeführte Logik. |
| 410 | <code>function inform(text, error = false) {</code> | Beginnt die gemeinsame Anzeige einer Statusmeldung mit optionaler Fehlermarkierung. |
| 411 | <code>  status.textContent = text;</code> | Setzt den Text über textContent; HTML in einer Meldung wird dadurch nicht als Markup ausgeführt. |
| 412 | <code>  status.classList.toggle(&#x27;error&#x27;, error);</code> | Aktiviert oder entfernt die rote error-Klasse entsprechend dem booleschen Argument. |
| 413 | <code>}</code> | Beendet inform. |
| 414 | — | Leerzeile; trennt Schritte im Abschnitt „disconnect() und inform(): Sitzung beenden, Status anzeigen“ optisch und hat keine ausgeführte Logik. |
### perform(): Bedienaktionen und Hintergrundabrufe serialisieren

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 415 | <code>async function perform(action) {</code> | Beginnt den gemeinsamen Ablaufrahmen für manuelle Aktionen wie Verbinden, Kopieren, Abrufen und Senden. |
| 416 | <code>  if (working) return;</code> | Ignoriert einen weiteren Aufruf, wenn schon eine manuelle Aktion läuft. |
| 417 | <code>  working = true;</code> | Sperrt ab jetzt zusätzliche manuelle Aktionen über den working-Merker. |
| 418 | <code>  stopPolling();</code> | Stoppt den nächsten Polltimer, bevor die manuelle Aktion arbeitet. |
| 419 | <code>  const controls = document.querySelectorAll(&#x27;input, textarea, button&#x27;);</code> | Sammelt alle Eingaben, Textfelder und Schaltflächen der Seite zum vorübergehenden Sperren. |
| 420 | <code>  for (const control of controls) control.disabled = true;</code> | Deaktiviert diese Bedienelemente, damit Zugang und Entwurf während der Operation nicht verändert werden. |
| 421 | <code>  try {</code> | Beginnt die gemeinsame Fehlerbehandlung der manuellen Aktion. |
| 422 | <code>    // Finish or cancel an automatic GET before starting another operation.</code> | Dokumentiert, dass ein bereits laufender automatischer GET zuerst beendet oder durch Sitzungswechsel abgebrochen sein muss. |
| 423 | <code>    await pollTask;</code> | Wartet auf pollTask; bei undefined geht es sofort weiter, bei einem laufenden Abruf erst nach dessen Abschluss. |
| 424 | <code>    await action();</code> | Führt danach die übergebene Aktion aus und wartet auf ihr Ergebnis; das serialisiert sie gegenüber dem Hintergrundabruf. |
| 425 | <code>  } catch (error) {</code> | Fängt die Fehler dieser Aktion ab. |
| 426 | <code>    if (error instanceof SessionChangedError) return;</code> | Unterdrückt eine normale Fehlermeldung für eine absichtlich ersetzte Sitzung; finally läuft trotzdem. |
| 427 | <code>    inform(</code> | Beginnt die Anzeige eines tatsächlichen Aktionsfehlers. |
| 428 | <code>      error.name === &#x27;TimeoutError&#x27;</code> | Prüft, ob der Fehler als TimeoutError gekennzeichnet ist. |
| 429 | <code>        ? &#x27;Die Anfrage dauert zu lange. Bitte erneut versuchen.&#x27;</code> | Wählt dann eine verständliche Meldung zur überschrittenen Wartezeit. |
| 430 | <code>        : error.message,</code> | Verwendet andernfalls die konkrete error.message der Aktion. |
| 431 | <code>      true,</code> | Markiert die Statusmeldung als Fehler. |
| 432 | <code>    );</code> | Schließt den Aufruf der Fehleranzeige. |
| 433 | <code>  } finally {</code> | Beginnt das abschließende Aufräumen, das nach Erfolg und Ausnahme ausgeführt wird. |
| 434 | <code>    working = false;</code> | Gibt den Merker für manuelle Aktionen wieder frei. |
| 435 | <code>    for (const control of controls) control.disabled = false;</code> | Aktiviert zunächst alle vorübergehend gesperrten Formularelemente. |
| 436 | <code>    refresh.disabled = send.disabled = messageInput.disabled = !connected;</code> | Sperrt anschließend Abrufbutton, Sendebutton und Nachrichteneingabe wieder, falls die Verbindung nicht erfolgreich aktiv ist. |
| 437 | <code>    const delay = refreshRequested ? 0 : pollIntervalMs;</code> | Wählt sofortigen nächsten Abruf, falls ein Abrufwunsch während der Aktion gemerkt wurde; sonst fünf Sekunden. |
| 438 | <code>    refreshRequested = false;</code> | Verbraucht den gemerkten Abrufwunsch. |
| 439 | <code>    schedulePoll(delay);</code> | Plant den nächsten Poll anhand dieser Verzögerung; schedulePoll prüft nochmals Verbindung und Sichtbarkeit. |
| 440 | <code>  }</code> | Schließt den Aufräumblock der manuellen Aktion. |
| 441 | <code>}</code> | Beendet perform. |
| 442 | — | Leerzeile; trennt Schritte im Abschnitt „perform(): Bedienaktionen und Hintergrundabrufe serialisieren“ optisch und hat keine ausgeführte Logik. |
### request(): Bearer-HTTP, JSON, Abbruch und Timeout

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 443 | <code>async function request(query = &#x27;&#x27;, packet, session = currentSession()) {</code> | Beginnt den gemeinsamen HTTP-Helfer; ohne Paket wird GET verwendet, und ohne Sitzungsargument wird die aktuelle Sitzung erfasst. |
| 444 | <code>  assertCurrent(session);</code> | Verhindert schon vor dem Netzwerkzugriff eine Anfrage mit veraltetem Sitzungsschnappschuss. |
| 445 | <code>  const controller = new AbortController();</code> | Erzeugt einen neuen Abbruchcontroller nur für diese Anfrage. |
| 446 | <code>  activeRequest = controller;</code> | Merkt den Controller, damit disconnect genau die laufende Anfrage abbrechen kann. |
| 447 | <code>  const timeout = setTimeout(</code> | Beginnt den Timeout, der auch lange Antwortkörperverarbeitung abbrechen kann, solange der Request aktiv ist. |
| 448 | <code>    () =&gt; controller.abort(new DOMException(&#x27;Die Anfrage dauert zu lange.&#x27;, &#x27;TimeoutError&#x27;)),</code> | Löst beim Ablauf einen Abbruch mit einer benannten TimeoutError-DOMException aus. |
| 449 | <code>    15000,</code> | Legt die maximale Wartezeit dieses Timers auf 15000 Millisekunden fest. |
| 450 | <code>  );</code> | Schließt die Timeoutanlage. |
| 451 | <code>  try {</code> | Öffnet den Fetchablauf mit garantiertem Aufräumen. |
| 452 | <code>    const response = await fetch(`${session.apiBase}/api/v1/messages${query}`, {</code> | Baut die URL aus dem Sitzungsschnappschuss und Querysuffix und wartet auf die HTTP-Antwort. |
| 453 | <code>      method: packet ? &#x27;POST&#x27; : &#x27;GET&#x27;,</code> | Wählt POST, falls ein Paket übergeben wurde, sonst GET. |
| 454 | <code>      headers: {</code> | Beginnt das Objekt der Anforderungsheader. |
| 455 | <code>        Authorization: `Bearer ${session.token}`,</code> | Sendet den API-Token der erfassten Sitzung als Bearer-Header. |
| 456 | <code>        ...(packet ? { &#x27;Content-Type&#x27;: &#x27;application/json&#x27; } : {}),</code> | Fügt nur beim POST den JSON-Inhaltstyp hinzu; Spread kopiert dann das Zusatzobjekt in die Header. |
| 457 | <code>      },</code> | Schließt das Headerobjekt. |
| 458 | <code>      ...(packet ? { body: JSON.stringify(packet) } : {}),</code> | Fügt nur bei vorhandenen Paketdaten den JSON-serialisierten Anfragerumpf hinzu. |
| 459 | <code>      cache: &#x27;no-store&#x27;,</code> | Fordert einen Zugriff ohne Nutzung beziehungsweise Speicherung einer normalen HTTP-Cacheantwort an. |
| 460 | <code>      credentials: &#x27;omit&#x27;,</code> | Sendet keine Cookies oder sonstigen Fetch-Anmeldedaten; der explizite Bearer-Header bleibt der Zugang. |
| 461 | <code>      signal: controller.signal,</code> | Verknüpft Fetch mit dem Controller für Timeout und Sitzungsabbruch. |
| 462 | <code>    });</code> | Schließt Fetchoptionen und wartet auf die Antwortheader. |
| 463 | <code>    assertCurrent(session);</code> | Prüft nach dem ersten await erneut, ob die Sitzung inzwischen ersetzt wurde. |
| 464 | <code>    let body;</code> | Reserviert das noch zu parsende JSON-Antwortobjekt. |
| 465 | <code>    try {</code> | Beginnt die gesonderte Behandlung einer nicht als JSON lesbaren Antwort. |
| 466 | <code>      body = await response.json();</code> | Liest und parst den HTTP-Antwortkörper vollständig als JSON. |
| 467 | <code>    } catch {</code> | Fängt einen ungültigen oder nicht parsebaren JSON-Antwortkörper ab. |
| 468 | <code>      assertCurrent(session);</code> | Prüft zuerst, ob der Parserfehler inzwischen nur aus einem absichtlichen Sitzungswechsel stammt. |
| 469 | <code>      throw new Error(</code> | Beginnt die verständliche Ausnahme für eine nicht lesbare JSON-Antwort. |
| 470 | <code>        `Die API antwortet nicht mit JSON (HTTP ${response.status}).`,</code> | Nennt den HTTP-Status zur Diagnose, ohne den nicht vertrauenswürdigen Antwortkörper als HTML auszugeben. |
| 471 | <code>      );</code> | Schließt den Fehlerkonstruktor der Nicht-JSON-Antwort. |
| 472 | <code>    }</code> | Schließt deren Parserfehlerzweig. |
| 473 | <code>    assertCurrent(session);</code> | Prüft nach dem zweiten await erneut die Generation, bevor Daten weiterverwendet werden. |
| 474 | <code>    if (!response.ok)</code> | Erkennt einen HTTP-Status außerhalb des erfolgreichen 2xx-Bereichs. |
| 475 | <code>      throw new Error(</code> | Beginnt dafür eine verständliche HTTP-Fehlerausnahme. |
| 476 | <code>        `${body.error?.message &#124;&#124; &#x27;Anfrage fehlgeschlagen.&#x27;} (HTTP ${response.status})`,</code> | Verwendet eine Serverfehlermeldung falls vorhanden, sonst einen Ersatztext, und ergänzt den Statuscode. |
| 477 | <code>      );</code> | Schließt den HTTP-Fehlerkonstruktor. |
| 478 | <code>    return body;</code> | Gibt bei Erfolg den geparsten JSON-Inhalt an load oder den Sendeablauf zurück. |
| 479 | <code>  } catch (error) {</code> | Fängt Netzwerk-, Abbruch-, Parser- und HTTP-Fehler im gemeinsamen Fehlerpfad ab. |
| 480 | <code>    assertCurrent(session);</code> | Übersetzt den Fehler in SessionChangedError, falls diese Anfrage währenddessen absichtlich abgelöst wurde. |
| 481 | <code>    throw error;</code> | Reicht den tatsächlichen Fehler einer weiterhin aktuellen Sitzung weiter. |
| 482 | <code>  } finally {</code> | Beginnt das in jedem Fall ausgeführte Request-Aufräumen. |
| 483 | <code>    clearTimeout(timeout);</code> | Löscht den 15-Sekunden-Timer nach Abschluss, damit er keinen späteren unnötigen Abbruch auslöst. |
| 484 | <code>    if (activeRequest === controller) activeRequest = undefined;</code> | Entfernt activeRequest nur dann, wenn dort noch derselbe Controller steht; überschreibt keinen neueren Requestcontroller. |
| 485 | <code>  }</code> | Schließt den Aufräumblock der HTTP-Anfrage. |
| 486 | <code>}</code> | Beendet request. |
| 487 | — | Leerzeile; trennt Schritte im Abschnitt „request(): Bearer-HTTP, JSON, Abbruch und Timeout“ optisch und hat keine ausgeführte Logik. |
### append(): entschlüsselte Nachrichten sicher in den DOM einfügen

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 488 | <code>async function append(message, session) {</code> | Beginnt das Entschlüsseln und Einfügen einer einzelnen empfangenen Nachricht in den DOM-Verlauf. |
| 489 | <code>  assertCurrent(session);</code> | Verhindert Verarbeitung eines Eintrags aus einer bereits veralteten Sitzung. |
| 490 | <code>  if (shown.has(message.id)) return;</code> | Überspringt eine Server-ID, für die in dieser Sitzung bereits eine Blase existiert. |
| 491 | <code>  let text;</code> | Reserviert den anzuzeigenden Text oder späteren Entschlüsselungs-Ersatzhinweis. |
| 492 | <code>  try {</code> | Beginnt das Abfangen eines nicht lesbaren verschlüsselten Inhalts. |
| 493 | <code>    text = await decryptMessage(message, session.key);</code> | Wartet auf Entschlüsselung mit dem Schlüssel des übergebenen Sitzungsschnappschusses. |
| 494 | <code>  } catch {</code> | Fängt falschen Schlüssel, falschen Tag, ungültiges Format oder ungültiges UTF-8 gemeinsam ab. |
| 495 | <code>    text =</code> | Beginnt die Zuweisung eines lesbaren Ersatztexts statt verschlüsselter Bytes. |
| 496 | <code>      &#x27;Diese Nachricht lässt sich mit diesem Schlüssel nicht entschlüsseln.&#x27;;</code> | Erklärt in der Blase, dass die Nachricht mit dem aktuellen Schlüssel nicht entschlüsselt werden kann. |
| 497 | <code>  }</code> | Schließt die Entschlüsselungsfehlerbehandlung. |
| 498 | <code>  assertCurrent(session);</code> | Prüft nach der asynchronen Entschlüsselung nochmals, ob noch dieselbe Sitzung aktiv ist. |
| 499 | <code>  const item = document.createElement(&#x27;li&#x27;);</code> | Erzeugt ein echtes li-Element; baut keine HTML-Zeichenfolge aus Nachrichtendaten. |
| 500 | <code>  item.className = message.senderId === &#x27;papa&#x27; ? &#x27;bubble papa&#x27; : &#x27;bubble&#x27;;</code> | Gibt Papa-Nachrichten die rechtsgerichtete papa-Klasse und allen anderen die normale linke Blasenklasse. |
| 501 | <code>  const content = document.createElement(&#x27;p&#x27;);</code> | Erzeugt ein eigenes p-Element für den Nachrichtentext. |
| 502 | <code>  content.textContent = text;</code> | Fügt den Inhalt mit textContent ein; eingeschleuste Tags oder Skripttext bleiben sichtbarer Text. |
| 503 | <code>  const meta = document.createElement(&#x27;small&#x27;);</code> | Erzeugt ein small-Element für Absender und Zeit. |
| 504 | <code>  meta.textContent = `${message.senderId === &#x27;papa&#x27; ? &#x27;Papa&#x27; : &#x27;Luisa&#x27;} · ${new Date(message.createdAt).toLocaleString(&#x27;de-DE&#x27;, { dateStyle: &#x27;short&#x27;, timeStyle: &#x27;short&#x27; })}`;</code> | Setzt eine feste Rollenbeschriftung und formatiert createdAt mit deutscher Datums-/Zeitdarstellung in der lokalen Browserzeitzone. |
| 505 | <code>  item.append(content, meta);</code> | Hängt Text und Metadaten als DOM-Kinder an die neue Listenblase. |
| 506 | <code>  messages.querySelector(&#x27;.empty&#x27;)?.remove();</code> | Entfernt einen vorhandenen Leerzustandshinweis, falls er noch in der Liste steht. |
| 507 | <code>  messages.append(item);</code> | Hängt die neue Blase an den sichtbaren Nachrichtenverlauf. |
| 508 | <code>  shown.add(message.id);</code> | Merkt die Server-ID erst nach der DOM-Aufnahme zur Vermeidung späterer Duplikate. |
| 509 | <code>}</code> | Beendet append. |
| 510 | — | Leerzeile; trennt Schritte im Abschnitt „append(): entschlüsselte Nachrichten sicher in den DOM einfügen“ optisch und hat keine ausgeführte Logik. |
### load(): Seiten und Cursor nacheinander verarbeiten

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 511 | <code>async function load(session = currentSession()) {</code> | Beginnt das Laden aller aktuell verfügbaren Seiten mit einem gemeinsamen Sitzungsschnappschuss. |
| 512 | <code>  assertCurrent(session);</code> | Prüft die Sitzung vor dem ersten Seitenabruf. |
| 513 | <code>  let count = 0;</code> | Beginnt den Zähler geladener Nachrichten dieses load-Aufrufs bei null. |
| 514 | <code>  let more;</code> | Reserviert das Flag, ob die API eine weitere Seite meldet. |
| 515 | <code>  let followNewest;</code> | Reserviert die noch nicht bestimmte Entscheidung, ob die Ansicht dem unteren Listenende folgen soll. |
| 516 | <code>  do {</code> | Beginnt eine Schleife, die mindestens die erste Seite abruft. |
| 517 | <code>    const body = await request(`?after=${cursor}&amp;limit=50`, undefined, session);</code> | Fragt ab dem aktuellen RAM-Cursor mit limit 50 per GET und der erfassten Sitzung ab; undefined kennzeichnet hier fehlendes POST-Paket. |
| 518 | <code>    assertCurrent(session);</code> | Prüft nach der Netzwerkanfrage die Sitzung erneut. |
| 519 | <code>    if (</code> | Beginnt die Plausibilitätskontrolle der Seitenantwort. |
| 520 | <code>      !Array.isArray(body.messages) &#124;&#124;</code> | Verwirft eine Antwort, deren messages-Feld kein Array ist. |
| 521 | <code>      !Number.isSafeInteger(body.nextCursor) &#124;&#124;</code> | Verwirft einen Cursor, der keine sicher darstellbare Ganzzahl ist. |
| 522 | <code>      body.nextCursor &lt; cursor &#124;&#124;</code> | Verwirft einen Cursor, der hinter die bisherige Position zurückgehen würde. |
| 523 | <code>      (body.hasMore &amp;&amp; body.nextCursor === cursor)</code> | Verwirft eine angebliche Folgeseite ohne Cursorfortschritt, um eine Endlosschleife zu verhindern. |
| 524 | <code>    ) {</code> | Öffnet den Fehlerzweig bei einer solchen unplausiblen Antwort. |
| 525 | <code>      throw new Error(</code> | Beginnt die Ausnahme zum ungültigen Verlauf. |
| 526 | <code>        &#x27;Die API hat einen ungültigen Nachrichtenverlauf geliefert.&#x27;,</code> | Beschreibt eine fehlerhafte API-Antwort statt sie unbesehen weiterzublättern. |
| 527 | <code>      );</code> | Schließt diesen Fehlerkonstruktor. |
| 528 | <code>    }</code> | Schließt den Plausibilitätsfehlerzweig. |
| 529 | <code>    if (followNewest === undefined &amp;&amp; body.messages.length &gt; 0)</code> | Bestimmt die Scrollentscheidung nur einmal und erst, wenn tatsächlich Nachrichten eintreffen. |
| 530 | <code>      followNewest = messages.scrollHeight - messages.scrollTop - messages.clientHeight &lt; 48;</code> | Merkt, ob die Ansicht vor dem Einfügen weniger als 48 Pixel vom unteren Rand entfernt war. |
| 531 | <code>    for (const message of body.messages) await append(message, session);</code> | Entschlüsselt und fügt jede Nachricht dieser Seite nacheinander ein; wartet jeweils vor der nächsten. |
| 532 | <code>    count += body.messages.length;</code> | Addiert die Anzahl gelieferter Einträge zum Rückgabewert; bereits angezeigte IDs können intern trotzdem übersprungen werden. |
| 533 | <code>    cursor = body.nextCursor;</code> | Übernimmt den Seiten-Cursor erst nach der lokalen Verarbeitung aller Einträge. |
| 534 | <code>    more = body.hasMore;</code> | Übernimmt die Aussage der API über eine noch vorhandene Folgeseite. |
| 535 | <code>  } while (more);</code> | Wiederholt den Seitenabruf, solange more als wahr ausgewertet wird. |
| 536 | <code>  if (shown.size === 0)</code> | Erkennt den Fall, dass auch nach allen Seiten noch keine Nachricht angezeigt wurde. |
| 537 | <code>    messages.replaceChildren(</code> | Ersetzt dann den Listeninhalt durch einen passenden Leerzustandshinweis. |
| 538 | <code>      Object.assign(document.createElement(&#x27;li&#x27;), {</code> | Erzeugt dafür ein li und weist ihm die folgenden DOM-Eigenschaften zu. |
| 539 | <code>        className: &#x27;empty&#x27;,</code> | Gibt diesem Hinweis die zentrierte empty-Gestaltung. |
| 540 | <code>        textContent: &#x27;Noch keine Nachrichten. Schreib die erste.&#x27;,</code> | Setzt seinen statischen Hilfetext über textContent. |
| 541 | <code>      }),</code> | Schließt die Eigenschaftszuweisung des Leerzustandsknotens. |
| 542 | <code>    );</code> | Schließt das Ersetzen des Listeninhalts. |
| 543 | <code>  if (count &gt; 0 &amp;&amp; followNewest) messages.scrollTop = messages.scrollHeight;</code> | Scrollt bei neuen Einträgen nur dann ans Ende, wenn die Ansicht zuvor schon nahe unten war. |
| 544 | <code>  return count;</code> | Liefert die Anzahl der vom Server gelieferten Nachrichten dieses Ladeablaufs zurück. |
| 545 | <code>}</code> | Beendet load; es schreibt keinen Cursor in Browser-Dauerspeicher. |
| 546 | — | Leerzeile; trennt Schritte im Abschnitt „load(): Seiten und Cursor nacheinander verarbeiten“ optisch und hat keine ausgeführte Logik. |
### refreshAutomatically(): ein Poll-Promise mit eigener Fehlerbehandlung

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 547 | <code>async function refreshAutomatically() {</code> | Beginnt den selbständig wiederkehrenden Abruf im Hintergrund der sichtbaren Seite. |
| 548 | <code>  if (!connected &#124;&#124; document.hidden) return;</code> | Beendet ihn sofort bei fehlender Verbindung oder verborgenem Dokument. |
| 549 | <code>  if (working &#124;&#124; pollTask) {</code> | Erkennt eine laufende manuelle Aktion oder einen bereits laufenden automatischen Abruf. |
| 550 | <code>    refreshRequested = true;</code> | Merkt in diesem Fall nur einen später sofort auszuführenden Abrufwunsch. |
| 551 | <code>    return;</code> | Verhindert durch sofortige Rückkehr eine zweite parallele Ladeoperation. |
| 552 | <code>  }</code> | Schließt den Zweig für belegte Aktionsverarbeitung. |
| 553 | <code>  const session = currentSession();</code> | Erfasst Generation, Zieladresse, Token und Schlüssel für genau diesen Hintergrundabruf. |
| 554 | <code>  pollTask = (async () =&gt; {</code> | Startet eine sofort ausgeführte asynchrone Funktion und merkt ihr Promise in pollTask zur Serialisierung mit perform. |
| 555 | <code>    try {</code> | Beginnt deren Fehlerbehandlung. |
| 556 | <code>      const count = await load(session);</code> | Wartet auf das Laden aller verfügbaren Nachrichten mit dem erfassten Sitzungsschnappschuss. |
| 557 | <code>      assertCurrent(session);</code> | Prüft vor einer Statusmeldung erneut die Sitzung. |
| 558 | <code>      if (count &gt; 0 &#124;&#124; pollHadError)</code> | Meldet einen Erfolg nur bei neuen Nachrichten oder nach einem vorangegangenen Pollfehler; vermeidet ständiges Überschreiben des Status. |
| 559 | <code>        inform(count ? `${count} neue Nachrichten geladen.` : &#x27;Wieder verbunden.&#x27;);</code> | Zeigt die Anzahl neuer Nachrichten oder die Wiederherstellung der Verbindung an. |
| 560 | <code>      pollHadError = false;</code> | Löscht den Fehlermerker nach einem erfolgreichen vollständigen Ladeablauf. |
| 561 | <code>    } catch (error) {</code> | Fängt Fehler des automatischen Abrufs ab. |
| 562 | <code>      if (error instanceof SessionChangedError) return;</code> | Behandelt einen absichtlichen Sitzungswechsel still; finally räumt pollTask weiterhin auf. |
| 563 | <code>      pollHadError = true;</code> | Merkt einen echten Abruffehler für die spätere Erholungsmeldung. |
| 564 | <code>      inform(`${error.message} Neuer Versuch folgt automatisch.`, true);</code> | Zeigt dessen Nachricht und kündigt den automatisch geplanten neuen GET-Versuch an. |
| 565 | <code>    } finally {</code> | Beginnt das abschließende Aufräumen des Hintergrundabrufs. |
| 566 | <code>      pollTask = undefined;</code> | Gibt das Promise-Feld frei, damit der nächste Abruf zugelassen werden kann. |
| 567 | <code>      if (!working) {</code> | Plant hier nur dann selbst einen neuen Poll, wenn keine manuelle Aktion den weiteren Zeitplan übernehmen wird. |
| 568 | <code>        const delay = refreshRequested ? 0 : pollIntervalMs;</code> | Wählt null Millisekunden bei gemerktem Abrufwunsch oder sonst fünf Sekunden Wartezeit. |
| 569 | <code>        refreshRequested = false;</code> | Verbraucht den bisher gemerkten Abrufwunsch. |
| 570 | <code>        schedulePoll(delay);</code> | Plant den nächsten einzelnen Polltimer mit der gewählten Verzögerung. |
| 571 | <code>      }</code> | Schließt die Pollplanung für den Fall ohne manuelle Aktion. |
| 572 | <code>    }</code> | Schließt den Aufräumblock des Hintergrundabrufs. |
| 573 | <code>  })();</code> | Beendet und startet die asynchrone Funktion, deren Promise pollTask hält. |
| 574 | <code>  await pollTask;</code> | Wartet auch im äußeren refreshAutomatically auf diesen einen vollständigen Abruf. |
| 575 | <code>}</code> | Beendet refreshAutomatically. |
| 576 | — | Leerzeile; trennt Schritte im Abschnitt „refreshAutomatically(): ein Poll-Promise mit eigener Fehlerbehandlung“ optisch und hat keine ausgeführte Logik. |
### Browserfokus und Sichtbarkeit

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 577 | <code>window.addEventListener(&#x27;focus&#x27;, () =&gt; schedulePoll(0));</code> | Fordert bei Fensterfokus einen möglichst sofortigen nächsten Abruf an; schedulePoll prüft Verbindung und Sichtbarkeit. |
| 578 | <code>document.addEventListener(&#x27;visibilitychange&#x27;, () =&gt; {</code> | Registriert einen Wechsel der Dokument-Sichtbarkeit, etwa beim Tabwechsel. |
| 579 | <code>  if (document.hidden) stopPolling();</code> | Stoppt bei verborgenem Tab den nächsten Timer; ein bereits laufender Request wird hierdurch nicht abgebrochen. |
| 580 | <code>  else schedulePoll(0);</code> | Fordert bei wieder sichtbarem Tab einen sofortigen Abruf an. |
| 581 | <code>});</code> | Schließt den Sichtbarkeits-Ereignishandler. |
| 582 | — | Leerzeile; trennt Schritte im Abschnitt „Browserfokus und Sichtbarkeit“ optisch und hat keine ausgeführte Logik. |
### Verbindungsformular: prüfen, neue Sitzung aufbauen und laden

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 583 | <code>connection.addEventListener(&#x27;submit&#x27;, (event) =&gt; {</code> | Registriert den Verbindungsaufbau beim Absenden des Einrichtungsformulars. |
| 584 | <code>  event.preventDefault();</code> | Verhindert das normale HTML-Formularabsenden samt Seitenwechsel und möglicher Übertragung der Formulardaten. |
| 585 | <code>  if (working) return;</code> | Ignoriert einen weiteren Verbindungsversuch, solange eine manuelle Aktion läuft. |
| 586 | <code>  disconnect();</code> | Invalidiert zuerst jede bisherige Sitzung, stoppt deren Timer und bricht ihren Request ab. |
| 587 | <code>  const connectingGeneration = generation;</code> | Merkt die neue Generation, die zu genau diesem Verbindungsversuch gehört. |
| 588 | <code>  perform(async () =&gt; {</code> | Führt den Aufbau im gemeinsamen Aktionsrahmen mit gesperrten Bedienelementen und Fehleranzeige aus. |
| 589 | <code>    if (!crypto.subtle)</code> | Prüft, ob die erforderliche Web-Crypto-Schnittstelle verfügbar ist. |
| 590 | <code>      throw new Error(&#x27;Bitte die Seite über HTTPS oder localhost öffnen.&#x27;);</code> | Meldet bei fehlender Kryptoschnittstelle einen geeigneten Seitenkontext, bevor Schlüssel importiert werden. |
| 591 | <code>    const endpoint = new URL(apiInput.value.trim());</code> | Parst die von äußerem Leerraum bereinigte API-Adresse als URL; ungültige URLs führen zu einer abgefangenen Ausnahme. |
| 592 | <code>    if (endpoint.username &#124;&#124; endpoint.password &#124;&#124; (endpoint.protocol !== &#x27;https:&#x27; &amp;&amp; !(endpoint.protocol === &#x27;http:&#x27; &amp;&amp; [&#x27;localhost&#x27;, &#x27;127.0.0.1&#x27;, &#x27;[::1]&#x27;].includes(endpoint.hostname))))</code> | Verwirft URL-Zugangsdaten und alle nicht-HTTPS-Ziele außer HTTP auf localhost, 127.0.0.1 oder IPv6-Loopback. |
| 593 | <code>      throw new Error(&#x27;Bitte eine HTTPS-API-Adresse oder localhost eingeben.&#x27;);</code> | Meldet eine unzulässige oder unsichere Zieladresse. |
| 594 | <code>    apiBase = endpoint.origin;</code> | Übernimmt nur Schema, Host und Port als API-Basis; ein eingegebener Pfad oder Query wird nicht weiterverwendet. |
| 595 | <code>    const candidate = tokenInput.value.trim();</code> | Liest den Token aus dem Eingabefeld und entfernt äußeren Leerraum. |
| 596 | <code>    if (!/^[A-Za-z0-9_-]{32,256}$/.test(candidate))</code> | Prüft das komplette Tokenformat mit 32 bis 256 erlaubten Zeichen. |
| 597 | <code>      throw new Error(&#x27;Bitte den vollständigen API-Token eingeben.&#x27;);</code> | Meldet einen unvollständigen oder unzulässig geschriebenen Token noch vor der ersten API-Anfrage. |
| 598 | <code>    key = await importKey(keyInput.value.trim());</code> | Importiert den eingetragenen gemeinsamen Nachrichtenschlüssel und wartet auf den CryptoKey. |
| 599 | <code>    if (connectingGeneration !== generation) throw new SessionChangedError();</code> | Prüft nach dem asynchronen Import, ob dieser Verbindungsversuch noch zur aktiven Generation gehört. |
| 600 | <code>    token = candidate;</code> | Übernimmt den geprüften Token als aktiven Sitzungswert. |
| 601 | <code>    cursor = 0;</code> | Beginnt den Serververlauf dieser neu aufgebauten Sitzung bei Sequenz null. |
| 602 | <code>    pending = undefined;</code> | Entfernt ein eventuell zuvor gemerktes ausstehendes Paket. |
| 603 | <code>    shown.clear();</code> | Leert die Menge bereits angezeigter IDs für die neue Sitzung. |
| 604 | <code>    messages.replaceChildren();</code> | Entfernt den alten DOM-Verlauf, bevor die gewählte Verbindung ihre Nachrichten lädt. |
| 605 | <code>    inform(&#x27;Nachrichten werden geladen …&#x27;);</code> | Zeigt die laufende Initialbeladung an. |
| 606 | <code>    const count = await load();</code> | Wartet auf das vollständige Laden aller vorhandenen Serverseiten. |
| 607 | <code>    connected = true;</code> | Markiert die Sitzung erst nach erfolgreichem Initialladen als verbunden und bedienbar. |
| 608 | <code>    connection.closest(&#x27;details&#x27;).open = false;</code> | Klappt die Zugangskarte nach Erfolg ein, ohne ihre Eingabefelder zu löschen. |
| 609 | <code>    inform(`Verbunden. ${count} Nachrichten geladen.`);</code> | Meldet den erfolgreichen Aufbau samt Anzahl geladener Nachrichten. |
| 610 | <code>  });</code> | Schließt die an perform übergebene Verbindungsaktion. |
| 611 | <code>});</code> | Beendet den Submit-Handler des Zugangsformulars. |
| 612 | — | Leerzeile; trennt Schritte im Abschnitt „Verbindungsformular: prüfen, neue Sitzung aufbauen und laden“ optisch und hat keine ausgeführte Logik. |
### Zugang ändern und neuen Schlüssel erzeugen

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 613 | <code>connection.addEventListener(&#x27;input&#x27;, () =&gt; {</code> | Registriert Änderungen an Eingaben innerhalb des Zugangsformulars. |
| 614 | <code>  disconnect();</code> | Macht die bisherige Sitzung bei jeder solchen Änderung sofort ungültig. |
| 615 | <code>  refresh.disabled = send.disabled = messageInput.disabled = true;</code> | Sperrt Abrufen, Senden und Nachrichtenfeld bis zu einem erneuten erfolgreichen Verbinden. |
| 616 | <code>  inform(&#x27;Zugang geändert. Bitte erneut verbinden.&#x27;);</code> | Zeigt an, dass geänderte Zugangsdaten ausdrücklich neu verbunden werden müssen. |
| 617 | <code>});</code> | Beendet den Eingabeänderungs-Handler. |
| 618 | — | Leerzeile; trennt Schritte im Abschnitt „Zugang ändern und neuen Schlüssel erzeugen“ optisch und hat keine ausgeführte Logik. |
| 619 | <code>document.querySelector(&#x27;#generate&#x27;).addEventListener(&#x27;click&#x27;, () =&gt; {</code> | Registriert das lokale Erzeugen eines neuen Nachrichtenschlüssels beim entsprechenden Button. |
| 620 | <code>  keyInput.value = generateKey();</code> | Schreibt einen neu zufällig erzeugten Hexschlüssel in das Schlüsselfeld; dies ersetzt den dort vorher sichtbaren Wert. |
| 621 | <code>  keyInput.dispatchEvent(new Event(&#x27;input&#x27;, { bubbles: true }));</code> | Löst künstlich ein aufsteigendes input-Ereignis aus, damit der normale Zugangsänderungs-Handler die alte Sitzung trennt. |
| 622 | <code>  inform(</code> | Beginnt die Hilfemeldung nach der lokalen Schlüsselgenerierung. |
| 623 | <code>    &#x27;Schlüssel erzeugt. Kopiere ihn für den zweiten Tab und bewahre ihn auf.&#x27;,</code> | Fordert zum Übertragen desselben Schlüssels in den zweiten Tab und zum Aufbewahren auf; der Server erhält ihn nicht. |
| 624 | <code>  );</code> | Schließt diese Statusmeldung. |
| 625 | <code>});</code> | Beendet den Generieren-Klickhandler. |
| 626 | — | Leerzeile; trennt Schritte im Abschnitt „Zugang ändern und neuen Schlüssel erzeugen“ optisch und hat keine ausgeführte Logik. |
### Schlüssel kopieren und Clipboardfehler behandeln

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 627 | <code>document.querySelector(&#x27;#copy&#x27;).addEventListener(&#x27;click&#x27;, () =&gt;</code> | Beginnt den Klickhandler zum Kopieren des eingetragenen gemeinsamen Schlüssels. |
| 628 | <code>  perform(async () =&gt; {</code> | Führt den Clipboardzugriff als manuelle Aktion mit Sperre und Fehlerbehandlung aus. |
| 629 | <code>    if (!/^[a-fA-F0-9]{64}$/.test(keyInput.value))</code> | Verlangt vor dem Kopieren einen vollständigen 64-stelligen Hexschlüssel. |
| 630 | <code>      throw new Error(</code> | Beginnt die Ausnahme für einen ungültigen Feldinhalt. |
| 631 | <code>        &#x27;Bitte zuerst einen gültigen Schlüssel eingeben oder erzeugen.&#x27;,</code> | Fordert einen gültigen eingetragenen oder neu erzeugten Schlüssel. |
| 632 | <code>      );</code> | Schließt diese Validierungs-Ausnahme. |
| 633 | <code>    try {</code> | Öffnet die Fehlerbehandlung des Browser-Clipboardzugriffs. |
| 634 | <code>      await navigator.clipboard.writeText(keyInput.value);</code> | Wartet auf das Schreiben des Schlüssels in die Systemzwischenablage; dies ist eine lokale Kopieraktion, keine API-Anfrage. |
| 635 | <code>    } catch {</code> | Fängt einen verweigerten oder fehlgeschlagenen Clipboardzugriff ab. |
| 636 | <code>      keyInput.type = &#x27;text&#x27;;</code> | Schaltet das bisher maskierte Schlüsselfeld in sichtbaren Klartext um, damit manuell kopiert werden kann. |
| 637 | <code>      keyInput.select();</code> | Versucht den gesamten Feldinhalt für manuelles Kopieren auszuwählen. |
| 638 | <code>      throw new Error(&#x27;Bitte den markierten Schluessel mit Strg+C kopieren.&#x27;);</code> | Wirft einen Hinweis auf Strg+C, den perform als Statusmeldung anzeigt; die Feldart wird danach nicht wieder automatisch maskiert. |
| 639 | <code>    }</code> | Schließt den Clipboardfehlerzweig. |
| 640 | <code>    inform(&#x27;Nachrichtenschlüssel kopiert.&#x27;);</code> | Meldet bei erfolgreichem Clipboardzugriff den kopierten Nachrichtenschlüssel. |
| 641 | <code>  }),</code> | Beendet die an perform übergebene Kopieraktion. |
| 642 | <code>);</code> | Schließt die Registrierung des Kopier-Klickhandlers. |
| 643 | — | Leerzeile; trennt Schritte im Abschnitt „Schlüssel kopieren und Clipboardfehler behandeln“ optisch und hat keine ausgeführte Logik. |
### Manuell abrufen

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 644 | <code>refresh.addEventListener(&#x27;click&#x27;, () =&gt;</code> | Registriert das manuelle Laden neuer Nachrichten beim Aktualisieren-Button. |
| 645 | <code>  perform(async () =&gt; {</code> | Führt dieses Laden innerhalb der gemeinsamen manuellen Aktionssperre aus. |
| 646 | <code>    const count = await load();</code> | Wartet auf alle aktuell verfügbaren Seiten des Verlaufs. |
| 647 | <code>    inform(</code> | Beginnt die passende Ergebnisanzeige des manuellen Abrufs. |
| 648 | <code>      count ? `${count} neue Nachrichten geladen.` : &#x27;Keine neuen Nachrichten.&#x27;,</code> | Meldet entweder die Anzahl geladener Nachrichten oder dass keine neuen vorliegen. |
| 649 | <code>    );</code> | Schließt die Ergebnisanzeige. |
| 650 | <code>  }),</code> | Schließt die manuelle Abrufaktion. |
| 651 | <code>);</code> | Beendet die Registrierung des Aktualisieren-Handlers. |
| 652 | — | Leerzeile; trennt Schritte im Abschnitt „Manuell abrufen“ optisch und hat keine ausgeführte Logik. |
### Senden: Paket für Retry halten und danach Verlauf laden

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 653 | <code>compose.addEventListener(&#x27;submit&#x27;, (event) =&gt; {</code> | Registriert das Absenden des Nachrichtenformulars. |
| 654 | <code>  event.preventDefault();</code> | Verhindert das native HTML-Formularabsenden und damit einen Seitenwechsel. |
| 655 | <code>  perform(async () =&gt; {</code> | Startet den Versand im gemeinsamen manuellen Aktionsrahmen. |
| 656 | <code>    const text = messageInput.value.trim();</code> | Liest den Entwurf und entfernt führenden sowie abschließenden Leerraum; diese äußeren Leerzeichen werden nicht mitgesendet. |
| 657 | <code>    // Bei einem unklaren Sendeergebnis wird dasselbe Paket erneut verwendet.</code> | Dokumentiert den Grund für pending: Ein unklarer POST-Erfolg darf nicht zu einem neu verschlüsselten Wiederholungspaket führen. |
| 658 | <code>    if (!pending &#124;&#124; pending.text !== text)</code> | Erzeugt ein neues Paket nur, wenn keines aussteht oder der gesendete Text inzwischen geändert wurde. |
| 659 | <code>      pending = { text, packet: await encryptMessage(text, key) };</code> | Merkt den genauen Text samt frisch verschlüsseltem Paket vor dem ersten POST; bei gleichem Text bleibt dieses Objekt für einen Retry erhalten. |
| 660 | <code>    inform(&#x27;Nachricht wird gesendet …&#x27;);</code> | Zeigt den laufenden Versand an. |
| 661 | <code>    await request(&#x27;&#x27;, pending.packet);</code> | Sendet genau pending.packet als POST und wartet auf eine erfolgreiche HTTP-/JSON-Antwort. |
| 662 | <code>    pending = undefined;</code> | Entfernt pending erst nach dieser Erfolgsantwort; bei einem vorherigen Fehler bleibt es für erneutes Senden erhalten. |
| 663 | <code>    messageInput.value = &#x27;&#x27;;</code> | Leert den Entwurf nach bestätigtem Versand. |
| 664 | <code>    try {</code> | Beginnt die gesonderte Behandlung des nachfolgenden GET, damit ein Abruffehler nicht als unbestätigter POST gilt. |
| 665 | <code>      await load();</code> | Lädt den Verlauf ab dem bisherigen GET-Cursor, um auch die eigene bestätigte Nachricht sichtbar zu machen. |
| 666 | <code>      inform(&#x27;Nachricht gesendet und Verlauf aktualisiert.&#x27;);</code> | Meldet Versand und danach erfolgreich aktualisierten Verlauf. |
| 667 | <code>    } catch (error) {</code> | Fängt einen Fehler ausschließlich dieses Abrufs nach dem bereits erfolgreichen POST ab. |
| 668 | <code>      inform(</code> | Beginnt dessen getrennte Statusmeldung. |
| 669 | <code>        `Nachricht gesendet. Abruf fehlgeschlagen: ${error.message}`,</code> | Erklärt ausdrücklich, dass der Versand erfolgreich war, aber das anschließende Laden fehlschlug. |
| 670 | <code>        true,</code> | Markiert diese Meldung rot als aktuellen Fehlerzustand. |
| 671 | <code>      );</code> | Schließt die Anzeige des nachgelagerten Abruffehlers. |
| 672 | <code>    }</code> | Schließt die Fehlerbehandlung nach dem bestätigten Versand. |
| 673 | <code>  });</code> | Beendet die an perform übergebene Sendeaktion; perform plant anschließend den nächsten Hintergrundabruf. |
| 674 | <code>});</code> | Beendet den Submit-Handler des Nachrichtenformulars. |
| 675 | — | Leerzeile; trennt Schritte im Abschnitt „Senden: Paket für Retry halten und danach Verlauf laden“ optisch und hat keine ausgeführte Logik. |
### Modul und HTML-Dokument schließen

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 676 | <code>    &lt;/script&gt;</code> | Beendet das eingebettete JavaScript-Modul. |
| 677 | <code>  &lt;/body&gt;</code> | Schließt den sichtbaren Dokumentkörper. |
| 678 | <code>&lt;/html&gt;</code> | Beendet das HTML-Dokument. |

## Das Zusammenspiel der asynchronen Funktionen

`perform()` stoppt zuerst einen geplanten Abruf, sperrt Eingaben und wartet auf einen bereits laufenden `pollTask`. Erst danach führt es die manuelle Aktion aus. `refreshAutomatically()` beginnt seinerseits keinen neuen Abruf, wenn `working` oder `pollTask` gesetzt ist. Stattdessen merkt es `refreshRequested`; nach Abschluss wird der nächste GET möglichst sofort geplant. Das verhindert gleichzeitig gegeneinander arbeitende Cursor- und DOM-Aktualisierungen.

`currentSession()` erfasst die gerade gültigen Zugangsdaten. `request()`, `load()` und `append()` prüfen diese Generation besonders nach `await`-Grenzen. `disconnect()` erhöht die Generation und bricht die aktive Anfrage über `AbortController` ab. So kann eine alte Antwort nicht als Ergebnis einer neu gewählten Verbindung angezeigt werden. Das Löschen eines Timers allein würde dafür nicht reichen: Ein bereits gestartetes Fetch-Promise kann weiterhin antworten.

Der automatische Fünf-Sekunden-Timer ist ein einzelner `setTimeout`, der nach Abschluss wieder neu gesetzt wird. Die tatsächliche Zeit zwischen Starts enthält deshalb auch die Dauer des Abrufs. Im verborgenen Tab wird der nächste Timer gestoppt; ein schon laufender Request darf noch abschließen. Beim Fokus oder erneut sichtbaren Tab wird ein sofortiger nächster Abruf verlangt.

## Stärken mit Fundstellen

| Stärke | Quellzeilen | Praktischer Nutzen |
| --- | --- | --- |
| Verschlüsselung passt zum ESP | 303–345 | Gemeinsamer 32-Byte-Schlüssel, zwölf Noncebytes, 16 Tagbytes, Version 1 und keine AAD ergeben das vorhandene gemeinsame Paketformat. Web Crypto und mbedTLS können die Pakete gegenseitig verarbeiten. |
| Exaktes Paket bleibt für einen Retry erhalten | 364 und 656–662 | Bei einem unklaren POST-Ergebnis kann derselbe unveränderte Text erneut gesendet werden, ohne eine neue Kennung und Nonce zu erzeugen. Das nutzt die Idempotenz des Servers. |
| Keine parallelen manuellen und automatischen Ladevorgänge | 415–440 und 547–574 | Promise-Warten und Aktionsmerker schützen den gemeinsamen Cursor und verhindern doppelte konkurrierende Pollabläufe. |
| Veraltete Sitzungen werden erkannt | 365, 376–381, 398–407 und 443–484 | Ein Token- oder Schlüsselwechsel invalidiert frühere Arbeit; Prüfungen nach asynchronen Grenzen verhindern verspätete Änderungen an der neuen Sitzung. |
| Text landet sicher im DOM | 499–507 und 411 | Nachrichtentext und Status werden mit textContent eingefügt. Ein Text wie `<script>...</script>` wird angezeigt und nicht als HTML ausgeführt. |
| Nachrichten werden vollständig nachgeladen | 511–545 | Der Client folgt hasMore, hält die GET-Position getrennt vom POST und prüft auf fehlenden Cursorfortschritt. |
| Lesen älterer Nachrichten bleibt möglich | 529–543 | Die Liste springt bei neuen Nachrichten nur ans Ende, wenn die Ansicht vorher schon nahe unten war. |
| Einfach lokal einsetzbare Oberfläche | 1–270 | HTML, CSS und Logik sind in einer Datei; Labels, Fokusmarkierung, Livebereiche und schmale Layoutregeln unterstützen die Bedienung. |

## Schwächen und Grenzen dieses Clients

| Grenze | Quellzeilen | Auswirkung |
| --- | --- | --- |
| Keine dauerhafte Wiederherstellung | 358–372 und 601–604 | Token, Schlüssel, Cursor und pending werden nicht in localStorage, IndexedDB oder Dateien gesichert. Nach Neuladen beginnt ein neuer Sitzungsaufbau; ein zuvor unklarer POST kann nicht mehr anhand seines alten lokalen Pakets wiederholt werden. |
| Automatische Wiederholung betrifft GET, nicht POST | 547–575 und 653–674 | Ein gescheiterter Versand bleibt nur in pending im RAM. Die Seite plant weiterhin Abrufe; für den POST-Retry muss derselbe Text erneut abgesendet werden. |
| Neue Texte ersetzen ein ausstehendes Retrypaket | 658–659 | Bei geändertem Text wird ein neues Paket angelegt. Der frühere Versand kann bei verloren gegangener Antwort bereits gespeichert worden sein; das alte Paket ist dann lokal nicht mehr für einen Retry verfügbar. |
| Der ganze Serververlauf bleibt im DOM | 372, 507–508 und 601 | Beim Verbinden wird ab null geladen und jede Blase in der Liste behalten. Lange Verläufe vergrößern Ladezeit und Browserspeicher; sichtbare Maximalhöhe begrenzt nur die Anzeige, nicht die Zahl gespeicherter DOM-Knoten. |
| Antwortprüfung ist weniger streng als auf dem ESP | 326–345 und 519–534 | Der Browser prüft unter anderem nicht alle Metadaten, keyId, kanonisches Base64, eine echte boolesche hasMore-Angabe oder die Übereinstimmung von nextCursor mit der letzten Nachricht. Er vertraut stärker auf den regulären Serververtrag. |
| Identische Rolle für die rechte Seite ist fest eingebaut | 500 und 504 | Papa-Nachrichten erscheinen rechts, auch wenn zu Testzwecken ein Gerätetoken eingegeben wurde. Der aktive Token wird im Browser nicht in eine eigene Rollenanzeige umgewandelt. |
| Sitzungstrennung löscht Formulargeheimnisse nicht | 398–408 und 608 | disconnect leert aktive Variablen, aber nicht die Token- und Schlüsselwerte der Eingabefelder. Ein eingeklappter Bereich enthält die Werte weiterhin im Seitenspeicher. |
| Kopierfehler lässt den Schlüssel sichtbar | 635–638 | Der Fallback stellt das Feld auf type text und maskiert es später nicht automatisch wieder. Die Zwischenablage selbst ist außerdem ein bewusst separater lokaler Speicherort für den kopierten Schlüssel. |
| Keine Bestätigung von Paketinhalten beim POST | 474–478 und 661–662 | Jeder erfolgreiche 2xx-JSON-Response wird als Versandbestätigung behandelt. Anders als beim ESP wird das zurückgelieferte Nachrichtenobjekt nicht Feld für Feld mit pending verglichen. |
| Äußerer Leerraum wird entfernt | 656 | Führende und abschließende Leerzeichen oder Leerzeilen sind kein Teil des gesendeten Texts. Für einen formatgetreuen Editor müsste diese Entscheidung geändert werden. |
| Die Standardfehlerbehandlung setzt Error-Objekte voraus | 428–430 und 564 | Reguläre Browser- und Codefehler passen dazu. Eine fremde Erweiterung, die etwa einen String oder null wirft, würde keine entsprechend robuste Meldung erhalten. |

Die Seite besitzt keine Lesebestätigung, keine Bearbeitung oder Löschung von Nachrichten, keinen Datei- oder Bildversand und keine Push-Verbindung. Das vorhandene Zustellmodell ist periodisches GET-Polling. Ein erfolgreicher POST bedeutet gespeicherte Nachricht, nicht „auf LuBo angezeigt“ oder „von Luisa gelesen“.

## Konkrete Weiterverwendung und offene Entscheidungen

Für eine weitere Oberfläche können die kleinen Funktionen toBase64, fromBase64, importKey, encryptMessage und decryptMessage als Ausgangspunkt dienen. Die Interoperabilität hängt an den unveränderten Parametern des Paketformats. Wird eine neue Protokollversion mit AAD eingeführt, müssen Browser und ESP dieselbe Bytefolge dafür bilden; einseitiges Ergänzen würde die Entschlüsselung brechen.

| Erweiterung | Wo ansetzen? | Woran der Erfolg geprüft werden sollte |
| --- | --- | --- |
| Antwortvalidierung vervollständigen | In request/load vor Cursorübernahme jedes Nachrichtenfeld, Sequenzreihenfolge, keyId und boolesche Seitenflags prüfen; POST-Ergebnis mit dem gesendeten Paket vergleichen. | Absichtlich fehlerhafte Antworten dürfen weder Cursor überspringen noch einen Versand fälschlich bestätigen. |
| Ausstehende Sendungen sichtbarer machen | pending mit eigener Statusanzeige und ausdrücklichem Wiederholen/Verwerfen verbinden; automatischen POST-Retry nur mit demselben gespeicherten Paket einführen. | Antwortverlust simulieren: eine Servernachricht und weiterhin derselbe Paketwert, keine doppelte Blase. |
| Dauerhafte Wiederherstellung entwerfen | Vor dauerhafter Speicherung bewusst entscheiden, welche verschlüsselten Pakete, Cursor und Zugangsdaten lokal erhalten bleiben sollen und wie Abmelden sie entfernt. | Tab schließen und erneut öffnen: nachvollziehbare Wiederherstellung ohne Schlüsselverlust und ohne unbeabsichtigtes Offenlegen privater Werte. |
| Große Verläufe handhabbar machen | Einen begrenzten lokalen Ausschnitt oder virtualisierte Liste statt unbegrenzt vieler DOM-Knoten darstellen; Servercursor und sichtbare Auswahl getrennt halten. | Viele Nachrichten laden, scrollen und danach neue empfangen, ohne große Layoutpausen oder Cursorfehler. |
| Eigene Rolle dynamisch anzeigen | Der Oberfläche eine verlässliche Rolleninformation geben, statt diese aus Tokenzeichen abzuleiten; Blasenklassifizierung daran ausrichten. | Mit Papa- und Gerätetoken jeweils die eigenen Nachrichten rechts anzeigen, ohne fremde Rollen frei im POST zuzulassen. |
| Schlüsselaktionen verbessern | Erzeugen ausdrücklich als Wechsel kennzeichnen, vorhandene Verschlüsselungshistorie berücksichtigen und nach manuellem Kopieren erneut maskieren können. | Ein anderer Schlüssel darf nicht unbemerkt als funktionsgleich gelten; alte Nachrichten bleiben nachvollziehbar als nicht entschlüsselbar markiert. |
| Browseroberfläche hosten | Die einzelne Datei kann als Frontend dienen; dabei konkrete CORS-Originfreigabe des API-Servers für die gewählte HTTPS-Origin prüfen und passend ergänzen. | Verbindung aus der echten gehosteten Origin mit GET, POST und Authorization-Vorabfrage testen. Die vorhandene API-Freigabe für Origin null ist dafür nicht automatisch ausreichend. |
| Oberflächenlogik getrennt prüfen | Sitzungsgeneration, Promise-Serialisierung, Polltimer und Requestabbruch mit kontrollierbaren Fake-Fetchantworten und Fake-Timern testen. | Alte Antworten dürfen nach Zugangswandel keinen DOM-Inhalt ergänzen; langsame GETs dürfen nicht mit manuellen Ladeaktionen konkurrieren. |

Für dieses Kapitel wurden die Originalzeilen gelesen, annotiert und auf vollständige Abdeckung geprüft. Es wurde keine Nachricht gesendet, kein Schlüssel erzeugt, kein Browserzugang eingerichtet und die Quelldatei nicht geändert.
