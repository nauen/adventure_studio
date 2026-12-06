# Station 7: Ein Rätsel hängt an einer festen Stelle im Raum

**Nur Abnahmevorbereitung.** Neben Figur und Raumobjekt ist
„Raumpunkt“ eine Auswahl im normalen Bedingungseditor. Zwei
als X/Y beschriftete Felder zeigen Weltkoordinaten relativ zum
Raum, nicht zum Bildschirmausschnitt; Koordinaten außerhalb des
Raums dürfen nicht gespeichert werden. Keine Befehle, Kennungen
oder andere Syntax im Formular. Die Zahlen gehören zur Bedingung
und erscheinen nach Speichern, Export und erneutem Öffnen wieder.

Im vorhandenen Statusfeld der Servicekammer wählt der Autor für
Technikerin → Raumpunkt (80,130) zwei sichtbare Marker: „bis 48“
und „mehr als 48“. Die Technikerin startet bei (32,85).
Der Abstand beträgt genau **48** und nicht den euklidischen
Wert (etwa 66). Zweites Auslösen bei (32,81) liefert **49**,
drittes Auslösen nach Rückkehr zu (32,85) wieder **48**.
Dadurch sind eine Messung nur in X, ein fälschlich pixelgerundeter
Grenzwert und ein falscher Vergleich jeweils erkennbar. Beim
Zurücksetzen muss die andere Markerfarbe erscheinen. Beide bisherigen
Endläufe und der alte Speicherstand bleiben als Regression erhalten.

Der Browser verfasst und speichert das Projekt regulär, öffnet es
mobil und am Desktop neu und exportiert genau diesen Download.
Der Stock-ScummVM-Test nimmt dieses ZIP unverändert. Kein JSON-Eingriff.
Für diese Auswahl ist ScummC `getDistObjPt` (0xC6) vorgesehen.
Punkt–Punkt (0xC7) ist separat und wird hier nicht beansprucht.
