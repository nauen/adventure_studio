# Station 7: Eine eigene Spielaktion in der Aktionsleiste

**Produktabnahme offen.** Eine Autorin ergänzt „Scannen“ in der sichtbaren
Aktionsleiste. Die native Aktion hat eine eigene ID und eine eigene
Interaktion am Statuspult. Die vorhandenen Aktionen werden nicht umbenannt.

1. In der Projektübersicht eine eigene Spielaktion anlegen, platzieren,
   ihre Beschriftung prüfen und optional eine Taste wählen.
2. Im normalen Interaktionseditor „Scannen“ am Statuspult wählen und die
   auszuführende Aktion speichern. Projekt bei 430 px wieder öffnen und
   den gleichen regulären Stand ohne Handarbeit exportieren.
3. Das unveränderte ScummVM zeigt die neue Beschriftung. Mausklick und
   Tastenkürzel erreichen dieselbe neue Objektaktion; „Schließen“ bleibt
   eine getrennte Aktion. Beide bisherigen Station‑7-Endläufe und der
   Kontrollspielstand bleiben erhalten.
4. Eine zweite Aktion hat eine eigene ID. Beschriftung, Position und Taste
   lassen sich ändern, ohne Referenzen umzuhängen. Benutzte Einträge
   lassen sich nicht versehentlich löschen. Die Standardaktionen und
   bisherige Projekte ohne zusätzliche Aktionen behalten ihre Daten.

Eine [native Quellprobe in der Aktionsleiste](https://github.com/nauen/adventure_studio/actions/runs/48104342456/artifacts/16188685002)
zeigt einen zusätzlichen Eintrag, den getrennten Mausklick und die
Tasten-Ausführung mit drei verschieden beobachteten Zuständen.
Die [Gegenprobe im Bildbereich](https://github.com/nauen/adventure_studio/actions/runs/48103748338/artifacts/16187777342)
dispatcht zwar einen Klick, zeichnet dort aber kein sichtbares Verb.
Deshalb liegt diese Bedienung in der vorhandenen Aktionsleiste, nicht
unsichtbar auf dem Raum. Das sind Quellproben, keine Studio-Abnahme.

[ScummC verknüpft die nativen Verbplätze anhand der vorhandenen Ressourcen](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_ld.c#L1275-L1285).
Die UI legt kein zusätzliches Mengenlimit für eigene Aktionen fest.
Grafikvarianten, Übersetzung und dynamische Aktivierung einzelner neuer
Verben sind in dieser Abnahme noch nicht nachgewiesen.
