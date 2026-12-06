# Station 7: Zum tatsächlichen Gegenüber ausrichten

Im regulären Interaktionseditor „Zu einer Figur drehen“ oder „Zu einem
Raumobjekt drehen“ wählen. Die Figur richtet sich nach der aktuellen
Zielposition aus, ohne ihre eigene Position zu ändern. Der Schritt wartet
auf das Ende der nativen Drehung. Die bisherige Drehung nach Norden, Osten,
Süden oder Westen bleibt verfügbar. SCUMM v6 dreht so horizontal: Davor
einen Lauf beenden, wenn er nicht unterbrochen werden soll.

[Chrome](https://github.com/nauen/adventure_studio/actions/runs/47706713048/artifacts/16010729215) speichert die beiden Zielformen, öffnet sie auf Handy und
Desktop und exportiert das gespeicherte Spiel. Im [unveränderten
ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47706713048/artifacts/16011687269) wendet sich der Roboter der Tür zu. Bei derselben
Interaktion blickt er zur Technikerin zunächst nach Westen und nach
ihrem Seitenwechsel nach Osten. Der Wechsel der Kennfarbe zeigt den
Abschluss der Drehung an. Escape während der Pause vor der Drehung erreicht
denselben Endzustand; beide Originalenden und der Kontrollspielstand
bleiben unverändert.

- Projekt: `d285d70b548576483c67fba22ca99e4946c16fdf3cca908934f9f6c2009bce9e`
- Spiel-ZIP: `7c32c2bb6bbebe3f2cf52291695a79c262929b97d1a27caf63e85747ad3db837`
- `tentacle.000`: `e7113683519df735b0ce998eaa92635a97df98674385186c30fee7f876b63531`
- `tentacle.001`: `3aff7f761151656f5ca97910be8fbc2f8394011ef4fdc0d130146d280d219db4`

Aufgehobene Objekte und über mehrere Räume fortgesetzte Drehungen bleiben
separat zu prüfen. Dies ändert keine Produktphasen-Abnahme.
