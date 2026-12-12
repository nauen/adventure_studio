# In einem Hintergrundablauf mit temporären Werten rechnen

**Umgesetzt und geprüft (Teilnachweis für 2-V6).** Bei „Spielwert berechnen“ in einem normalen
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

## Nachweis im regulären Studio

[Browser und unverändertes ScummVM][beleg], Actions 49030354411,
Job 150812619713 am produktiven Berechnungsstand `b574f78`. Im normalen
Station-7-Ablauf beide Eingaben und das Ziel auf temporäre Werte gestellt.
Die bearbeitete Projektdatei bleibt bei 430 px bytegleich, ebenso der
Spiel-ZIP-Export (SHA-256
`dad3af9ad1994a0b3bb00ad31c24d1aa179b5344c2a53b0decde56ea02d87619`).

Zwei überlappende Aufrufe wählen unterschiedliche Ausgangswerte und
geben nach dem Wartepunkt **8** bzw. **42** in denselben ausdrücklich
gewählten Spielwert aus. Sie überschreiben nicht den lokalen Wert der
jeweils anderen Instanz. Beim Stoppen zweier später gestarteter
Instanzen bleibt 42 erhalten. Beide bisherigen Enden und der
Kontrollspielstand bleiben unverändert.

Keine Behauptung über freie Ausdrücke, beliebige lokale Typen oder
zusätzliche Rechenoperatoren.

[beleg]: https://github.com/nauen/adventure_studio/actions/runs/49030354411/artifacts/16641440792
