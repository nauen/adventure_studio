# ST06: Eine bewegte Szene in Station 7 im Studio inszenieren

Vorbereitung für Phase 3; ersetzt nicht die laufende Leuchtturm-Abnahme.
Ausgangspunkt ist die vorhandene Evakuierungsvorbereitung am
`Airlock / EvacuationPanel / Push`. Der bestehende spielbare Ablauf und
seine zwei Abschlusswege bleiben Abnahmegrundlage.

## Autorenschritt

Die echte Station im Studio öffnen. Die Evakuierungsvorbereitung in einer
visuellen Timeline mit getrennter Ansicht für Kamera, Figuren, Ton,
Wartebedingungen und Spielzustand bearbeiten. Dabei einen sichtbaren
Kameraschwenk von 480 auf 464 ändern. Die Laufbewegung der Pilotin,
ihr Signal, Soundeffekt und Musikübergang bleiben sichtbar beziehungsweise
hörbar. Die oberste Reihenfolge spiegelt das SCUMM-Skript wider:
Start eines Actors oder Sounds blockiert nicht automatisch; Warteaktionen
sind ausdrücklich sichtbar. Keine erfundenen Zeitpositionen für Bedingungen,
die erst zur Laufzeit eintreten.

Die Datei normal speichern und wieder öffnen. Danach aus dem Studio
exportieren und genau den Download in unverändertem ScummVM prüfen. Der
normale Ablauf muss den neuen Schwenk zeigen, Escape darf diesen Zwischenschritt
überspringen. Beide Wege müssen bei derselben Kamera-Rückkehr, derselben
Pilotinnen-Position, gestoppten Audio-Cues und gesetztem
`EvacuationReady` dieselbe vorhandene Rettungskapsel und dasselbe Ende erreichen.

## Vorbereitung und bestehende Belege

- `studio_cinematics.timeline_cues` ordnet die vorhandenen typisierten
  Actions auf Spuren ein, ohne Reihenfolge, Datenmodell oder Export zu ändern.
- `test_studio_cinematics.py` prüft die Spuransicht am echten Projekt und
  ersetzt den Kameraschwenk über den bestehenden Studio-Dienst. Er belegt
  den gespeicherten Zustand und den unveränderten Skip-Commit im erzeugten
  Quelltext. Er ist **kein Browser- oder ScummVM-Nachweis für ST06**.
- `scumm_station_probe.evacuation_camera` kann die tatsächliche
  Kameraposition aus der 640-Pixel-Kulisse messen. Audio- und Skipschritte
  sind in der ST04/ST05-Regression vorhanden. Für ST06 die beobachtete
  Position des geänderten Schwenks explizit verlangen und den Rückweg
  unverändert verifizieren; nicht nur Screenshots oder den Compilerstatus
  auswerten.
