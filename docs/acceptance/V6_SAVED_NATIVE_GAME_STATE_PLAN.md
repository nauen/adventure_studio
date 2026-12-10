# Tatsächlichen Spielzustand für den weiteren Ablauf speichern

Für SCUMM v6 schreibt ein normaler Interaktionsschritt
wahlweise den aktuellen Zustand eines Objekts im Raum oder den
tatsächlichen Inventarbestand einer Figur in einen Spielwert. Derselbe
Schritt bedient beide Quellen. Kein Testspiel und keine manuell
synchronisierte Ersatzvariable sind dafür im fertigen Spiel nötig.

- Im regulären Editor zwei Quellen in Station 7 nach ihren sichtbaren
  Namen auswählen und auf zwei gewöhnliche Spielwerte legen.
- Desktop speichern und bei 430 px frisch öffnen. Beide regulären
  Exporte müssen identisch sein; sie enthalten keinen Testmarker.
- Station 7 setzt getrennte Ausgangswerte, nimmt das Relais auf und
  übergibt es dem Roboter. Die neuen Schritte fragen erst danach den
  Spielzustand ab. Stock ScummVM muss aus zuvor gespeicherten
  Kontrollwerten 9/9 die gemessenen Spielwerte 0/1 machen. Ein separater
  Diagnoseexport dient nur als Beobachtung, nicht als Autorenweg.
- Beide regulären Spielenden und Kontrollspielstand bleiben erhalten.
  Raumübergreifende Objektbezüge werden separat gegen die native
  Ressourcenauflösung belegt, nicht als Engine-Grenze behauptet.

## Nachweis im regulären Studio

[Der Browser- und ScummVM-Lauf](https://github.com/nauen/adventure_studio/actions/runs/48626516898/artifacts/16446392799) enthält das regulär bearbeitete
Projekt, den Desktop- und Handy-Export sowie die getrennten Laufzeitberichte.
Beide normalen Archive haben SHA-256
`0f649f9aea3b2fd34affb3375a773f207d35a59efbc48633cf76bb1610b6fa40`
und enthalten keinen Testmarker. Im unveränderten ScummVM liest Station 7 den
gespeicherten Objektzustand 9 → 0 und die gespeicherte Inventaranzahl des
Wartungsroboters 9 → 1. Andere Interaktionen lösen die Messung nicht aus;
das Spiel lässt sich nach der Warteposition normal fortsetzen. Beide
bestehenden Enden und der Kontrollspielstand des normalen Exports sind belegt.
Damit wird keine weitere formale Produktabnahme geschlossen.
