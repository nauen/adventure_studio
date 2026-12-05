# Leuchtturm: Ein Rätsel reagiert auf die tatsächliche Anklickbarkeit

Teilnachweis für **2-V6**. Im normalen Interaktionseditor kann eine
Variante auf eine tatsächlich gesetzte Objektklasse reagieren. Für die
häufige Klasse 32 heißen die Optionen „anklickbar“ und „unanklickbar“.
Andere native und spielinterne Klassen verwenden dieselben Nummern
1–32 wie die bestehenden Aktionen zum Setzen/Entfernen.

[ScummC isObjectOfClass](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L203-L208)
liest die vorhandenen Klassen. In
[ScummVM](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/script_v6.cpp#L1168-L1187)
ist Bit 7 in der Klassenliste „muss gesetzt sein“; ohne dieses Bit
heißt „darf nicht gesetzt sein“. Keine separate Spielvariable,
keine Nutzung des Bild- bzw. Öffnungszustands als Stellvertreter.

Im Lampenraum setzt und entfernt die Lampenabdeckung die tatsächliche
Sperre des Lichtschalters. Der Rückweg meldet die beiden Klassenvarianten,
ohne den Raum zu wechseln. Die bisherige Lichtschalter-Interaktion bewegt
die Lampe vorher und nachher, während der Sperre aber nicht. Regulär
speichern, erneut öffnen und das identische Spiel in Stock ScummVM prüfen.
Beide ursprünglichen Endläufe bleiben bestehen. Kombinierte Klassenlisten
und native Sonderobjekte separat nachweisen; dieser Pfad fragt eine lokale
Objektklasse ab.

## Abnahme 05.12.2026

[Chrome: Anlegen, Speichern, Öffnen und Export](https://github.com/nauen/adventure_studio/actions/runs/47485632859/artifacts/15918597515)
und [unverändertes ScummVM: derselbe Export](https://github.com/nauen/adventure_studio/actions/runs/47485632859/artifacts/15918023904)
bestanden. Der Schalter bewegt die Lampenabdeckung vor und nach der Sperre,
während der Sperre bleibt sie stehen. Der Rückweg meldet jeweils genau die
zutreffende Klasse. Beide bisherigen Endläufe bestanden.
