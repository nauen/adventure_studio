# Einen echten ScummC-Baufehler im Studio verstehen und beheben

**Im normalen Export belegt.** Der normale Export benutzt `scc` und `sld`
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

## Nachweis im regulären Studio

[Chrome am Desktop und bei 430 Pixeln](https://github.com/nauen/adventure_studio/actions/runs/48572330545/artifacts/16417717879) zeigt die echte Ursache
des gepinnten Compilers: `common.sch:89: syntax error`. Es erscheint
kein Download für den fehlgeschlagenen Lauf. Derselbe Projektstand
liefert nach Wahl der unveränderten Toolchain ein bytegleiches ZIP.
[Unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/48572927025/artifacts/16418732199) bestätigt aus exakt diesem Archiv, dass
die Tür ohne Schlüssel geschlossen bleibt und mit Schlüssel der
Zielraum erreichbar ist. Der Linkerfehler wurde getrennt durch einen
gezielten Test belegt; er ist keine weitere Browser-Abnahme.
