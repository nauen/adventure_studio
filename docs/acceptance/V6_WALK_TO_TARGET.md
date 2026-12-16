# Station 7: Zu einer Figur oder einem Raumobjekt laufen

Im normalen Interaktionseditor „Zu einer Figur laufen“ oder „Zu einem
Raumobjekt laufen“ wählen. Das Objekt liefert seinen nativen Anlaufpunkt.
Bei einer Figur zählt ihr tatsächlicher Aufenthaltsort, mit Abstandsversatz;
0 nutzt den nativen, breitenabhängigen Abstand. Festes Laufen zu einer
Raumkoordinate bleibt verfügbar.

[Chrome](https://github.com/nauen/adventure_studio/actions/runs/47704283686/artifacts/16011060964) erstellt die Aktionen, speichert das Projekt, öffnet
es mobil und am Desktop neu und exportiert das gespeicherte Spiel.
[Unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47704589899/artifacts/16010537918) spielt exakt diese Dateien: Dieselbe
Aktion findet den Roboter erst rechts, nach seiner Bewegung links. Ein
separater Klick führt zum Anlaufpunkt des benannten Tür-Objekts. Im
überspringbaren Ablauf erreicht die Technikerin den ursprünglichen
Anlaufpunkt, bevor der Roboter die Seite wechselt: im Normaldurchlauf,
bei Escape vor dem Laufen und bei Escape während der Bewegung.
Beide ursprünglichen Endläufe und der originale Kontrollspielstand bleiben
erhalten.

- Studio-Projekt: `fbb2f359307e63531258f8873ad4a6cef7610765e65715cf9bd1b6a88f82698b`
- Spiel-ZIP: `7cb4d258549771c5cfcc5c814cffa4dd4f45fee44568a2e2af768c2aea0ec5cd`
- `tentacle.000`: `4bcf003e1eed4949f48a522c0a8cae5a8c323600702423ad92678bac7620bf2d`
- `tentacle.001`: `8f1a3364493e1534843aab02ecc0da3c5fd6310b9c3932fed22944c1b6932486`

Der Nachweis gilt für klassische Ziele im aktuellen Raum. Automatischer
und negativer Versatz sowie dynamische Verdeckungs- und Randfälle sind
nicht Teil dieses Laufzeitnachweises. Keine Änderung der Produktphasen.
