# Professor: unregelmäßige Archivcodes sicher übersetzen

Ein Archivfach kann seine Kennnummer nicht immer als Platznummer verwenden:
Die drei Fächer sollen die Kennnummern 41, 7 und 83 in ihrer tatsächlichen
Reihenfolge liefern. Wird in der Szene ein nicht existierendes Fach
gewählt, soll die Folge auf einen ausdrücklich gewählten Hinweiszustand
ausweichen. Andernfalls soll nur einer der drei tatsächlich
ausgegebenen Codes die Freigabe am Lesegerät auslösen. Derselbe
Baukasten soll auch ohne Ausweichwert gültig begrenzte Werte nutzbar machen.

## Zwei zusammenhängende Autorenschritte

- Im vorhandenen Spielwert-Editor als Quelle „Wert anhand einer Auswahl“
  anbieten. Äußere Platznummern bleiben wie in der Werteliste ab 1;
  der Compiler übersetzt nur einmal auf den nativen Index ab 0.
  Die Reihenfolge der Werte ist Teil des Projekts. Der optionale
  Ausweichwert ist kein versteckter Vorgabewert.
- In der vorhandenen Vergleichsbedingung „ist einer von“ anbieten; Werte
  als sichtbare Zeilen bearbeiten. Dafür keine drei separaten
  Interaktionsvarianten und keinen Expertenmodus. Erst prüfen, ob sich
  das bestehende Zahlen-/Listeneditor-Muster direkt wiederverwenden lässt.

## Native Grenzen, keine UI-Quoten

