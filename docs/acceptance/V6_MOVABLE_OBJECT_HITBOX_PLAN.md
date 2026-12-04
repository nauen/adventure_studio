# Bewegtes Objekt und Klickziel am Leuchtturm

**Vorbereitung, keine Abnahme.** Der vorhandene Schritt „Objekt versetzen“
führt `drawObjectAt` auf dem nativen 8-Pixel-Raster aus. Matrix O03 prüft
den Export bereits, aber die verschobene Bildposition und das
verschobene Klickziel wurden noch nicht gemeinsam im Spiel nachgewiesen.

Der bereits abgenommene Leuchtturm liefert einen einfachen Prüffall.
Im LanternRoom versetzt ein freies Open am LightSwitch die vorhandene
LampCover von (160,64) nach (104,64); ein freies Open am verschobenen
LampCover stellt sie wieder zurück. Bild vorher und danach messen.
Ein Klick mit Open auf der alten Position darf nichts zurücksetzen;
ein Klick auf der neuen Position muss es tun. Der Versuch läuft vor
der regulären Bedienung des Lichtschalters. Push und Pull des
Lichtschalters und beide alten Enden bleiben unverändert.

Der vorbereitete Test verwendet exakt die zuvor bestätigte Originaldatei,
legt nur die beiden freien Abläufe über dieselbe Studio-Autorenlogik an
und prüft unveränderte alte Projektdaten und beide SCC-Koordinaten.
Ein späterer Test muss die Bedienung im Browser und die tatsächliche
Hitbox in unverändertem ScummVM prüfen. Kein neuer Produktcode nötig,
solange diese bestehende Bedienung den Nachweis besteht.
