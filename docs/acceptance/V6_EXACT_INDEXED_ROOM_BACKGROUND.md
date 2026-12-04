# V6-Autorenweg: Raumgrafik mit festen Palettenplätzen

Im visuellen Raumeditor kann ein deckendes indiziertes BMP oder PNG
mit seinen vorgegebenen Pixelindizes und Palettenplätzen übernommen
werden. Damit kann ein Artist die Reihenfolge beispielsweise für Wasser-
oder Lichteffekte festlegen. Der bisherige RGB-Import bleibt als
separater bequemer Weg unverändert.

Der neue Import prüft Bildgröße, vorhandene Objektfarben und transparente
Sonderpositionen. Verwendete Sprite-Palettenplätze und Index 0 können
nicht stillschweigend neu belegt werden. Eine vorgeschlagene Datei wird
zuerst angezeigt; übernommen wird nur die exakt geprüfte Kombination
aus Bild, Raum und Projekt. Beim erlaubten Wachstum nach rechts bleiben
Objektkoordinaten, Walkboxen und alte Tiefenmasken erhalten.

**Abnahme im bestehenden Leuchtturm:** Die Hafen-Palette verändert die
Reihenfolge zweier Wasserfarben, und eine neue kleine Hintergrundmarke
benutzt einen dritten genau angegebenen Platz. Eine Datei mit
abweichender geschützter Farbe wird im Editor abgelehnt. Nach der
Übernahme müssen Speichern, Wiederöffnung und verlinktes v6-Spiel
die Originalindizes behalten. Der Browserexport wird im nativen APAL
nachgemessen; im unveränderten ScummVM muss die neue Marke erscheinen,
der Himmel unverändert bleiben und beide bisherigen Endläufe bestehen.

Kein Anspruch auf frei veränderbare Objektpaletten; absichtliches
Umfärben von Actors oder Objektressourcen bleibt ein eigener Autorenweg.
