# Laufende Position einer Spielaktion als Spielwert speichern

Mit dem normalen Interaktionswerkzeug eine vorhandene Spielaktion, ihren
X-Anker oder ihre Y-Oberkante und ein Ziel (Variable oder Listenplatz)
wählen. Die Position kommt aus der nativen Aktionsleiste, nicht aus
der gespeicherten Standardposition im Studio. Eine verfügbare und
eine veränderte Belegung müssen unterschiedliche Spielwerte ergeben.

## Native Grenzen

[ScummC v6](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L890-L894)
stellt zwei Abfragen bereit. [ScummVM](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp#L3359-L3366)
liest X/Y des aktiven Verb-Slots; ohne aktiven Platz liefert
[die Suche](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/verbs.cpp#L1266-L1274)
Slot 0. Ein ausgeblendeter, aber weiter zugewiesener Slot ist nicht
das gleiche wie ein entfernter Platz. X ist der native Anker:
[bei zentriertem Text](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/verbs.cpp#L997-L1008)
ist er nicht die linke sichtbare Textkante. Keine freie Codeeingabe und
keine Nachstellung der Engine-Geometrie im Compiler. Engine-Ereignisse,
die eine Abfrage nicht wirklich ausführen, dürfen keine Werte erfinden.

## Kleiner End-to-End-Zeuge

- Zwei gewöhnliche Aktionen in der Leiste von Station 7: Scannen
  (75,192) und Messen (152,184). Vier Abfragen am Statuspanel anlegen;
  auf Desktop speichern und auf Mobil bei 430 px wieder öffnen.
- Bytegleichen Export im unveränderten ScummVM öffnen. Zuerst müssen
  beide Positionen stimmen. Dann „Scannen“ aus der Leiste entfernen;
  die frühere Anzeige wird erst nach neuer Abfrage durch die Meldung
  für den leeren Platz ersetzt. Messen muss dieselben X/Y liefern.
  Nach Wiedereinsetzen entspricht die Anzeige erneut dem Original.
- Beim Entfernen und Wiedereinsetzen die vier vorherigen Werte durch
  einen eindeutigen Negativwert ersetzen, damit Caching oder ein
  übersprungener nativer Lesezugriff nicht versehentlich bestehen.
  Beide ursprünglichen Enden und der Kontrollspielstand bleiben
  Teil des Tests. Bis zum Lauf gilt der Nullwert als zu prüfende
  Erwartung, nicht als Nachweis.

## Nachweis im regulären Studio

Station 7 liest beide gewählten Positionen im verlinkten Spiel. Nach
Entfernen und erneutem Lesen zeigt die Meldung für „Scannen“ den
leeren Platz (0,0), während „Messen“ unverändert bleibt.
Wiedereinsetzen stellt die erste Position wieder her.

Der [Laufnachweis](https://github.com/nauen/adventure_studio/actions/runs/48479000074/artifacts/16369053949) enthält das gespeicherte Projekt, die bytegleichen
Desktop-/Handy-Exporte und die Wiedergabe in unverändertem ScummVM.
Beide bisherigen Enden und der Kontrollspielstand bleiben erhalten.
