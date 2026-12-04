# ScummC: Farbe eines Objektbildes durch den Hintergrund ersetzen

Im visuellen Editor kann ein Bildobjekt einen **Hintergrundschlüssel**
haben. Der gewählte Wert ist ein genauer Palettenplatz, kein RGB-Wert.
„Schlüssel prüfen“ zeigt das unveränderte Objektbild und eine Vorschau
der Ersetzung für den gewählten Bildzustand. Die Vorschau verändert das
Projekt nicht. Beim Speichern bleibt das Quellbild unverändert; die
Schlüssel-Einstellung gilt wie in ScummC für alle vorhandenen Zustände.

[ScummC](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_roobj.c#L174-L202)
liest beim Kompilieren dieselbe Stelle aus dem Raumhintergrund, wenn
der exakte Pixelindex übereinstimmt. Zwei gleich aussehende
Palettenplätze bleiben getrennt. Das Ergebnis ist ein normales deckendes
Objektbild, kein beweglicher transparenter Layer und keine Änderung
der Raum-Z-Masken. Die ursprüngliche Pixeldatei und das separat
erzeugte Inventarsymbol bleiben unangetastet. Neupositionierung im
laufenden Spiel verwendet weiterhin das beim Export gefüllte Bild.

Der separate Raumparameter `trans` (TRNS) hat eine andere Wirkung und
ist nicht durch diese Objektfunktion erledigt. Hintergründe und
normale Objektzustände werden von ScummC als deckende SMAP-Streifen
kodiert. Ein TRNS-Eintrag ist allein kein Nachweis sichtbarer
Hintergrundtransparenz in Classic v6.

## Abnahme im vorhandenen Leuchtturm

Im [abgenommenen Leuchtturm](https://github.com/nauen/adventure_studio/actions/runs/47120175207/artifacts/15731214635)
das Bezugsobjekt **Hafen → Notiz** wählen. Platz 2 betrifft 196 Innenpixel,
Platz 7 hält die 60 Rahmenpixel unverändert. Im Studio zuerst prüfen,
aber noch nicht speichern; gespeicherte Projektdatei bleibt unverändert.
Danach übernehmen, frisch öffnen und aus dem normalen Studio als Spiel
exportieren. Die persistierte Spielbeschreibung unterscheidet sich nur
in diesem gesetzten Schlüssel. Das unveränderte ScummVM zeigt das
erwartete 16×16-Bild im Hafen, die ursprünglichen Rätselschritte und
beide Abschlussläufe bleiben nutzbar. Es gibt keine nachträgliche
Bild-, Byte- oder Exportreparatur.

Bis zur bestätigten Browser- und nativen Spielabnahme bleibt dieses
Paket ein Kandidat. Andere Bildzustände, gleichfarbige Palettenplätze,
verschobener Objektausschnitt und Grenzwerte haben separate
lokale Strukturtests, aber noch keinen eigenen Stock-ScummVM-Bildlauf.
