# Spielaktionen mit vorhandenen Inventarsymbolen

In **Projektübersicht → Bildsymbole für Spielaktionen** eine Aktion und
ein vorhandenes Inventarsymbol wählen. „Text anzeigen“ stellt die
ursprüngliche Darstellung wieder her. Mehrere Aktionen dürfen dasselbe Bild
verwenden; ihre Beschriftungen, Tasten und Spiellogik bleiben unabhängig.

## Nachweis und offene Abnahme

- [Native Grundlage](https://github.com/nauen/adventure_studio/actions/runs/48022967072/artifacts/16151530314):
  In Station 7 lösen Bild und Taste dieselbe Aktion am selben Objekt aus.
  Der Vergleich ohne getrennte Beschriftung verliert 308 Pixel der
  Aktionszeile; mit getrenntem Text ist die Zeile pixelgleich zum Textlauf.
  Das ist eine native Probe, keine Abnahme des Studios.
- Desktop und Handy: zwei Aktionen einstellen, speichern, frisch öffnen,
  eine davon auf Text zurückstellen und erneut speichern. Nur die
  Bildzuordnungen ändern sich; die Kontrollgeschichte bleibt unangetastet.
- Unverändertes ScummVM: denselben Studio-Export spielen und Grafik,
  Beschriftung, Tastenkürzel, echte Klickflächen sowie ausgeblendet,
  gesperrt und wieder freigegeben prüfen. Eine Änderung der Aktionsbeschriftung
  darf das Bild nicht entfernen. Benachbarte Aktionen bleiben unabhängig
  erreichbar; beide Station-7-Enden und der Spielstand bleiben erhalten.
- Native Bildaktionen verwenden die aktive Raumpalette und das Bild eines
  vorhandenen Inventarobjekts. Neue unabhängige Symbolressourcen,
  alternative Verbleisten und dynamische Bildwechsel sind getrennte Fälle.
