# Spielübersetzungen im normalen Studio bearbeiten

**Teilnachweis für den bisherigen Leuchtturm-Export.** Ein bereits
gespeicherter Sprachkatalog lässt sich direkt im Studio bearbeiten. Die
Änderungen bleiben im gemeinsamen Projekt; Autoren müssen keine externe
JSON-Datei nachbearbeiten. Das Katalogformat und die ScummC-Toolchain
bleiben unverändert.

- Eine bestehende Übersetzung öffnen oder Quell- und Zielsprachen für einen
  neuen Katalog wählen. Aus der aktuellen Story und dem zu exportierenden
  nativen Projekt die sichtbaren Texte mit vorhandenen stabilen IDs sammeln.
  Einträge nach Raum und Art finden; der unveränderte Originaltext steht
  neben den Übersetzungen. IDs sind keine Eingabe für Autoren.
- Fehlende Texte, geänderten Ausgangstext und entfallene Einträge
  unterscheiden. Übersetzungen nicht unbemerkt löschen oder aus der alten
  Story als neu übertragen. Beim Bearbeiten einer Zeile alle aktiven
  Zielsprachen in Gruppen erreichbar machen; Blättern darf keine Eingabe verlieren. Nur geänderte, vollständig ausgefüllte Zeilen in
  den Katalog übernehmen. Unbearbeitete Zeilen dürfen im Projekt fehlen.
  Der Export akzeptiert aber weiterhin nur einen vollständigen Katalog.
- Den vorhandenen v2-Projekt-Roundtrip und den normalen Sprachexport
  wiederverwenden. Vorhandene importierte Kataloge und Übersetzungen der
  anderen Story-Texte bleiben beim Speichern einer Zeile erhalten. Das seitenweise Sprachmenü gibt keine pauschale Kataloggrenze vor. Aktive Sprachliste eines vorhandenen Katalogs
  erweitern erfolgt getrennt als Entwurf. Unvollständige Zeilen gelangen
  nicht in das bisherige strikte Katalogformat.

## Nachweis

