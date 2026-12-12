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

## Integrationsbefund zum Katalog

Der native Export verlangt mit `validate_story_catalog` eine exakte Menge
von Text-IDs und passende Quelltexte. Einen beliebigen neuen Schlüssel im
importierten Katalog zu erlauben würde diese Prüfung umgehen; einen
beliebigen Storytext wiederzuverwenden könnte unbeabsichtigt Verb und Dialog
koppeln. Für die Produktlösung zuerst den gewöhnlichen Autorenweg festlegen:
bei einer bestehenden oder neu angelegten Spielaktion die Beschriftung je
aktivierter Katalogsprache direkt in derselben Maske bearbeiten. Eine
spezifische stabile Text-ID aus der unveränderlichen Aktions-ID bestimmen,
Quelltext aus der vorhandenen Beschriftung übernehmen und den gemeinsamen
Katalog mitspeichern. Das bestehende Importieren fremder Kataloge kann als
Option bleiben, darf aber keine Voraussetzung für diese Aktion sein.

Der vorbereitete Modelltest hält nur einen stabilen Verweis beim Speichern,
Wiederöffnen, Umbenennen und Entfernen der Bindung fest. Er ist kein
Exportnachweis. Wenn eine aus der Aktions-ID abgeleitete Bindung Modell
und Katalog einfacher konsistent hält, den Prototyp entsprechend kürzen
statt ein zusätzliches sichtbares Schlüsselfeld einzuführen. Die exakte
Katalogprüfung soll danach die zugeordneten Aktionen explizit mitprüfen,
keine unbenutzten Einträge pauschal akzeptieren. Die Anzeige im Spiel
bleibt bis zum separaten Laufzeitnachweis offen.

## Nächster Export-/Spielnachweis

Die Autorenmaske ist vorbereitet: Sie zeigt die Sprachen des geöffneten
Katalogs direkt unter der Spielaktion; sie speichert Modell und exakt
validierten gemeinsamen Katalog. Es fehlt noch die Spielausgabe. Vor dem
Merge muss dieselbe Beschriftung in Stock-ScummVM sichtbar umschalten.

`SO_VERB_NAME` ändert in [ScummVM v2.9.0, o6_verbOps](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp)
nicht Taste, Position, Zentrierung oder Sichtbarkeit; es macht den Slot
aber wieder zum Text und setzt dessen Bild-ID zurück. Ein Sprachwechsel
darf deshalb nicht blind alle Aktionsplätze neu beschriften oder `initVerb`
aufrufen. Normale Textplätze mit der bereits geprüften Katalogcodierung
beschriften, bestehende runtime Umbenennungen und entfernte/gesicherte oder
vorübergehend bildhafte Plätze unangetastet lassen. Beim Wiederaufbau eines
Textplatzes die gerade wirksame Sprache verwenden. Den Zustand genau dort
spiegeln, wo die betroffene Aktion ohnehin ihre Darstellung wechselt; für
Projekte ohne lokalisierte Aktion keinen neuen Exportzustand anlegen.

Erste Browser-/Spielprobe: eine gebundene und eine nicht gebundene Aktion,
DE/EN-Wechsel mit einem tatsächlichen Tastenkürzel- und Klicknachweis. Ein
gezielter zweiter Pfad stellt einen vorübergehend als Bild angezeigten Slot
wieder her. Dieselben Paketbytes für Desktop und Handy, beide bisherigen
Referenzenden. Bild-/Snapshot-/Umbenennungsverträge vor Integration mit dem
kleinsten nachgewiesenen gemeinsamen Zustand abdecken.
