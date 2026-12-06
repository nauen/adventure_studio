# Station 7: Zwei Figuren stehen vor oder hintereinander

**Vorbereitung für 2-V6, keine Abnahme.** Am Servicefeld sollen zwei
Figuren am selben Ort zeigen können, wer gerade im Vordergrund steht.
Die Szene soll dazu nicht ihre Laufwege, Koordinaten, Kostüme oder
Verdeckung durch die Raumgrafik verändern.

- [ScummC `setActorLayer`](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h)
  schreibt über [`SO_ACTOR_DEPTH`](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/script_v6.cpp#L2145-L2147)
  die Figurenebene. [Die Sortierung im Interpreter](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/actor.cpp#L2232-L2293)
  unterscheidet den DOTT-kompatiblen Pfad vom Originalprofil Sam & Max.
  Die Wirkung für unsere exportierten Spiele muss der gewählte
  Stock-ScummVM-Pfad zeigen; daraus keine Zusage für Sam & Max ableiten.
- In einer regulären Interaktion eine Figur und ihre Zeichenreihenfolge
  auswählen, mit verständlicher Normalstellung für die Sortierung nach
  Bodenhöhe. Keine Z-Maske dafür umdeuten. Nativ begründete Eingabewerte
  statt eines Beispieldaten-Limits; kein Expertenmodus.
- Gezielter Nachweis: Eine zweifarbige Überdeckung bei unveränderten
  Figurenpositionen wechselt von A vor B zu B vor A und auf die
  ursprüngliche Reihenfolge zurück. Die Randpixel und ein Raum-Maskenpixel
  bleiben gleich. Die Zielrolle separat testen, statt beide Figuren zu
  verschieben. Weder ein neuer Screenshot außerhalb des Spiels noch
  eine Farbänderung allein ist ein Laufzeitnachweis.
- Normale Studio-Bedienung, Speichern, Öffnen und Export auf derselben
  Datei. Unverändertes ScummVM: Reihenfolge tatsächlich sichtbar,
  gegebenenfalls nötige Neuzeichnung ohne Ersatzaktion prüfen; beide
  bisherigen Station-Enden und den Kontrollspielstand erhalten.
- `getActorLayer` ist ein eigener Leseweg. Aus dieser Probe weder
  eine auslesbare Rätselbedingung noch sämtliche Profile als bestätigt
  führen.

## Nativer Vorversuch im vereinbarten DOTT-Profil

[Unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47651566041/artifacts/15988532779)
zeigt den Wechsel bei bereits überlappenden Figuren, ohne sie während des
Wechsels zu versetzen: 676 orange und 1280 blaue sichtbare Pixel zuerst,
danach 1280 orange und 688 blaue, nach Rückkehr zu Ebene 0 exakt der
ursprüngliche Pixelbefund. Der erste Wechsel war direkt mit
`setActorLayer(1)` sichtbar, ohne zusätzliche Neuzeichnungsaktion.
Die Rückkehr wurde im Versuch ausdrücklich neu gezeichnet; die
kleinste produktive Lösung muss eine solche Zusatzaktion erst bei
nachgewiesenem Bedarf verwenden.

Der Versuch ergänzt die native Quellprüfung. Das Spiel wurde aus einer
synthetischen Script-Probe gebaut, nicht mit der normalen Studio-Funktion
authoriert. Editor, gespeicherte Aktion und die bisherigen Referenzwege
sind für dieses Paket noch nicht abgenommen.

## Vorbereitete Abnahme

Das Startprojekt stellt beide Figuren erst durch die vorhandene Aktion
„Actor versetzen“ bei Open überlappend auf. Der reguläre Referenzbeginn
bleibt unverändert. Pull und Close bekommen im Studio ausschließlich die
neue Sortieraktion (native Ebene 1 bzw. 0). Ein erwartungsgemäß fehlender
Aktionstyp ist aktuell der RED-Modelltest, kein Laufzeitergebnis.

Die vorbereitete Chrome-Prüfung prüft den vollständigen gespeicherten
Projektstand und den Export aus einer neuen Sitzung. Die Stock-Prüfung
verlangt denselben Export, die zwei sichtbaren Vordergrundwechsel bei
unveränderter Wandregion, den pixelgenau restaurierten Anfang sowie beide
alten Enden und den Kontrollspielstand. Sie wurde noch nicht ausgeführt.

[Neue isolierte Stock-Probe](https://github.com/nauen/adventure_studio/actions/runs/47657164134/artifacts/15990723092):
Für die erste Überdeckung kommen die beiden regulären Versetz-Schritte zum
Einsatz. Danach wechseln Ebene 1 und Ebene 0 die Zeichenreihenfolge und
stellen sie pixelgleich wieder her, diesmal ohne zusätzliche Neuzeichnung.
Das ist ein Native-Nachweis für die kleinste Umsetzung (weiterhin keine
Browser-Produktabnahme). Die normale erste Implementierung ist auf
vorzeichenbehaftete ScummC-Operanden ohne stilles Überlaufen ausgelegt; das
interne Interpreterfeld ist breiter und nicht damit gleichzusetzen.
