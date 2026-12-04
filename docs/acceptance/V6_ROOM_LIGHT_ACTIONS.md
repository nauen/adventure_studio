# V6-Autorenweg: Licht im laufenden Spiel verändern

**Palette bearbeiten** in den nativen Interaktionen.
Ein bestimmter Palettenplatz lässt sich direkt einfärben; ein Bereich
kann einheitlich gedimmt oder pro Rot-, Grün- und Blauanteil verändert
werden. Die typisierten Schritte überstehen den Projekt-Roundtrip und
werden im normalen sowie im Escape-Pfad zu ScummC kompiliert. Escape
übernimmt die geordneten Palettenänderungen ohne die Wartezeiten.
Im Interaktionseditor stehen die Aktionen Raumfarbe setzen,
Raumhelligkeit ändern und Raumlicht färben zur Wahl. Die Vorschau
vergleicht den Hintergrund mit seiner Originalpalette; sie simuliert
keine vorherigen Schritte, Farbzyklen oder gemeinsame Objektfarben.

[ScummC setRoomColor](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/man/functions/setRoomColor.xml),
[setRoomIntensity](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/man/functions/setRoomIntensity.xml)
und [setRoomRGBIntensity](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/man/functions/setRoomRGBIntensity.xml)
werden in der bestehenden nativen Sequenz verwendet. Im vereinbarten
klassischen v6-DOS-Profil liest die Intensitätsaktion immer die
Originalpalette und begrenzt das Ergebnis auf 252 pro Kanal;
[Stock-Interpreter](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/palette.cpp).
Eine RGB-Änderung geschieht daher nicht kumulativ auf einer zuvor
gesetzten Ersatzfarbe. Ausnahmen anderer Plattformprofile bleiben
außerhalb dieses konkreten Nachweises.

**Abnahme im vorhandenen Leuchtturm:** In der Werkstatt
für die bisher unbelegte Aktion Back2 / Pull die Hintergrundfarbe
von Platz 6 erst direkt setzen, bei einem sichtbaren Halt mit dem
Faktorsatz 128/64/255 auf RGB 60/17/180 ändern und dann gleichmäßig
abdunkeln. Am Ende wird der ursprüngliche Zustand wiederhergestellt.
Ein festes Hintergrundpixel in (180,70) zeigt die Phasen;
bei (145,87) bleibt der nicht bearbeitete Platz 11 unverändert.
[Chrome](https://github.com/nauen/adventure_studio/actions/runs/47248935169/artifacts/15798206258) belegt Vorschau, Speicherung, Wiederöffnung und
Export. In [Stock ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47249980051/artifacts/15800050630) durchlief das exakt gleiche Spiel
vier sichtbare Zustände und ließ den Kontrollpixel unverändert.
Nach Escape erschien die Originalfarbe 0,193 Sekunden nach der im
Test erfassten ersten Färbung erneut statt 6,155 Sekunden später.
Beide bisherigen Endläufe endeten mit Exitcode 0. Das gilt für
Raumfarbe und Intensität im geprüften Profil, nicht für Schatten,
Palettenwechsel oder mit anderen Farbeffekten überlagerte Sequenzen.
