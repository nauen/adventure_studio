# Leuchtturm: Ein Rätsel reagiert auf die Anlaufposition eines Objekts

Nachgewiesener Teilablauf für **2-V6**; die vollständige Abdeckung bleibt offen. Im regulären Editor das Objekt
des Interaktionsraums und seine horizontale oder vertikale native
Anlaufposition mit einer Raumgrenze vergleichen. So funktioniert ein
verschobenes Objekt ohne zusätzliche Zustandsvariable.

- [ScummVM-getObjX/getObjY](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/object.cpp#L1625-L1655)
  liest bei einem Raumobjekt dessen Position plus zustandsabhängigen
  Bild-Header-Anlaufpunkt, nicht automatisch die linke obere Ecke.
  [Bei einem Inventarobjekt](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/object.cpp#L405-L435)
  könnte sonst die Position des Trägers erscheinen. Für den gewählten
  lokalen Hotspot ins Studio-Gate nur den
  [v6-Raumbesitzwert 0x0F](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/scumm.cpp#L1483-L1486)
  durchlassen. Anderswo oder getragen ist keine Raumposition.
- Im Leuchtturm Lampenabdeckung im Lampenraum mit der bereits vorhandenen
  Aktion versetzen. Ursprüngliches X160/Y64 und nachweislich native
  Zielposition X208/Y112; separate X-Abfrage am Lichtschalter über Close und Y-Abfrage am Rückweg über
  Open. Die bisherigen Interaktionen bleiben erhalten. Dritter Zustand
  X248/Y128 jenseits der beiden Grenzen, ohne die alte Aktion oder
  Ausgangsposition zu überschreiben.
- Nach regulärem Speichern/Öffnen exakt dieselben Dateien in Stock
  ScummVM testen. Sichtbare Position und getrennte Zweige oberhalb,
  unterhalb und genau an beiden Grenzen prüfen; vorhandene Endläufe
  separat wiederholen. Einen Inventarfall durch Besitzwechsel unabhängig
  von einem tatsächlich verschobenen normalen Objekt nachweisen.

## Abnahme

[Chrome](https://github.com/nauen/adventure_studio/actions/runs/47483142147/job/145558526910)
legt beide Achsen im normalen Editor an, speichert, öffnet erneut und exportiert.
[ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47483142147/job/145561631979)
verwendet exakt dieselben Dateien. An drei beobachteten Lampenpositionen
(160/64, 208/112 und 248/128) wird jeweils die passende X- und Y-Variante
sichtbar. Beide bisherigen Endläufe bestanden; die Lampe kehrt an ihren
Ausgangspunkt zurück. Die sichtbare Abnahme eines Besitzwechsels bei einem
Inventargegenstand bleibt ein separater Nachweis.
