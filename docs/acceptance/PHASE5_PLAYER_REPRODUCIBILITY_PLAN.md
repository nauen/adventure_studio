# Phase 5: Reproduzierbarer Export eines vertonten Spiels

**Vorbereitung für 5-BUILD, keine Produktabnahme oder Veröffentlichung.**
Mit dem normalen Studio und der verwalteten ScummC-Installation wurde
dasselbe gespeicherte Professor-Projekt unabhängig in einer Desktop- und
einer mobilen Sitzung geöffnet und exportiert. Die beiden
[Studio-Downloads](https://github.com/nauen/adventure_studio/actions/runs/47778960257/artifacts/16041379560)
sind bytegleich. Die drei Spieldateien stimmen exakt mit denen überein,
die [unverändertes ScummVM im reinen Spielerordner](https://github.com/nauen/adventure_studio/actions/runs/47770358882/artifacts/16037762680)
mit Sprache, Untertiteln, Escape und beiden Enden geprüft hat.
Das gespeicherte Projekt blieb dabei unverändert.

[Negativtest auf dem vorherigen Stand](https://github.com/nauen/adventure_studio/actions/runs/47779439690/artifacts/16042146349):
Trotz Fehlermeldung wurde der vorige Download weiterhin angezeigt,
wenn beim nächsten Export ein nicht vorhandener Compilerordner
gewählt wurde. [Der vorbereitete Fix](https://github.com/nauen/adventure_studio/actions/runs/47779835415/artifacts/16042735047)
entfernt den vorigen Download sofort und bietet erst nach Erfolg wieder
eine Datei an. Nach Korrektur des Pfades entsteht wieder derselbe
bytegleiche Download; die gespeicherte Projektdatei bleibt unverändert.
Separater Vorbereitungszweig, nicht auf main und keine Freigabe.

## Start nach Wiederaufnahme: Port 7860 nicht mit Studio gleichsetzen

Für 5-SETUP muss ein neuer privater Linux-Codespace ohne vorherigen
Compiler-Cache über die dokumentierten Lifecycle-Schritte starten,
ein bestehendes Spiel öffnen und ein spielbares Paket exportieren.
Die erneute Ausführung des Startschritts darf weder eine zweite Instanz
starten noch eine fremde Anwendung für Adventure Studio halten.

Der fokussierte Test `python tests/check_codespaces_port_conflict.py`
benutzt einen isolierten lokalen HTTP-Server, keine Abhängigkeit von
Codespaces, Studio-Paketen oder ScummC. Der vorige Startschritt meldete
fälschlich Erfolg, obwohl der Port einer anderen Gradio-Anwendung
gehörte. Der vorbereitete Startschritt meldet die Portbelegung eindeutig,
lässt den vorhandenen Server weiterlaufen und behandelt eine bekannte
Studio-Konfiguration als bereits gestartet. Das ist noch keine Abnahme
für einen wirklich neu eingerichteten Codespace.

## Gemessen: Erneuter Start desselben laufenden Studios

Der ergänzende lokale Test `bash tests/check_codespaces_real_resume.sh`
startet die echte Studio-Oberfläche mit den installierten
Studio-Abhängigkeiten und einem isolierten Benutzerverzeichnis. Nach
Erreichen der echten Studio-Konfiguration führt er das Startskript
nochmals aus. Es erkennt dieselbe Instanz, startet keinen zweiten
Prozess, und die vorherige Prozess-ID antwortet weiterhin.

Das prüft die tatsächliche Installation im lokalen Linux-Test, nicht
die Ersteinrichtung eines neuen privaten Codespace oder die
anschließende native Auslieferung.

## Fehler beim Raumexport verständlich wiedergeben

Beim Versuch aus Station 7 fehlte die Deklaration eines später definierten
Zielobjekts. Im Studio war nur ein abgebrochener Compileraufruf zu sehen.
Diese isolierte Vorbereitung nennt stattdessen Raum, Zeile und Ressource,
ohne den temporären Build-Pfad in der Nutzeransicht offenzulegen. Der
vollständige Compilerhinweis bleibt im Build-Protokoll. Ein fehlgeschlagener
Aufruf erzeugt kein neues Spielpaket. Start-/Portprüfungen und 15 gezielte
Toolchain- und Konfigurationsprüfungen bestanden auf dem zusammengesetzten
Stand; kein neuer Browser- oder Veröffentlichungsnachweis.

Der zusammengesetzte Stand enthält jetzt auch die separat belegte
Ausblenden-Regel. Ein gezielter Callback-Test bestätigt die Reihenfolge:
Zuerst verschwindet das vorige Paket; erst dann läuft die Kompilierung.
Bei fehlender Ressource erscheint der konkrete Raumhinweis, kein altes
Paket als neues Ergebnis. Die frühere Browserabnahme galt dem
unbekannten Compilerpfad; die zusammengesetzte Fehleranzeige ist noch
nicht im Browser abgenommen.

### Vorbereitet: echter Editor, kontrollierte Compiler-Fehlermeldung
Mit `python tests/gradio_browser_v6_export_retry.py STATION.studio.json SCUMMC OUTPUT`
im laufenden Studio prüfen: gültigen Download erzeugen, einen kontrollierten
ScummC-Fehler in Service auslösen, Raum, Zeile und Ressource anzeigen und
keinen alten Download stehen lassen. Mit dem ursprünglichen Compilerpfad
wird derselbe Export erneut erzeugt; auch die erneut gespeicherte Projektdatei
muss bytegleich sein. Der Test-Compiler ist nur eine lokale Attrappe für
diese Fehlermeldung; die erfolgreichen Exporte benutzen unverändertes
ScummC. Noch kein neuer Browser-Nachweis.

## Gemessen: Nach einem Compilerfehler erneut exportieren

[Chrome-Prüfung am gespeicherten Station-7-Projekt](https://github.com/nauen/adventure_studio/actions/runs/48190436447/artifacts/16230937549). Der normale Studio-Export erzeugt zunächst ein spielbares ZIP. Eine isolierte Testkopie des Compilers weist danach in Raum Service, Zeile 41, auf die fehlende Ressource hin. Das Studio zeigt genau diese Stelle an und entfernt den alten Download. Ein erneuter Versuch mit dem unveränderten Compiler liefert wieder dasselbe ZIP, und die gespeicherte Projektdatei bleibt bytegleich. Die Testkopie ändert weder die installierte Werkzeugkette noch das Projekt. Das ist ein Teilnachweis, keine Abnahme der Distribution oder des Releases.

### Aktueller Phasenstand beim Export-Retry

Auf Basis des integrierten Raumpunkt-Abstands prüft ein echter Gradio-
Callback, dass ein fehlgeschlagener Export zuerst den alten Download
entfernt. Ein gezielt gescheiterter Aufruf zeigt Raum und Zeile. Der
darauf folgende Versuch übergibt denselben verknüpften Entwurf samt neuer
Messaktion unverändert an den Export. 23 lokale Toolchain-, Konfigurations-
und Callback-Tests bestanden. Der Fehler und das Ergebnis sind in diesem
lokalen Callback-Test simuliert; der eigentliche Chrome-Beleg oben
gilt für seinen jeweiligen Vorbereitungsstand. Keine Phasenfreigabe.

### Eingebettete Zusatzmusik beim erneuten Export

Dieselbe Callback-Prüfung umfasst nun auch ein manuell hinzugefügtes
Musikstück ohne Raummusikwechsel. Beide Versuche erhalten dieselbe
Projektdatei; der echte Ressourcenexport gibt jeweils dieselben
MIDI-Bytes aus. Der gezielt simulierte erste Compilerabbruch zeigt
Raum und Zeile und lässt keinen alten Download sichtbar. Das ist
keine neue Chrome-, ScummVM- oder Release-Abnahme.

### Benannten musikalischen Takt beim erneuten Export bewahren

Die Probe übernimmt beim fehlgeschlagenen und beim zweiten Versuch
denselben verknüpften Entwurf. Die echten Ressourcen- und
Quellgeneratoren erhalten dieselben MIDI-Bytes und geben für den
Wartepunkt in beiden Fällen dieselbe ausgewählte Spur und denselben
Schlag aus. Der absichtlich fehlgeschlagene Compiler bleibt eine
lokale Attrappe, kein neuer Download- oder Release-Nachweis.

### Reproduzierbare native Musikmarke im erneuten Export

Beide Aufrufe des normalen Export-Callbacks erzeugen für den
vorgemerkten Start denselben nativen MIDI-Marker, dieselbe
Ziel-Ressource und denselben Skriptaufruf. Die Originaldaten beider
Musikstücke bleiben unverändert im Entwurf. Der erste Compilerabbruch
ist absichtlich simuliert; diese lokale Probe gibt keine neue
Spiel- oder Distributionsfreigabe.

### Verwerfen bleibt bei Exportfehler und Wiederholung in seiner Reihenfolge

Dasselbe gespeicherte Projekt erzeugt bei beiden Aufrufen unverändert
zuerst den vorgemerkten Start und danach genau einen Befehl zum
Verwerfen; beide Ressourcen und der neue Marker bleiben identisch.
Der erste Compilerfehler ist weiterhin simuliert. Dieser Test
ersetzt keinen verteilbaren und unabhängig abgespielten Release.
