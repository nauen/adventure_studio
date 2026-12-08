# Professor: gespeicherte Spielwerte in Auswahllisten

Teilnachweis für Phase 2. Ergänzt die [Archivbedingungen](V6_PROFESSOR_CHOICE_CODES.md#mehrere-erlaubte-archivcodes), ist aber keine neue Pflichtabnahme.

## Warum

Ein Archivrätsel kann einen im Spiel vergebenen Code akzeptieren, ohne ihn beim
Entwerfen als feste Zahl zu kennen. Derselbe Spielwert kann bei einer
nummerierten Auswahl als Ergebnis oder als Ersatzwert dienen. Keine zusätzliche
Art der Interaktion und kein Editor für Rohskripte.

## Kleinste vollständige Variante

- Im vorhandenen Wertvergleich »ist einer von« und in »Wert anhand einer Auswahl
  setzen« dieselbe geordnete Liste aus fester Zahl oder vorhandenem Spielwert
  verwenden. Bestehende Projekte mit Zahlen unverändert laden; die Anzeige
  benennt Variablen/Wertelistenplätze menschenlesbar. Kein Ausdruckseditor
  und keine Zahlentexte, die als Variablennamen interpretiert werden.
- Ein ungültiger dynamischer Listenplatz darf keine benachbarte Zelle lesen
  oder mit dem festen Wert 0 verwechselt werden. Bei »ist einer von« gilt
  er nicht als Treffer; bei nummerierter Auswahl bleibt der Platz erhalten,
  aber sein ungültiges Ergebnis benutzt den ausdrücklichen Ersatzwert oder
  verändert nichts. Dieses Verhalten getrennt am selben gesteuerten Wert prüfen.
- Alternative Bedingungen nur als disjunkt behandeln, wenn sie es beweisbar
  zu jedem Zeitpunkt sind. Zwei aktuelle Referenzen dürfen zur Laufzeit
  gleich werden. Beispielsweise bleibt »ist einer von [Archivcode]« neben
  »ist 12« uneindeutig; vor »ist 12« gesetzte, alternative Lesestände nicht
  als globale Modellinvarianten behandeln.
- Ein auf dem normalen Professor-Editor gespeicherter Archivcode wird zuerst
  41, dann 7. Derselbe Satz von Regeln öffnet das Notizbuch mit dem jeweils
  aktuellen Code; der alte Wert passt nicht mehr. Die Eingaben am Handy
  wieder öffnen; den identischen Export in Stock ScummVM spielen. Beide
  bestehenden Enden bleiben. Die genaue Ausdruckssyntax bleibt eine
  Folgeprüfung und zählt nicht allein wegen einer nativen Compiler-Probe.

## Getrennte Compilerprobe

Der Kontrolllauf verwendet bereits existierende Station-7-Aktionen ausschließlich
als Auslöser einer kleinen Pixelprobe. Er kompiliert veränderliche Spielwerte,
ein indiziertes Register und einfache Arithmetik in den nativen Argumentlisten.
Eine geänderte Erwartung muss die gegenteilige Farbe zeigen.

Quellen: [Grammatik, list/cargs](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_parse.y#L1434-L1447),
[Werte vor Listenlänge](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_code.c#L812-L825),
[Stock-Membership](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/script_v6.cpp#L2527-L2540),
[Stock-Auswahl](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/script_v6.cpp#L3243-L3266).

## Gesicherter nativer Kontrolllauf (08.12.)

[Actions-Artefakt](https://github.com/nauen/adventure_studio/actions/runs/47966252354/artifacts/16124374288):
2.112 Pixel für die richtige Erwartung und 2.112 Pixel für die absichtlich
falsche Erwartung in einer anderen Farbe. Der abgelegte Compilertext zeigt
einen wirklichen Spielwert (41), die wirkliche Registerlesung (zweiter Platz,
12) und Arithmetik im nativen Aufruf (z. B. 12 + 6 als Auswahlergebnis).
Diese Compilerprobe allein ist kein Studionachweis.

Sicherheitsvertrag für die Ausgabe: SCUMM berechnet alle Elemente einer
Argumentliste vor dem nativen Aufruf. Bei einer dynamischen Referenz die
tatsächliche Array-Lesung in einem gültigen Zweig halten. Kein magischer
Zahlenwert für „ungültig“: Ein echter Spielwert könnte ihm entsprechen.
Eine feste 41 muss weiterhin passen, wenn der daneben eingetragene
dynamische Platz gerade ungültig ist. Bei nummerierter Auswahl keine
Positionen entfernen oder nachrücken lassen.

## Nachweis im regulären Studio

Im bestehenden Bedingungsformular **ist einer von** lassen sich feste Zahlen,
Spielvariablen und feste oder zur Laufzeit gewählte Wertelistenplätze in
derselben Regel kombinieren. Dieselbe Auswahl gibt es in **Wert anhand einer
Auswahl setzen**. Auch der Ersatzwert kann eine Spielvariable sein.

Desktop und Handy öffneten das gespeicherte Projekt erneut. Aus beiden
Browserläufen sind Projektdatei, Export-ZIP und die darin enthaltenen ScummC-
Spielressourcen bytegleich. Genau diesen Export spielte unverändertes ScummVM:
41 war gültig, nach dem Wechsel auf 7 nicht mehr; die nummerierte Auswahl
lieferte jetzt 7. Der gültige Registerplatz lieferte 12. Ungültige Plätze
erzeugten keinen Treffer für 0 und störten den festen Code 83 nicht. Eine
ungültige Auswahl lieferte je nach aktuellem Ersatzwert −9 oder −10.
Beide bisherigen Professor-Enden bestanden.

[Desktop und Handy](https://github.com/nauen/adventure_studio/actions/runs/47971143819/artifacts/16127822624) · [Derselbe Export in ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47969940079/artifacts/16127573040) ·
[Bestehende Station-7-Aktionen und Varianten](https://github.com/nauen/adventure_studio/actions/runs/47969996000/job/147153372355)

Die gezielten Modelltests prüfen auch den unveränderten Zielwert, wenn ein
ungültiger Platz ohne Ersatz gewählt wird. Freie Ausdrücke, Escape, dynamische
Auswahl- und Zielplätze sowie ein dynamischer Listenplatz als Ersatz bleiben
separate Nachweise. Für dynamische Argumente schreibt der Export eine
Gültigkeitsprüfung um die native Auswahl; das ist kein Nachweis jedes
direkten Aufrufs von `pickOneOfDefault`.
