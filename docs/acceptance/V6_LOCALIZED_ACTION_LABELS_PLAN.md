# Spielaktionen in mehreren Sprachen beschriften

**Vorbereitung: keine implementierte oder abgenommene Funktion.** Der vorhandene
Sprachkatalog deckt Storytexte, bestimmte Objektlabels und gesprochene Zeilen
ab. Eine eigene beschriftete Spielaktion hat dagegen in `CustomVerb` nur
`label`; sowohl die erste Definition als auch das Wiederherstellen eines
entfernten Aktionsplatzes übernehmen denselben Text unabhängig von der Sprache.
Die nativ erzeugten DE-/EN-Sprachschalter sind nicht die Spielaktionen selbst.

## Kleinster vollständiger Autorenweg

In **Eigene Spielaktionen** für eine Textaktion optional einen vorhandenen
Eintrag des Projekt-Sprachkatalogs wählen. Die bisherige Beschriftung bleibt
ohne Bindung unverändert. Kein zweiter Katalog, kein Expertenmodus, keine
Zuordnung über sichtbare Namen oder Änderungen an der Verb-ID. Vorhandene
Katalog-/Zeichensatzprüfung nutzen. Symbole nicht in Textaktionen verwandeln;
noch nicht unterstützte Kombinationen bei der Auswahl klar benennen.

Auswahl einer Sprache muss den Text der gebundenen Aktion aktualisieren,
nicht die Aktion neu initialisieren. Die native Auswahl, Position, Taste,
Sperre und Sichtbarkeit sollen erhalten bleiben. Der vorhandene Mechanismus
für bewusste Laufzeit-Umbenennung ist zu berücksichtigen: Eine
Autoren-Umbenennung darf beim Sprachwechsel nicht versehentlich überschrieben
werden; die Rückkehr zur Grundbeschriftung braucht eindeutig definierte
Semantik. Gelöschte oder temporär als Bild dargestellte Plätze dürfen durch
einen Sprachwechsel nicht wieder auftauchen. Bestehende Save-/Load- und
Grafikverträge nach tatsächlichem Aufrufpfad prüfen.

## Nachweis vor Produktänderung

1. Kontrollprojekt mit einer eigenen Aktion und zwei Texten anlegen, daneben
   eine unverknüpfte eigene Aktion. Vorhandenen Sprachwechsel beobachten:
   bisher bleiben eigene Beschriftungen gleich; Objektlabel/Katalog zeigt
   positive Kontrolle. Den Pfad für beide immer geladenen Starttexte und den
   Wiederherstellungsbefehl in `scumm_custom_verbs.py` untersuchen.
2. Bestehende visuelle Auswahl (einfacher und paginierter Sprachwähler),
   vorhandene Tastenabkürzungen und optionalen alternativen Wähler im
   betroffenen Profil auf einen gemeinsamen Refresh-Vertrag prüfen;
   normales UI am Desktop und bei 430 px speichern und erneut öffnen.
3. In stock ScummVM klicken und dieselbe Aktion per Taste auslösen. Wechsel
   der Beschriftung, Laden des gewählten Spiels, dauerhafte Sperre und
   erhaltenen Klickbereich zeigen; unverknüpfte Aktion unverändert.
   Keine allgemeine Lokalisierungs-Vollabnahme aus diesem Paket ableiten.
