# Figuren mit eigenem Startinventar ausstatten

**Umgesetzt und geprüft (Teilnachweis für 2-V6).** Bei Abenteuern mit mehreren spielbaren Figuren
kann jede Figur eigenes Werkzeug mitbringen. In „Gegenstände →
Startinventar“ die Figur auswählen und ihr vorhandene Inventarobjekte
zuweisen. Das bisherige Startinventar gilt weiterhin für die zuerst
gesteuerte Spielfigur. Derselbe Gegenstand kann nur einer Figur gehören.

Der Standardexport lädt die echte Inventarressource vor der ersten
Szene und setzt ihren nativen Besitzer. Ihre Grafik liegt dann nicht
mehr im Herkunftsraum. Ein Wechsel der aktiven Spielfigur zeigt das
entsprechende Inventar. Ob ein Spielstand die neuen Zuteilungen nach
dem Laden sichtbar wiederherstellt, wurde damit nicht separat nachgewiesen.
Alte Projekte und leere Zuordnungen bleiben bytegleich.

## Nachweis im regulären Studio

[GitHub Actions und Originalartefakt](https://github.com/nauen/adventure_studio/actions/runs/48997187790/artifacts/16626802608)
enthalten das gespeicherte Desktop-/430-px-Projekt und den bytegleichen
Export (`d0a23a2eb2d818a036dee434b55fb5ee54a50ad74102f604e956b4a1d0d085fe`).
Im unveränderten ScummVM zeigt der Raumwechsel von der Technikerin zur
Pilotin das passende Inventar (Ausweis sichtbar/unsichtbar, dann
unsichtbar/sichtbar, beim Rückwechsel wieder sichtbar/unsichtbar;
jeweils 1024 oder 0 beobachtete Pixel). Beide Gegenstände fehlten am
ursprünglichen Fundort. Beide bisherigen Station-7-Wege ans Spielende
funktionierten; der bestehende Kontrollspielstand blieb unverändert.
Das ist kein eigener Nachweis für das Laden des neuen Figurenbesitzes
und schließt die Pflichtabnahme 2-V6 nicht ab.
