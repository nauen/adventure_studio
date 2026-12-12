# Viele gesetzte Spielwerte in einer überspringbaren Interaktion ändern

**Vorbereitung, keine Spielabnahme.** Eine größere Rätselaktion soll
mehr als acht Werte initialisieren, danach verändern und einen
Wartepunkt überspringen können. Die gespeicherten Werte, mit denen
sie ausdrücklich anfängt, brauchen beim Überspringen keinen
separaten Platz für den Wert vor der Interaktion.

Die beobachtete Ablehnung zählte auch Werte, für die der Compiler
beim Überspringen den ausdrücklich gesetzten Wert verwendet. Der
Compiler reservierte zudem unnötige Variablen für diese Werte.
Die gemeinsame Berechnung berücksichtigt nur Werte, die ohne
absolute Zuweisung verändert werden. Ein wirklich vorhandener
Ausgangswert bleibt erhalten; der vorhandene Schutz für mitgeführte
Ausgangswerte wird hier nicht verstellt oder als native Acht-Grenze
ausgegeben.

**Reproduziert:** 12 initialisierte und anschließend veränderte
Werte plus ein nur relativ geänderter Zähler wurden beim Aktivieren
von Escape vom Studio abgewiesen. Die korrigierte Modell- und
Compilerprobe akzeptiert sie, emittiert nur den notwendigen
Ausgangswert und zeigt sämtliche Sollwerte im nativen Escape-Zweig.
Der bestehende Test für uninitialisierte relative Werte bleibt grün.

**Nächster Nachweis:** in Station 7 eine größere Prüfroutine im
normalen Interaktionseditor öffnen, Escape aktivieren, am Desktop
und Handy erneut öffnen und bytegleich exportieren. Im
unveränderten ScummVM denselben endgültigen Stand einmal nach dem
Wartepunkt und einmal nach Escape messen: alle gesetzten Sollwerte
und den vorhandenen Zähler, den es genau einmal erhöht.
Beide Referenzenden und der Kontrollspielstand bleiben erhalten.
