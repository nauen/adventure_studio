# In einer Interaktion mehrere Rätselwege anbieten

**Teilfähigkeit für 2-V6, bestanden.** In den Wertentscheidungen
eines normalen Interaktionsablaufs „Nach Spielwert verzweigen“ wählen.
Mehrere Fälle und „Sonst“ erhalten ihre eigenen normalen Aktionen,
ohne den Rest des Ablaufs zu vervielfältigen. Ein absichtlich leerer
Treffer überspringt „Sonst“. Der folgende gemeinsame Schritt bleibt.

Der Auswahlwert wird am Entscheidungspunkt geprüft. Ändert sich der Wert während der Wartezeit des gewählten Wegs,
setzt Escape nur die
noch ausstehenden Schritte dieses Wegs fort. Die Entscheidung wird nicht
noch einmal getroffen. Beim Überspringen vor der Entscheidung nutzt der
Ablauf den zu diesem Zeitpunkt aktuellen Wert. Kein Expertenmodus und
keine Fallverkettung.

**Abnahme:** Station 7 mit normalem und übersprungenem Ablauf, passendem
und nicht passendem Wert sowie absichtlich leerem Treffer. Im regulären
Editor anlegen und bei 430 px wieder öffnen, bytegleicher Spiel-ZIP-Export
und tatsächliche Pfade in unverändertem ScummVM. Beide bisherigen
Spielenden und der Kontrollspielstand bleiben erhalten.

## Nachweis im regulären Studio

[Browser und unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/49041876444/artifacts/16645189523). Fälle 1 und 2
sowie „Sonst“ im normalen Interaktionseditor anlegen; bei 430 Pixeln
erneut öffnen und speichern. Beide Projekte und beide Spiel-ZIPs
sind jeweils bytegleich. ZIP-SHA256:
`7152a96c2239c8759056b5cebec50e7edf7a01bafe8258d29148807c4af936fb`.

In Station 7 lieferte Fall 1 den Wert 11, „Sonst“ den Wert 20 und
der leere Fall 2 behielt den Wert 0. Der gemeinsame Folgeschritt
lief jedes Mal. Escape vor, während und nach dem gewählten Fall
erreichte dieselbe beabsichtigte Folge, auch wenn sich der Auswahlwert
während des Wartens änderte. Beide bisherigen Enden und der
unveränderte Kontrollspielstand sind belegt. 2-V6 bleibt offen.
