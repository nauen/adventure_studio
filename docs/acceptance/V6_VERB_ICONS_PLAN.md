# Spielaktionen mit vorhandenen Inventarsymbolen

In **Projektübersicht → Bildsymbole für Spielaktionen** eine Aktion und
ein vorhandenes Inventarsymbol wählen. „Text anzeigen“ stellt die
ursprüngliche Darstellung wieder her. Mehrere Aktionen dürfen dasselbe Bild
verwenden; ihre Beschriftungen, Tasten und Spiellogik bleiben unabhängig.

## Nachweis im regulären Studio

[Browser und unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/48033775341/artifacts/16156501238):
Desktop und Handy speichern zwei getrennte Zuordnungen und erzeugen
bytegleiche Exporte. Beim Zurückstellen einer Aktion auf Text bleibt das
andere Bild erhalten. In Station 7 lösen Bild und Taste auch nach dem
Umbenennen dieselbe Aktion aus. Das gesperrte Bild ist sichtbar, reagiert
aber weder auf Klick noch auf Taste; ausgeblendet ist es unsichtbar.
Nach Freigabe funktionieren beide Eingabewege wieder. Benachbarte Aktionen,
beide Station-7-Enden und der Kontrollspielstand bleiben erhalten.

Die vorhandene Grafik wird für das klassische Raster auf 24 × 8 Pixel
eingepasst. Das Inventarbild selbst bleibt unverändert. Klickfläche und
Zeichenposition liegen auf demselben Acht-Pixel-Streifen.

## Noch nicht abgedeckt

Unabhängig importierte Aktionssymbole, frei platzierte Aktionsleisten,
ein zur Laufzeit frei wählbarer Bildwechsel und `setVerbImage` mit einem
Objektbild aus dem aktuellen Raum.
