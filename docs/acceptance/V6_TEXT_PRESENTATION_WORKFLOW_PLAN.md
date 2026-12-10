# Raummeldungen und Bildtexte im Spiel platzieren

**Im regulären Studio nutzbar.** Das Studio hat getrennte Wege für
Raummeldung, Bildtext, gesprochene Zeile, Bestätigung und Testprotokoll.
Die Grundlücke hier ist, dass eine Raummeldung zwar an einer Position
erscheinen kann, aber nicht mit derselben normalen Ausrichtungs- und
Palettenwahl wie andere sichtbare Spieltexte. Kein Schriftentwurf oder
Expertenmodus nötig.

## Kleinster gemeinsamer Autorenweg

- In den bestehenden Formularen für **Raummeldung** und **Bildtext**
  Position und Linksbündig/Zentriert am selben Ort anbieten. Beim Bildtext
  die bestehende rechte Grenze und Anzeige-Daueroption nicht ersetzen.
  Die noch nicht unabhängig belegte rechte Grenze einer Raummeldung erst
  nach sichtbarer Stock-Prüfung anbieten, nicht von Bildtext übertragen.
- Eine optionale Textfarbe aus der aktuellen Raumpalette wählen; ohne
  Auswahl bleibt das bisherige Verhalten. Die Auswahl ist ein dokumentierter
  Palettenplatz, keine CSS-Farbe. Derselbe Platz kann bei live geänderter
  Palette eine andere sichtbare Farbe haben.
- Die konkrete Ausrichtung und Farbe optional speichern, damit alte
  Projekte ohne diese Werte unverändert reexportiert werden. Eine lokal
  eingestellte Meldung darf die nächste Meldung nicht ungewollt verändern.
  Native dauerhafte Vorgaben nur bewusst ändern: Bei der ersten Umsetzung
  erst den getrennten Standardeffekt belegen und die normale Bedienung
  separat prüfen, statt `End` unbemerkt an jede Textausgabe anzuhängen.
- Eine sprechende Figur bleibt im vorhandenen Sprachablauf einschließlich
  Aufnahme und Mundbewegung. Die native Sprecherfarbe kommt aus der Figur;
  eine geänderte Textfarbe der Raummeldung darf diesen Kanal nicht
  verfälschen. Sprechtext am Kopf bzw. feste Sprecherposition sind eine
  anschließende zusammenhängende Autorenfunktion. Testprotokoll und das
  Systemfenster bekommen keine wirkungslose Positionsauswahl.

## Kleiner End-to-End-Nachweis

Station 7: Im gewöhnlichen Interaktionseditor dieselbe Raummeldung links
und zentriert an derselben X-Position speichern, unterscheidbare Farben
aus der Raumpalette wählen, einen getrennten Bildtext zeichnen und die
darauffolgende Meldung ohne lokal gesetzte Farbe prüfen. Gleiche Zeichen
in allen Fällen erleichtern die pixelgenaue Lage- und Farbprüfung, ohne
dass ein neues Referenzspiel oder eine neue Schrift nötig wäre. Desktop
und Handy erneut öffnen und bytegleich exportieren. Im unveränderten
ScummVM Position, tatsächlichen Farbwechsel und keine unbeabsichtigte
Änderung der Standardmeldung prüfen; vorhandene Dialoge, Enden und
Kontrollspielstand beibehalten.

Der getrennte [Quelltest](https://github.com/nauen/adventure_studio/actions/runs/48534960717/artifacts/16398939298) prüft
zuvor die sichtbare Wirkung von `print` und `cursorPrint`, und dass ein
bewusst gespeicherter Wert per Begin wieder geladen wird. Er ist **kein**
Bedien- oder Produktnachweis.

## Native Quellen

- [ScummC-Print-Familien (festgelegte Revision)](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L28-L124)
  gruppieren dieselben Layout-Anweisungen unter mehreren Namen.
- [ScummVM-v6-Kanalwahl](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp#L2808-L2832)
  und [Textparser](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp#L3681-L3725)
  unterscheiden Sprechen/Raummeldung, Bildtext, Diagnose und Systemfenster.
- [Sprechfarbe](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/actor.cpp#L3450-L3525)
  hängt bei einem echten klassischen Sprecher von der Figur ab, bei der
  sprecherlosen Meldung vom Textkanal. Der [Bildtext](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/string.cpp#L1212-L1284)
  zeichnet aus den eigenen Kanalwerten. Das [Testprotokoll und der Systemtext](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/string.cpp#L111-L177)
  verwenden eigene Ausgabefunktionen, nicht die Koordinaten des Bildtexts.

## Bestätigter Quelltest

Unverändertes ScummVM zeichnet dieselben 740 Farb-Pixel zuerst links
ab X=524 und dann zentriert ab X=454. Die dritte Meldung lädt die
zuvor gespeicherte linke Position und Farbe wieder (dieselben Grenzen
und dieselbe Pixelzahl). Der getrennte Bildtext verwendet seine eigene
Position und gelbe Palettenfarbe. Das Artefakt enthält die vier
gemessenen Frames und den exportierten Teststand. Dieser Nachweis
ersetzt die normale UI, Speicherung und keine unbeabsichtigte Änderung
der Spielvorgaben noch nicht.

## Nachweis im regulären Studio

[Der Browserlauf](https://github.com/nauen/adventure_studio/actions/runs/48540765542/artifacts/16403513247) speichert links/zentriert und
die jeweils gewählten Palettenplätze im normalen Interaktionseditor.
Desktop und Wiederöffnen bei 430 px exportieren bytegleich (SHA-256
d5d2a8c657099d6478d76f5aeba1f432e597809a571418328a2466e61db6ac98).
[Unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/48540765542/artifacts/16403513247) zeichnet den identischen Text
linksbündig ab X=524 und zentriert ab X=454.
Die vorhandene Standardmeldung bleibt vor und nach den beiden lokalen
Einstellungen pixelgleich. Der getrennte Bildtext verwendet einen
eigenen Palettenplatz. Beide bisherigen Station‑7‑Enden und der
Kontrollspielstand bleiben. Eine explizit dauerhaft veränderte
Standarddarstellung, weitere Textkanäle und Sprachuntertitel sind nicht
Gegenstand dieses normalen Produkttests.