[ScummC-Quellliste: pickOneOf und pickOneOfDefault](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L903-L908)
und [isAnyOf](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L745-L748)
verwenden eine Inline-Werteliste, keine bereits gespeicherte Spielwerteliste.
Die [v6-Auswahl](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/script_v6.cpp#L3243-L3266)
ist deterministisch, weder Zufall noch Gewichtung. Ohne Ausweichwert
muss der Export vor dem Aufruf ausdrücklich (0 ≤ Index < Anzahl)
prüfen und bei einer ungültigen Auswahl den Zielwert in Ruhe lassen.
Der Ausweich-Opcode entscheidet selbst. Die v6-Handler puffern 100 Werte;
[ScummVM weist bei 101 Listeneinträgen den Aufruf zurück](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/script_v6.cpp#L466-L480).
Keine niedrigere UI-Quote festschreiben.

## Kleine Gegenprobe im bestehenden Professor-Spiel

| Auswahl im Studio-Export | Ohne Ausweichwert (vorher 12) | Mit Ausweichwert −9 | „ist einer von 41, 7, 83“ |
| --- | ---: | ---: | --- |
| 1 | 41 | 41 | Ja |
| 2 | 7 | 7 | Ja |
| 3 | 83 | 83 | Ja |
| 0 oder 4 | 12 | −9 | Nein |

Die vier unterschiedlichen Ergebnisse durch vorhandene benannte Hinweise
statt durch ein neues Testspiel beobachten. Datei am Handy öffnen und
denselben Export bytegleich spielen. Mindestens einen gültigen und einen
Ausweichwert speichern und laden; beide ursprünglichen Enden bleiben
gleich. Escape bei vorangegangener Änderung des Auswahlwerts aus derselben
Folge gesondert prüfen, nicht stillschweigend einen alten Wert übernehmen.
Diese Vorbereitung zählt keine der drei Funktionen als umgesetzt oder
nachgewiesen.

## Native Vorprüfung und nächste Prüfstufe

[Unverändertes ScummVM, Compiler-Vorprüfung](https://github.com/nauen/adventure_studio/actions/runs/47942732132/artifacts/16113159237): Die drei Opcodes liefern die oben erwarteten Werte. 100 Inline-Zahlen waren im nativen Aufruf nutzbar. Die bewusst falsche Gegenprobe zeigte die andere Prüffarbe. Das ist noch kein Studio-Nachweis.

Die Archivwert-Aktion wird zuerst im Professor-Export geprüft. Die nachfolgende Bedingung muss den vorhandenen Schutz gegen überlappende Varianten übernehmen: Die Menge {41, 7, 83} ist disjunkt zu Gleichheit mit 12, aber nicht mit Gleichheit zu 7 oder einem Bereich, der 41 umfasst. Doppelte Einträge ändern die Bedeutung nicht. Für variable Listenpositionen gilt dieselbe getrennte Indexprüfung wie bei vorhandenen Spielwertvergleichen; ungültige Verweise sind keine Treffer. Diese Fälle als kleine Modell-/Compiler-Gegenproben neben dem Editor- und Spieltest festhalten.

## Vorbereitete Professor-Fixture für „ist einer von“

[`professor_archive_membership_fixture.py`](../../tests/professor_archive_membership_fixture.py)
bereitet nur die Eingaben über vorhandene Studio-Dienste vor. Die neue
Bedingung selbst wird erst im normalen Editor angelegt: am Notizbuch auf
„Ansehen“ sowohl „Code ist einer von 41 / 7 / 83“ für „ARCHIV OFFEN“
als auch „Code ist 12“ für „ERSATZABTEIL“. Zuerst 41, 7, 83 und den
unabhängigen Sonderweg 12 spielen, dann −9 ohne Hinweis prüfen. Auf einem
anderen regulären Panelverb denselben Vergleich mit dem dynamischen
Platz aus „Archivregister“ anlegen. Bei Platz 1 sieht man den Hinweis, bei
Platz 2 nicht; Platz 0 und 3 dürfen keinen Wert aus einem Nachbarplatz
lesen. Vor beiden Negativfällen wieder einen Treffer auslösen, damit ein
veraltetes Ergebnis auffällt. Nach dem Wiederöffnen beide Bedingungstypen
sichtbar prüfen. Browser und natives Spiel nutzen dasselbe ZIP; 12 und
die bisherigen Enden müssen unverändert erreichbar bleiben.

[Separater nativer Vergleichsnachweis](https://github.com/nauen/adventure_studio/actions/runs/47952193726/artifacts/16120300021):
1 und 100 treffen in derselben 100-Werte-Liste, 101 nicht. Eine
doppelte negative Zahl und die Null als einziger Wert treffen.
Die bewusst invertierte Abwesenheitsprüfung zeigte die Gegenfarbe.
Das belegt den Laufzeitvertrag, nicht die Studio-Bedingung.

Für die Überlappungsprüfung denselben Wertschlüssel und dieselben
Indexgrenzen wie bei normalen Gleichheitsvergleichen verwenden.
Eine Mitgliedsmenge besteht dort aus der Vereinigung einzelner
Werte; sie darf nicht zur durchgehenden Spanne 7–83 verbreitert werden.
Sind beide Varianten an dieselbe dynamische Listenposition gebunden,
gehören die Positionsgrenzen in jede Teilregion. Die Compilerprüfung
der Position bleibt ein eigener Schutzblock vor dem Zugriff.

## Kompakte Gültigkeitsbereiche für mehrere normale Bedingungen

Erlaubte Werte einer Variablen als Vereinigung disjunkter Intervalle
speichern, getrennt von anderen Variablen. Benachbarte Werte dürfen in
einem Intervall liegen; Lücken wie die 12 zwischen 7 und 41 bleiben frei.
Bei UND nur gemeinsame Felder schneiden, nicht die Kombination aller
Werte verschiedener Variablen erzeugen. Damit bleiben auch zwei
unabhängige Listen mit je 100 Werten ohne künstliche UI-Grenze prüfbar.
ODER behält getrennte Zweige. Die Positionsgrenzen eines dynamischen
Listenplatzes gehören als eigenes Feld zum gleichen Zweig.

Der vorbereitete Helfer hat drei isolierte Prüfungen bestanden.
Zusätzlich stimmten 16.129 Paare aus einer kleinen endlichen Domäne
mit der direkten exakten Mengenschnitt-Vergleichsrechnung überein.
Der Helfer ist noch nicht mit dem Studio-Formular oder Export verbunden.

## Leere Listen sind im Zielprofil zulässig

[Quellgrammatik](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_parse.y#L1785-L1799)
und [Codegenerator](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_code.c#L812-L825)
lassen null Werte zu. Die [native Gegenprobe](https://github.com/nauen/adventure_studio/actions/runs/47961718024/artifacts/16124520958)
zeigt: Die leere Auswahl mit Ersatzwert ergibt den Ersatzwert;
die leere Vergleichsliste trifft nie. Bei leerer Auswahl ohne Ersatzwert
den Zielwert unverändert lassen und keinen nativen Arrayzugriff aufrufen.
Der leere Vergleichszweig kann sich mit keinem anderen überschneiden.
Der ergänzte RED-Test beschreibt das normale Speichern und den Export;
er ist keine Studio-Abnahme.

## Formulardetails für die nächste Autorenabnahme

- In der vorhandenen Zeile zuerst links einen Spielwert oder Wertelistenplatz
  wählen. Dann **ist einer von** im normalen Vergleich. Nur bei diesem
  Vergleich erscheint die mehrzeilige Zahlenliste an der Stelle der
  bisherigen rechten Zahl. Andernfalls bleiben Zahl und vergleichbarer
  Spielwert wie vorher. Dieselbe Regel gilt für die zweite oder weitere Zeile;
  kein abweichender Schalter, kein Expertenmodus.
- Sichtbarer Hinweis: „Eine ganze Zahl pro Zeile. Leer bedeutet: kein
  Treffer.“ Bei erneutem Öffnen darf leere Liste weder als fehlender Entwurf
  gelesen werden noch eine vorher erfasste Zahl zurückholen. Ein Wechsel weg
  von „ist einer von“ darf keine Liste als rechte Zahl speichern.
- Für spätere Ausdrucksvarianten lässt der Compiler Werte aus Variablen in
  Inline-Listen zu. Sie sind von **dynamischem linken Listenplatz** zu
  unterscheiden. In der ersten begrenzten Abnahme bewusst getrennt führen;
  die Zahleneingabe ist kein Skriptfeld.
