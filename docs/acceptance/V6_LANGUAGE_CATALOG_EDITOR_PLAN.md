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
  Zielsprachen anzeigen. Nur geänderte, vollständig ausgefüllte Zeilen in
  den Katalog übernehmen. Unbearbeitete Zeilen dürfen im Projekt fehlen.
  Der Export akzeptiert aber weiterhin nur einen vollständigen Katalog.
- Den vorhandenen v2-Projekt-Roundtrip und den normalen Sprachexport
  wiederverwenden. Vorhandene importierte Kataloge und Übersetzungen der
  anderen Story-Texte bleiben beim Speichern einer Zeile erhalten. Die
  bereits unterstützten bis zu 16 Sprachen sind kein Grund für eine
  niedrigere Editorgrenze. Aktive Sprachliste eines vorhandenen Katalogs
  erweitern bleibt ein eigener Schritt, weil unvollständige Zeilen nicht
  in das bestehende Katalogformat passen.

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
nicht vorbeikommen. Das Erweitern der aktiven Sprachliste eines
bestehenden Katalogs bleibt getrennt.

Die Prüfung wurde [nach Übernahme der neuen Live-Raummeldungen erneut durchgeführt](https://github.com/nauen/adventure_studio/actions/runs/49180612844/artifacts/16704531849). Der Studio-Export ist gegenüber dem ersten bestandenen Lauf bytegleich (SHA-256 `e15e0fd74fdf6881c9170b01a1fa2225a58ca85d8db152d015d19cd2ce579642`).

Auch [nach der Sonderzeichen-Korrektur #963](https://github.com/nauen/adventure_studio/actions/runs/49183778736/artifacts/16704799068) blieb
das gesamte Browser-ZIP bytegleich zum zuvor im unveränderten ScummVM
gespielten Paket (SHA-256 `e15e0fd74fdf6881c9170b01a1fa2225a58ca85d8db152d015d19cd2ce579642`).
