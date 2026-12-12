# In einem Hintergrundablauf mit temporären Werten rechnen

**Vorbereitung (2-V6).** Bei „Spielwert berechnen“ in einem normalen
Hintergrundablauf kann eine Berechnung vorhandene temporäre Werte als
beide Eingaben und als Ziel verwenden. Spielwerte und Zahlen bleiben
verfügbar. Die gleichnamige globale Variable gehört nicht zum lokalen
Ablauf. Beim Stoppen und in gewöhnlichen Interaktionen sind Werte
der laufenden Instanz nicht verfügbar.

Angaben bleiben getypte Werte. Es werden keine freien Ausdrücke oder
Skripte eingegeben. Der Export nutzt vorhandene native Rechenbefehle,
die lokalen Plätze derselben Instanz und die vorhandene Schutzregel
für Division durch null. Der normale Berechnungsweg für Spielwerte
und Tabellen bleibt unverändert.

**Abnahme:** In Station 7 zwei gleichzeitig laufenden Wartungsprüfungen
je einen Zuschlag in ihrem eigenen temporären Wert geben. Die Berechnung
im Editor auf die beiden lokalen Eingaben und das lokale Ergebnis
einstellen. Die ausdrücklich übernommenen Ergebnisse 8 und 42 erscheinen
in unverändertem ScummVM getrennt. Stopp lässt das letzte Ergebnis stehen.
Desktop und 430 px öffnen und exportieren bytegleich; die beiden
bestehenden Spielenden und der Kontrollspielstand bleiben erhalten.
