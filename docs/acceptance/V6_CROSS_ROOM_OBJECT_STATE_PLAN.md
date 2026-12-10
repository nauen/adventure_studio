# Objektzustand aus einem anderen Raum für Rätsel speichern

Im normalen Auswahlfeld von „Spielzustand als Spielwert speichern“ bleiben
Objekte des aktiven Raums unverändert benannt. Für andere Räume steht der
Raumname am Objekt, damit gleichnamige Objekte auswählbar bleiben. Das
Testspiel nutzt dieselbe Auswahl. Alte unveränderte Projekte verwenden die
weiter unterstützten lokalen Bezüge.

- In Station 7 das Objekt Werkzeug des Kontrollraums an der Statuskonsole
  im Technikgang auswählen und in einen gewöhnlichen Spielwert schreiben.
- Desktop speichern, bei 430 px frisch öffnen und identisch exportieren.
- Stock ScummVM: tatsächlicher Ausgangswert 1, während die Figur schon im
  Technikgang ist und das Werkzeug im Kontrollraum liegt. Vor der Abfrage
  steht die Spielvariable auf 9. Der getrennte Testspiel-Export zeigt 9 → 1;
  der normale Export enthält keine Testmarke.
- Der normale Export besteht beide bisherigen Enden und den Kontrollspielstand.
- Eine lokale Objektdefinition nach der ersten referenzierenden Aktion muss
  kompilierbar bleiben. Unbekannte Räume oder Objekte werden abgewiesen.
