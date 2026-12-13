# Alternative Voraussetzungen im normalen Rätsel-Editor gruppieren

**Teilfunktion für 2-V6, Browser- und Spielprüfung bestanden.** Eine Tür darf sich
öffnen, wenn der Spieler die Zugangsfreigabe besitzt **oder** beide
Notfallbedingungen erfüllt sind. Eine flache Zeilenfolge mit bisheriger
Linksassoziation erzwingt die letzte Notfallbedingung auch bei regulärer
Freigabe. Das ist eine Grenze des Editors, keine Grenze von SCUMM v6.

## Kleinste vollständige Lösung

Die vorhandene Bedingungsauswahl und ihre Zeilen im Interaktionseditor
behalten. Zusammengehörige Zeilen als sichtbare Gruppe mit eigenem
UND/ODER bearbeiten und wieder auflösen können, ohne die restliche
Interaktion zu kopieren. Keine Skripte oder manuelle Klammertexte.
Bestehende Projekte bleiben ohne ausdrücklich gewählte Gruppierung in
Bedeutung und Export unverändert. Modell, Vorschau/Bezeichnung, Studio
und native Überlappungsprüfung müssen dieselbe Auswertung verwenden.

Das Modell nutzt optionale, verschachtelbare
Zeilenbereiche statt doppelter Vergleiche. Grenzen und Paarigkeit
prüfen; sich kreuzende Gruppen ablehnen. Beim Entfernen, Verschieben oder
Duplizieren dürfen Gruppen nicht still ihre Bedeutung wechseln.
Die Überlappungsprüfung muss eine mehrdeutig werdende Variante weiter
ablehnen, ohne disjunkte alternative Wege zu sperren.

## Abnahme in Station 7

Im normalen Editor eine unabhängige Freigabe und eine Gruppe aus zwei
Notfallvoraussetzungen für dasselbe Statuspult anlegen. In ScummVM muss
die Freigabe allein reichen. Ohne Freigabe muss der Ausfall einer der
beiden Notfallvoraussetzungen die Aktion sperren; beide gemeinsam geben
sie frei. Eine unpassende Variante darf den bisherigen Rückfall nicht
übernehmen. Identisches Projekt bei 1440 und 430 Pixeln speichern,
erneut öffnen und bytegleich exportieren. Beide bestehenden Enden und
der Kontrollspielstand bleiben erhalten. Keine neue formale Abnahme,
bis das gesamte Pflichtkriterium 2-V6 erfüllt ist.

## Nachweis im regulären Studio

[Browser und unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/49047800313/artifacts/16648422504). Desktop: Gruppe
erstellen, auflösen, wieder gruppieren und speichern. Handy: dieselbe
sichtbare Gruppe öffnen und speichern. Studio-Dateien und verlinkte
Spiel-ZIPs sind jeweils bytegleich. ZIP-SHA256:
`a9c22c31c2e7e0e60ece4fae9d203a7d35397fab1b030ed9238979e71c39091a`.

Station 7 prüfte fünf Zustände derselben Interaktion: keine Voraussetzung
erfüllt → Rückfall; Freigabe allein → Erfolg; Handbetrieb allein und
Siegel allein → jeweils Rückfall; Handbetrieb mit Siegel → Erfolg.
Beide bisherigen Spielenden und der Kontrollspielstand blieben erhalten.
Der Modelltest belegt zusätzlich verschachtelte Gruppen und die Prüfung
der Überlappung. Damit ist nicht die gesamte Pflichtabnahme 2-V6 erfüllt.
