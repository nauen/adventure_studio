# Einen echten ScummC-Baufehler im Studio verstehen und beheben

**Vorbereitung; keine Abnahme.** Der normale Export benutzt `scc` und `sld`
bereits. Bei einem fehlgeschlagenen Aufruf sah man jedoch unter Umständen
nur die Kommandozeile, nicht die Ursache des Werkzeugs. Autoren sollen den
vorhandenen Fehlerhinweis verwenden können, statt zu einem Terminal zu wechseln.

- Der reguläre Export zeigt den Namen des fehlgeschlagenen Werkzeugs
  und dessen vorhandene Diagnose (einschließlich Datei und Zeile, sofern
  der Compiler sie liefert). Temporäre Studio-Pfade werden gekürzt.
  Falls das Werkzeug keine Ursache ausgibt, wird keine erfunden.
- Nicht früher oder teilweise veröffentlichen: Der fehlgeschlagene
  Build hinterlässt kein neues ZIP. Der saubere Neuversuch funktioniert
  über dieselbe normale Bedienung.
- Beim Browser-Test einen separaten Klon der echten gepinnten Toolchain
  mit absichtlich ungültiger Zeile in der Include-Datei wählen. Der
  Projektstand bleibt gleich. Am Desktop und im 430-Pixel-Editor die
  echte Compilerursache erwarten. Danach die unveränderte Toolchain
  wählen; dieselbe Eingabe exportiert an beiden Breiten bytegleich.
  Zusätzlich testen, dass ein Linkerfehler korrekt benannt wird und kein
  Teilarchiv entsteht. Kein Ersatz für die spätere Paket-/Release-Abnahme.
