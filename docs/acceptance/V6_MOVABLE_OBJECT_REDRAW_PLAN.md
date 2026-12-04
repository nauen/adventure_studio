# SCUMM v6: alte Objektgrafik nach dem Versetzen entfernen

Noch keine Produktabnahme. Die reguläre Studio-Datei und ihr Browser-Export
sind in [der fehlgeschlagenen Laufzeitabnahme](https://github.com/nauen/adventure_studio/actions/runs/47301081645/artifacts/15825410645)
erhalten. Im Leuchtturm wurde die Lampe sichtbar an der neuen Position
gezeichnet. Am alten Ort blieb **dasselbe Bild** erhalten. Die beiden
32×32-Pixelausschnitte sind RGB-identisch; vor dem Versetzen war der neue
Ausschnitt leer. Der Klicktest und die alten Endläufe wurden dadurch nicht
als bestanden gewertet.

## Ursache und Gegenprobe

[ScummVM 2.8.1: v6-Opcode](https://github.com/scummvm/scummvm/blob/v2.8.1/engines/scumm/script_v6.cpp)
und [Objekt-Zustand und Zeichenstreifen](https://github.com/scummvm/scummvm/blob/v2.8.1/engines/scumm/object.cpp):
drawObjectAt setzt Zustand 1 und ersetzt die Position vor dem Einreihen des
Bildes. Der reguläre Zustandsschritt markiert die Streifen der zu diesem
Zeitpunkt aktuellen Position für den Hintergrund-Neuaufbau. Hypothese:
Zustand 0 unmittelbar vor drawObjectAt markiert den alten Bereich, ohne bei
diesen zwei direkt aufeinanderfolgenden Anweisungen einen Zwischenzustand zu
authorieren. Zustand 1 und die Koordinaten bleiben unverändert.

Der Versuchs-Export benutzt exakt die vorhandene reguläre Studio-Datei.
Nur die beiden generierten Bewegungsbefehle der Lampe werden im
Versuchsstand jeweils um den vorangestellten Zustandswechsel ergänzt.
Dieser Versuch ist kein regulärer Browser-Export und wird getrennt gewertet.

## Produktabnahme

- Auf gewöhnlichem und Escape-Pfad alte Streifen vor dem jeweiligen
  Verschieben markieren; bereits explizit gesetzte spätere Zustände und
  die bisherige 8-Pixel-Rasterprüfung behalten.
- Das unveränderte Leuchtturm-Projekt mit derselben regulären gespeicherten
  Bearbeitung frisch öffnen und exakt so exportieren. Keine Skriptreparatur
  nach dem Studio-Export.
- Im unveränderten ScummVM muss das Bild nur am neuen Ort erscheinen.
  Ein Klick am alten Ort muss wirkungslos bleiben, ein Klick am neuen Ort
  muss ursprüngliches Bild und Ziel wiederherstellen. Beide vorhandenen
  Endläufe müssen weiterhin Exit 0 melden.
- Keine Aussage über alle Objektzustände oder alternative Interpreter aus
  einem einzigen Leuchtturm-Beispiel ableiten.
