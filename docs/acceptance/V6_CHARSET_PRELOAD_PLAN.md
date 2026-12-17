# Alternative Spielschrift vorladen

**Alternative Spielschrift vorladen** im normalen Interaktionseditor wählen.
Der Schritt stellt die Schrift für später bereit. Erst **Alternative
Spielschrift verwenden** ändert das Schriftbild aktueller Meldungen.
Vorhandene Schriftwahlschritte behalten ihr Speicherformat.

## Nachweis im normalen Studio

[Vorher](https://github.com/nauen/adventure_studio/actions/runs/50162387095):
Der getrennte Vorladeschritt war nicht verfügbar.

[7 Kernprüfungen, Chrome und Stock ScummVM](https://github.com/nauen/adventure_studio/actions/runs/50162989959/job/154690659713):
Desktop und Handy (430 px) öffnen und speichern dasselbe Projekt und
erzeugen bytegleiche ZIPs. [Das verlinkte Spiel](https://github.com/nauen/adventure_studio/actions/runs/50162989959/artifacts/17167183739) lädt beim
Vorladen genau Ressource 2; im vorherigen Abschnitt sind nur die
Schriften 1 und 3 tatsächlich geladen. Ein identischer Text behält
vor und nach dem Vorladen dieselbe Pixelmaske. Die spätere Auswahl
der Alternative zeigt andere Glyphen ohne erneute Leseoperation.
Die Rückkehr zur Standard-Schrift zeigt wieder die ursprüngliche Maske.
Beide Station-7-Enden und der Kontrollspielstand sind unverändert.

Der Nachweis gilt für die alternative Projektschrift in einer nicht
überspringbaren Interaktion und den eingebauten Alternativ-Font der
Referenz. Gezieltes Freigeben bleibt getrennt.
