# Figuren und Oberflächen mit den nativen Schattenfarben inszenieren

Eine Figur kann als Schatten über Teile der Szene laufen, ohne die
gewöhnliche Raumpalette oder die übrigen Figuren umzufärben. Die
vorhandene Aktion für Raumlicht ändert die **normale** Palette, nicht die
Tabelle für Schattenpixel.

- [Klassisches v6](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/script_v6.cpp#L1963-L1971)
  setzt mit `setRoomShadow` Faktoren und Vergleichsbereich; Kernel 108
  steuert denselben Vorgang mit anderer Argumentreihenfolge. Kernel 112
  kann einen Teil der Schattentabelle ändern. Der Suchbereich endet
  einschließlich seines letzten Platzes, der Quellbereich im Interpreter
  davor. Die reguläre UI kann beide als einschließlich darstellen.
- [Der Figuren-Renderer](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/costume.cpp#L490-L503)
  liest die Schattentabelle bei einer entsprechenden Figurenzeichnung.
  Palette und markierte Figur im normalen Inszenierungsablauf einstellen;
  keine zweite globale Farbanimation und kein Expertenmodus.
- Gezielter Nachweis: Eine bewegte Schattenfigur geht über eine
  unterschiedlich gefärbte Fläche. Im Schatten ändert sich jedes
  darunterliegende Pixel passend, daneben bleiben Raumfarbe und
  zweite normale Figur unverändert. Normale Darstellung und bisherige
  Enden nach dem Zurücksetzen prüfen. Desktop und Handy öffnen denselben
  gespeicherten Stand und liefern dieselben getesteten Exportbytes.