Im Leuchtturm wurden zwei deutsche Übersetzungen im normalen Studio
bearbeitet: der Objektname „Notiz am Kai“ und die Beschreibung „Das
Leuchtfeuer ist noch aus.“. Die englischen Texte und alle anderen
Katalogeinträge blieben unverändert. Frischer Desktop- und Handy-Editor
(430 px) öffneten das Projekt ohne separate Katalogdatei und exportierten
bytegleich. Im [zugehörigen GitHub-Actions-Artefakt](https://github.com/nauen/adventure_studio/actions/runs/49177859667/artifacts/16702634997)
sind beide bearbeiteten Zeichenketten im exakt gespielten Paket vorhanden.
Unverändertes ScummVM schaltete die sichtbare Sprache um, stellte nach
dem Laden deutsche Objektbeschriftung, Untertitel und Sprachausgabe wieder
her und erreichte beide bisherigen Leuchtturm-Enden. Die ursprüngliche
Zuordnung der englischen und deutschen Sprachaufnahmen blieb erhalten.

Ein neuer, noch unvollständiger Katalog kann im Projekt bleiben. Der
Modelltest weist nach, dass unübersetzte Zeilen am strengen Export-Check
nicht vorbeikommen. Einen eigenständigen Nachweis für das Erweitern eines
bestehenden Katalogs enthält der letzte Abschnitt.

Die Prüfung wurde [nach Übernahme der neuen Live-Raummeldungen erneut durchgeführt](https://github.com/nauen/adventure_studio/actions/runs/49180612844/artifacts/16704531849). Der Studio-Export ist gegenüber dem ersten bestandenen Lauf bytegleich (SHA-256 `e15e0fd74fdf6881c9170b01a1fa2225a58ca85d8db152d015d19cd2ce579642`).

Auch [nach der Sonderzeichen-Korrektur #963](https://github.com/nauen/adventure_studio/actions/runs/49183778736/artifacts/16704799068) blieb
das gesamte Browser-ZIP bytegleich zum zuvor im unveränderten ScummVM
gespielten Paket (SHA-256 `e15e0fd74fdf6881c9170b01a1fa2225a58ca85d8db152d015d19cd2ce579642`).

## 17 Sprachen im normalen Editor

Der [Abnahmelauf zu #1005](https://github.com/nauen/adventure_studio/actions/runs/49849770059/artifacts/17025570989) prüft beim Leuchtturm
Tschechisch in der ersten und Türkisch in der zweiten Editorgruppe.
Zwischen beiden wechseln, ungespeicherte Eingaben zurückholen, auf der
zweiten Seite speichern und im frisch geöffneten Projekt die Werte an
beiden Bildschirmbreiten wiederfinden. Andere Katalogzeilen, Story und
native Projektdaten bleiben unverändert. Projekt und Spiel-ZIP sind bei
1440 px und 430 px bytegleich. Gespielt wurde exakt dieser Browserexport.
Unverändertes ScummVM wählt Türkisch auf Spielmenüseite fünf, stellt die
Sprache nach Laden wieder her und erreicht beide bisherigen Enden.
Die unabhängige Abnahme des Zehn-Sprachen-Ablaufs bleibt erhalten.

## Vorhandenen Spielkatalog um eine Zielsprache erweitern

[Core, Browser und unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/49883381797/artifacts/17040990827) für [#1024](https://github.com/nauen/adventure_studio/pull/1024):
Im Leuchtturm wird Französisch zum bestehenden deutschen und englischen
Katalog hinzugefügt. Ein gemeinsames v3-Projekt hält den unvollständigen
Entwurf gesondert vom unveränderten Basiskatalog. Bei 430 px öffnet es die
bereits übersetzte Zeile erneut und lehnt den Spieleexport solange ab.
Nach Ergänzung aller 36 Zeilen führt die Aktivierung wieder zum üblichen
v2-Projekt. Alle vorhandenen Übersetzungen bleiben exakt erhalten. Die
fertigen Projekte und Spiele sind bei 1440 und 430 px jeweils bytegleich.
Unverändertes ScummVM spielt genau dieses Browser-ZIP; die Beschriftung
wechselt in Englisch, Deutsch und Französisch. Französisch bleibt nach
nativem Speichern, Neustart und Laden sichtbar. Beide bisherigen Endläufe
sind grün. Das belegt keine neuen französischen Sprachaufnahmen. Änderungen
an Ausgangstexten während eines offenen Entwurfs sind separat geprüft.

## Geänderte Ausgangstexte im offenen Sprachentwurf

[#1025](https://github.com/nauen/adventure_studio/pull/1025): Mit zwei bereits gespeicherten französischen Zeilen wird
in der normalen Leuchtturm-Oberfläche die Antwort beim Anwenden eines
Werkstattschlüssels auf den Lichtschalter geändert. Die veraltete Zeile
wird im bestehenden Katalog auf Deutsch und nach Projekt-Wiederöffnen bei
430 px im französischen Entwurf nachgeführt. Unberührte Einträge bleiben
identisch. Das Projekt behält den Entwurf und verweigert den Spieleexport
bis zur Aktivierung; beide Bildschirmbreiten liefern anschließend
[jeweils bytegleiche Projekte und Spiele](https://github.com/nauen/adventure_studio/actions/runs/49894691749/artifacts/17042224877).

[Stock ScummVM](https://github.com/nauen/adventure_studio/actions/runs/49899191123/artifacts/17046077443) prüft genau dieses Browser-ZIP (SHA-256
`b519f0b041e6cccef1986a1975026606d9d6facb23825d09da5e5361cdeb6985`): erst beim tatsächlichen Einsatz des Werkstattschlüssels
am Lichtschalter erscheint der aktualisierte englische Hinweis; der
gespeicherte Katalog enthält die geprüften englischen, deutschen und
französischen Texte. Auswahl der drei Sprachen, Wiederherstellen von
Französisch nach Speichern/Neustart/Laden und beide bisherigen Endläufe
sind nachgewiesen. Keine Aussage über ausgewechselte Tonaufnahmen oder
eine vollständige Phase-2-Abnahme.
