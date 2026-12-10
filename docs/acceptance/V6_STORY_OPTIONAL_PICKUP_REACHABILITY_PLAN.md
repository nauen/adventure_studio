# Viele optionale Gegenstände ohne künstlichen Story-Prüfabbruch

**Vorbereitung; nicht in `main`.** Ein aufgebauter Story-Test mit
21 unabhängig optionalen, ausdrücklich erhaltenen Inventarobjekten
bricht heute bei 100.000 Prüfzuständen ab. Die Prüfung wartet nicht
auf einen komplizierten Rätselweg; sie zählt allein die Kombinationen
optionaler Aufnahmen. Das ist eine interne Prüfgrenze, kein
SCUMM-v6-Limit und kein Beleg für ein unlösbares Spiel.

## Was sich ändern darf

Nur die Story-Prüfung arbeitet mit einer Projektion der für das Ziel
relevanten Zustandsfelder. Vom Ziel rückwärts jede Aktion mit
relevantem Effekt und alle Voraussetzungen derselben Aktion aufnehmen.
Ein verworfener Schritt schreibt danach niemals ein relevantes Feld;
ein behaltener Schritt hat sämtliche Voraussetzungen. Zwei
ursprüngliche Zustände mit verschiedenem unwichtigem Inventar haben
deshalb dasselbe erreichbare Zielverhalten. Es bleiben echte
Sackgassen, etwa ein vor dem Öffnen verlorener Schlüssel. Die Anzahl
aller Zustände bleibt eine andere Statistik und wird hier nicht
umbenannt. Validierung der Originaldaten läuft vor der Projektion.

Der tatsächlich exportierte Story- und Raumzustand bleibt
unverändert: bewusst optionale Gegenstände sind weiterhin in Räumen
vorhanden, aufnehmbar und sichtbar. Keine pauschale Anhebung der
Suchgrenze und kein Überspringen der Sackgassenprüfung. Wenn ein
wirklich relevantes Zustandsmodell die vorhandene Prüfbeschränkung
übersteigt, muss das weiterhin als nicht abgeschlossen gemeldet
werden.

## Abnahme vor Produktintegration

- Kleiner direkter Grenzfall: dieselbe Mini-Story hält zusätzlich
  24 ausdrücklich optionale Pickups. Der winning path bleibt
  identisch, und alle 25 Gegenstände sind im erzeugten Raum vorhanden.
- Viele kleine vollständig erschöpfbare Projekte vergleichen die
  bisherige und die reduzierte Prüfung: Lösbarkeit, kürzester Pfad
  und Existenz von Sackgassen stimmen überein. Falsche Daten mit
  einem unbekannten Zustandsfeld bleiben ein Fehler.
- Gemeinsam mit der separat behandelten Inventar-Linker-Kapazität
  ein tatsächlich großes Projekt im normalen Studio speichern,
  mobil öffnen und reproduzierbar exportieren. In unverändertem
  ScummVM mehr als zwanzig Objekte tatsächlich besitzen. Die
  Story-Projektion ist nicht dasselbe wie die native Inventartabelle.
