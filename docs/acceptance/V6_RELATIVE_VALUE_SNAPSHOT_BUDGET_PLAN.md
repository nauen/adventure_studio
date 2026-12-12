# Viele gesetzte Spielwerte in einer überspringbaren Interaktion ändern

Eine größere Rätselaktion kann
mehr als acht Werte initialisieren, danach verändern und einen
Wartepunkt überspringen. Die gespeicherten Werte, mit denen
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

## Nachweis im regulären Studio

[Browser und unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/48962018394/artifacts/16611564945):
Escape im normalen Interaktionseditor für dieselbe Rätselaktion
aktiviert, gespeichert und am Handy erneut geöffnet.
Die beiden normalen Exporte sind bytegleich
(SHA-256 `9ba3eca496a67eae3421e4064b0b74e191d513005e727aefd68b4163b4f5ad43`).

Im Spiel stimmen alle zwölf gesetzten und anschließend veränderten
Werte sowohl im normalen Ablauf als auch nach Escape. Der
zusätzliche, anfangs tatsächlich vorhandene Zähler wird in beiden
Fällen genau einmal erhöht (41 → 44). Beide Station-7-Referenzenden
und der Kontrollspielstand bleiben erhalten.
