# Tatsächlichen Spielzustand für den weiteren Ablauf speichern

Vorbereitung für SCUMM v6: Ein normaler Interaktionsschritt schreibt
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
