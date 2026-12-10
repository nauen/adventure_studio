# Musik beim Laden eines spielgesteuerten Zwischenstands

Im normalen Editor soll ein Zwischenstand dieselbe Spielwelt wiederherstellen und
wahlweise die gespeicherte Musik fortsetzen oder die gerade laufende Musik
behalten. Das ist keine neue Speicheroberfläche, kein allgemeiner Effekt-/VOC-
Speicher und keine Änderung am ScummVM-Menü.

## Verbindlicher nativer Befund

- Im klassischen DOTT-Ziel setzt `saveLoadThing` in
  [ScummVM 2.9.0](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp#L2134-L2140)
  den Standardtonwert passend zur Nummer. Ein ausdrücklich gesetztes
  [`saveSound`](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp#L3280-L3282)
  muss nach dem Auftrag im selben Ablauf ohne Unterbrechung stehen.
- Die [Speicherroutine](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/saveload.cpp#L2065-L2098)
  hat je nach Flag einen ganzen zusätzlichen iMUSE-Block vor weiteren Feldern.
  Sichern und Laden müssen pro Zwischenstand dieselbe Einstellung verwenden.
  Den bisherigen impliziten Modus unverändert lassen. Eine geänderte
  Speicherkonfiguration für bereits ausgelieferte Zwischenstände braucht eine
  neue Nummer oder eine ausdrückliche Migration; nicht still alte Dateien mit
  einem anderen Layout lesen.
- In der [gezielten Stock-Sonde](https://github.com/nauen/adventure_studio/actions/runs/48499222914/artifacts/16380120998)
  stellt Slot 17 sowohl die frühere Spielwelt als auch die frühere Musik
  wieder her. Slot 18 stellt dieselbe frühere Welt wieder her, während bewusst
  die inzwischen gestartete zweite Spur läuft. Beide Pfade haben einen
  unabhängigen sichtbaren Weltmarker und getrennte gemessene Tonsignaturen.
  Die Sonde ändert nur den experimentell erzeugten nativen Quelltext und
  belegt noch keine normale Studio-Eingabe.

## Kleinste vollständige Autorenabnahme

Den bestehenden Zwischenstand verwenden, Modus pro Nummer gemeinsam anzeigen
und speichern, normalen Standard unverändert lassen. Dann dieselben beiden
Sicherungs-/Ladepaare im Studio anlegen, auf 430 px wieder öffnen sowie den
bytegleichen Export in unverändertem ScummVM mit beiden Referenzendpfaden und
dem normalen, hiervon getrennten Menü-Slot prüfen. Eine Farbe oder ein zweites
Musikstück allein gilt nicht als Nachweis: Beide Optionen müssen den korrekten
Spielzustand wiederherstellen und genau die gewählte Spur hörbar machen.
