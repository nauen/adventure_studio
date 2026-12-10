# Im Testspiel den tatsächlichen Rätselzustand messen

**Vorbereitung; nicht in main.** Im normalen Exportbereich
kann ein separates Testspiel einen ausgewählten Wert vor und
nach einer Interaktion messen. Bisher waren nur manuell
angelegte Spielvariablen auswählbar. Aus der Engine stammen
auch der Objektzustand und das Inventar einer gewählten Figur.

- In „Messwert beobachten“ vorhandene Spielwerte, die sichtbaren
  Objektnamen des Interaktionsraums und die Inventaranzahl benannter
  Figuren anbieten. Keine native Nummer oder manuell synchronisierte
  Variable vom Autor verlangen.
- Den Rückgabewert unmittelbar an den Messpunkten ermitteln.
  Nur der separate Diagnoseexport nutzt einen internen Messplatz,
  der Standardexport bleibt sauber. Das Protokoll übernimmt
  keine Befehle und bleibt an den erzeugten Testpunkt gebunden.
- Station 7: Das Relais befindet sich im Raum und wird übergeben.
  Der erste Messpunkt liest den Objektzustand 1 → 0, der zweite
  die Anzahl beim Wartungsroboter 0 → 1. Jeweils die gemessenen
  Vorher-/Nachher-Werte im normalen Studio aus dem echten
  ScummVM-Protokoll einlesen. Regulärer Desktop-/Handy-Export
  bleibt bytegleich und erreicht beide unveränderten Enden.
