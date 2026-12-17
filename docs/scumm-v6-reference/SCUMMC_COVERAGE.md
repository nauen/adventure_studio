# ScummC: vollständigen Umfang im Studio nutzbar machen

**Verbindliches Ziel für SCUMM v6 (03.12.2026):** Jede Funktion, die ScummC
für dieses Ziel bereitstellt, muss über Adventure Studio nutzbar sein.
Die drei Referenzspiele prüfen zusammenhängende Abläufe. Sie legen **nicht**
fest, welche Funktionen fehlen dürfen. Kein externer Editor, keine manuelle
Änderung generierter Dateien und kein Aufruf eines separaten Kommandozeilen-
Werkzeugs als Voraussetzung.

## Was als nutzbar zählt

- Alle Autorenfunktionen gehören in den regulären visuellen Workflow
  (Nutzerentscheidung 04.12.2026). Gleichartige Aufgaben werden im passenden
  Arbeitsbereich zusammengefasst, nicht nach Compiler-Befehlen sortiert.
  Kein Expertenmodus und keine versteckten Expertenmenüs. Die bestehenden
  UI-/Layout-Vorgaben gelten. Eingaben bleiben im Studio editierbar, werden
  gespeichert, lassen sich wieder öffnen und werden über denselben
  Exportpfad einschließlich verständlicher Diagnosen verarbeitet.
- Automatisch ausgeführte Build-Schritte brauchen keine eigene Schaltfläche.
  Bereitgestellte Wahlmöglichkeiten (z. B. Format, Compiler- oder
  Linker-Einstellungen) müssen aber erreichbar sein, wenn sie das Ergebnis
  oder den Arbeitsablauf verändern. Ein technischer Ersatz zählt nur mit
  vergleichbarem Nutzen und Nachweis. Das gilt auch für Inspektions-,
  Konvertierungs- und Debugging-Funktionen der Werkzeugkette.
- Ein Compiler-Befehl, ein realer Studio-Zugang und ein Laufzeitnachweis sind
  verschiedene Dinge. Für Spielverhalten gilt unverändertes ScummVM als
  Ziel; für Konvertierung, Inspektion oder Build-Diagnosen zählt der
  beobachtbare Werkzeugausgang. Nachweis der Editorbedienung und Persistenz
  nicht durch einen Test ersetzen, der die Projektdatei von Hand verändert.
- Echte Upstream-Grenzen, Vorbedingungen oder Zielprofilunterschiede mit
  Reproduktionsnachweis dokumentieren. „In keinem Referenzspiel verwendet“
  ist **kein** Grund, etwas aus der Pflichtabdeckung zu streichen.

## Grundfunktion statt Varianten-Matrix

**Nutzerentscheidung 17.12.2026:** Jede eigenständige Grundfunktion erhält
einen regulären Studio-Weg und einen repräsentativen Funktions- bzw.
Werkzeugtest. „Implementiert“ und „Grundfunktion getestet“ werden getrennt
erfasst. Für einen implementierten ScummC-Weg wird nicht jede Variante
oder Parameterkombination nochmals einzeln belegt. Ein weiterer Fall
blockiert nur, wenn er für den vereinbarten Grundablauf notwendig ist oder
ein konkreter Fehler vorliegt. Die Quellinventur bleibt vollständig als
Referenz, ist aber keine Liste eigenständiger Abnahmetests.

## Praktischer Abgleich

In der [Übersicht](SCUMMC_ABGLEICH.md) stehen die Prüfstufen und bisherigen
Nachweise. Die [vollständige filterbare Liste](scummc-studio-abgleich.csv)
führt alle hier erfassten v6-Builtins und Werkzeuge mit Quelle, Studio-Zugang,
Speichern/Export, Prüfbeleg und Restlücke. Die Grammatikregeln stehen darin
als Quellenindex getrennt. Konkrete Ressourcen stehen zusätzlich unter
`Art = Ressource` mit eigener Studio-Zuordnung. Die ersten Raumressourcen
sind erfasst; das ist weder ein vollständiger Ressourcenbestand noch
Teil der Anzahl der Compiler-Builtins. Ungeprüft bedeutet nicht
automatisch fehlend.

## Was die nächste Runde klären muss

| Arbeitsbereich | Was noch offen ist | Entscheidung für die nächste Prüfung |
| --- | --- | --- |
| **Räume, Figuren, Rätsel und Ressourcen** | Die [Ressourcen-Zuordnungen im generierten Abgleich](SCUMMC_ABGLEICH.md) sind kein abgeschlossenes Inventar. Die Grammatik ist ein Quellenindex, keine Produktfunktionsliste. | Zuerst autorenrelevante Deklarationen und Formate mit den belegten normalen Gruppen von Studio-Arbeitsabläufen vergleichen. Pro Gruppe den ersten tatsächlich fehlenden Autorenweg benennen und durchgehend umsetzen, bevor Varianten eines bestehenden Werkzeugs poliert werden. |
| **Werkzeuge und Export** | 15 Programme sind inventarisiert. Ob eine Option sichtbar andere Ergebnisse erzeugt oder bereits automatisch abgedeckt ist, ist pro Ergebnis noch nicht vollständig entschieden. | Pro Aufgabe Eingabe, sichtbares Ergebnis und Wiederverwendung bewerten. Bestehende Studio-Wege mit passenden ScummC-Originalausgaben vergleichen. Eine fehlende Option nur dann als neue Bedienung behandeln, wenn sie einen anderen nutzbaren Ausgang erzeugt. |
| **Text, Sprache und Speichern** | Der [generierte Abgleich](SCUMMC_ABGLEICH.md) führt offene Textkanäle, Schriftressourcen und den getrennten Maskenpuffer auf. Eine offene Prüfung ist kein fehlendes Bedienelement. | Vor neuer UI vorhandene Autorenwege testen und native Alias-/Zielgrenzen belegen. `clearCharsetMask` leert nur den [Maskenpuffer](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/gfx.cpp#L1321-L1324); daraus weder „laufende Meldung beenden“ noch „Bildtext löschen“ ableiten. `saveSound` separat als [Spielstandsverhalten](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp#L3273-L3282) prüfen, nicht als Tonexport. |
| **Laufzeitgrenzen und Musiksteuerung** | Den aktuellen Prüfbedarf und belegte Teilwege nach Autorenaufgabe im [generierten Abgleich](SCUMMC_ABGLEICH.md) nachsehen. | Erst gemeinsam nach Autorenaufgabe und Zielprofil entscheiden; nur funktionsgleiche vorhandene Wege zusammenfassen. Grundfunktionen nicht hinter Schlag-, Spur- oder Klangvarianten einzelner Abläufe zurückstellen. |

Eine Arbeitsgruppe ist geschlossen, wenn ihre eigenständigen Grundfunktionen
implementiert und repräsentativ getestet sind oder eine belegte Zielgrenze
haben. Ein vorhandener gleichwertiger Autorenweg zählt; weitere Varianten
sind kein Blocker. Eine bloße Zuordnung ändert keine Produktabnahme.

### Textausgabe: sechs Wege statt 60 Bedienelemente

Die [ScummC-Quellliste](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L775-L791)
enthält sechs Familien mit gemeinsamem V6-Textparser. Dieser verarbeitet
u. a. Position, Farbe, Ausrichtung, rechte Grenze und Textvorgaben;
[`Begin` lädt und `End` speichert die Vorgaben](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/script_v6.cpp#L3468-L3509).
Damit ist nicht gesagt, dass jede Einstellung in jedem Ausgabekanal sichtbar
wirkt. [Die Ausgabewege unterscheiden sich](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/string.cpp#L54-L153):

| Autorenaufgabe | Native Familie | Was belegt ist oder fehlt |
| --- | --- | --- |
| Figur spricht, mit oder ohne Aufnahme | `actorPrint`, `egoPrint` | Der bestehende Studio-Weg erzeugt `actorSay` bzw. `egoSay`. Sprechen ist teilweise belegt; die zusätzlichen Print-Einstellungen und deren Vorgaben sind nicht durch diesen Weg nachgewiesen. |
| Ein Raum meldet etwas, ohne dass eine Figur spricht | `print` | [Im normalen Studio](../acceptance/V6_ROOM_NOTICE_PLAN.md) mit Standard- und eigener Position belegt. Eine [gemeinsame Platzierung mit der aktuellen Spielfigur](../acceptance/V6_SHARED_TEXT_LAYOUT.md) ist im normalen Ablauf belegt. Farbe, Zentrierung und Wiederherstellung aus dem Spielstand in diesem gemeinsamen Vorgabepfad separat prüfen. |
| Text gezielt im Bild zeichnen | `cursorPrint` | [Im normalen Studio](../acceptance/V6_RASTER_TEXT_PLAN.md) getrennt von der Raummeldung belegt; Ausrichtung, Farbe und weitere Redraw-Fälle bleiben offen. |
| Eine wichtige Meldung bestätigen lassen | `sysPrint` | [Im normalen Studio](../acceptance/V6_MODAL_MESSAGE_PLAN.md) und in der klassischen Spieloberfläche belegt. Andere Spieloberflächen und Varianten separat prüfen. |
| Entwicklungsdiagnose ausgeben | `dbgPrintBegin`, `dbgPrint` | [Testmarke im normalen Interaktionseditor](../acceptance/V6_STATION_DEBUG_CHECKPOINT.md#nachweis-im-regulären-studio) im ScummVM-Protokoll belegt; weitere Aufrufkontexte und Parameterformen separat prüfen. |

Der [im regulären Studio gespeicherte Leuchtturm](https://github.com/nauen/adventure_studio/actions/runs/47619464510/artifacts/15974787131)
dient als Gegenprobe. Seine vertonte Notiz benutzt `egoSay` und verlinkte
Tonressourcen; die Objektbeschreibung benutzt `egoSay` ohne Ton. Die
Abschlusszeile der Hafenmeisterin erzeugt `actorSay`. Der
[identische Export in unverändertem ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47619464510/artifacts/15975001718)
belegt den hörbaren und sichtbaren Sprachwechsel der Notiz, nicht eine
eigenständige Raummeldung. Diese belegt separat der
[Station-7-Autorenablauf mit identischem Stock-Export](../acceptance/V6_ROOM_NOTICE_PLAN.md):
zwei Positionen, keine Figurengeste und kein unbeabsichtigtes Übernehmen
der ersten Position für die nächste Meldung.

## Fortschritt: drei getrennte Zahlen

1. **Produktabnahme:** vollständig abgenommene Phasen / alle Produktphasen.
   Das ist kein Maß für die geleistete Arbeit oder Restdauer.
2. **Compiler-Nachweis:** vollständig belegte v6-Builtin-Namen / inventarisierte
   eindeutige Namen im v6-Zielprofil. Teilbelegte und ungeprüfte Zeilen werden separat
   gezeigt. Belegt außerhalb des klassischen v6-Ziels liegende Einträge bleiben
   sichtbar, zählen aber weder zum Nenner noch als Abnahme. Das misst den
   dokumentierten Nachweis, nicht den Implementierungsgrad.
3. **Vollständiger v6-Funktionsumfang:** Erst sinnvoll, wenn die konkreten
   Autorenfähigkeiten und Varianten aus Compiler, Sprache, Ressourcen und
   Werkzeugen vollständig zugeordnet sind und einen stabilen Nenner bilden.
   Parserregeln und Werkzeuge als Programme nicht einfach zu Befehlen addieren.

Der [Abgleich](SCUMMC_ABGLEICH.md) liefert die aktuellen Statuszahlen. Eine
unbekannte Studio-Zuordnung bleibt „Nicht geprüft“, nicht „fehlt“. Vorhandene
Funktionen und Nachweise zuerst abgleichen, bevor neue UI gebaut wird.

## Bereits belegte Sprach- und Ressourcengruppen

Im [ScummC-Abgleich](SCUMMC_ABGLEICH.md) lassen sich jetzt auch die
Ressourcendeklarationen für Figur, Kostüm, Musik, Geräusch und Spielschrift
sowie die Sprachformen für globale Variablen und überspringbare Abläufe
nach Autorenaufgabe finden. Ihre bestehenden Studio- und ScummVM-Nachweise
gelten jeweils nur für die dort genannte Variante. Die Tabelle zählt
diese Gruppen getrennt vom Parser-Index und von abgenommenen Produktphasen.

## Bestandsaufnahme (noch keine Studio-Abnahme)

Die [Quellinventur](scummc-surface.json) ist auf
[ScummC `2f61ce0`](https://github.com/AlbanBedel/scummc/tree/2f61ce0f7b5051e920876dc4b71935dc99f38fff)
festgelegt. Sie unterscheidet:

| Ebene | Was bereits erfasst ist | Was noch zuzuordnen ist |
| --- | --- | --- |
| Compiler-Builtins | 328 v6-Tabelleneinträge (325 unterschiedliche Namen), einschließlich expandierter Text-Befehlsfamilien. | Jeder Eintrag: auf eigenständige Grundfunktion oder vorhandenen gleichwertigen Studio-Weg abbilden; Implementierung und Grundtest getrennt bewerten. Varianten nur als Referenz, nicht als einzelne Pflichtnachweise. |
| Sprache und Ressourcen | 74 benannte Parserregeln als Quellenindex. | Syntax und Verhalten einzeln ableiten: Variablen, Verben und Scripts, Räume, Bilder/Masken, Costumes, Schriften, Stimmen und Audio. Eine Parserregel ist noch keine Produktfunktion. |
| Werkzeuge | 9 Programme und 6 Dienstprogramme im Upstream-Build erfasst. | Optionen, Formate, Build-Konfiguration sowie Konvertierungs-, Vorschau- und Debug-Fähigkeiten pro Werkzeug gegen den regulären Studio-Workflow prüfen. Build- und Plattformbedingungen trennen. |
| SCUMM v7 | Die v7-Tabelle bleibt zum Quellenvergleich erfasst. | **Außerhalb des Zielprofils** (Nutzerentscheidung 03.12.2026). V7-spezifische Einträge zählen weder zum Pflichtumfang noch als offene Studio-Lücken. Gemeinsame, für v6 verfügbare Einträge bleiben verpflichtend. |

### Warum drei v6-Namen mehrfach in der Quellinventur stehen

ScummC sucht **zuerst nach dem Namen** und prüft [danach die
Argumentzahl](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_parse.y#L129-L157).
Die [gemeinsame Tabelle wird vor der v6-Spezialtabelle
gelesen](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L1118-L1122).
Darum sind die späteren Definitionen von `setActorScale`,
`setActorShadowMode` und `imPlayerGetParam` unter ihrem Namen nicht
einzeln aufrufbar. Bei `imPlayerGetParam` stehen beide Tabelleneinträge
sogar in derselben Tabelle mit derselben Argumentzahl, aber anderem
internen iMUSE-Kommando.

Die Übersicht behält die Varianten im Quellenbefund, zählt sie nicht als
separate bestätigte Autorenfunktionen und markiert die Restprüfung. Die
erste Größenfunktion setzt beide Achsen; der verdeckte
[ScummVM-Kernelpfad 107](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/script_v6.cpp#L3012-L3015)
setzt nur X. Das ist kein v7-Feature. Die spätere Variantenabnahme muss
Compiler-Erreichbarkeit, nativen Effekt, Studio-Zugang und
Rückkehr zur Walkbox-Perspektive getrennt prüfen.

Beispiel für die Zuordnung: [`fadeOut`](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/man/functions/fadeOut.xml)
ist ein benannter Befehl für Übergangseffekte. Die
[Studio-Funktionsmatrix](../SCUMM_V6_CAPABILITIES.md) führt ihn im Bereich
R14. Abgenommen wird nicht der Name, sondern ob der Effekt im Studio
eingestellt werden kann, nach dem Speichern und Wiederöffnen erhalten
bleibt und im exportierten Spiel sichtbar ist.

Für den fortlaufenden Abgleich je Fähigkeit festhalten: **Upstream-Beleg
und Zielprofil → Studio-Zugang → Speicher-/Exportbeleg → Nachweis oder
offene Lücke**. Ungeprüfte Einträge sind kein Nachweis und werden nicht
aus der Liste entfernt. Fortschritt und Reihenfolge stehen in
[Projektstatus](../PROJECT_STATUS.md) und [Roadmap](../roadmap.md).
Die bisherige 64er-Matrix ist der Studio-Evidenzkatalog, nicht der Nenner
für die Vollständigkeit des Upstream-Umfangs.

### Nachweisstruktur statt eines Allzweck-Referenzspiels

Die drei vorhandenen Referenzspiele prüfen vollständige Autoren- und
Spielabläufe. Lücken, die sie nicht abdecken, erhalten kleine gezielte
Testprojekte oder reproduzierbare Werkzeugproben. Ein Nachweis darf mehrere
klar benannte Funktionen abdecken; die Zuordnung zur Quelle und zum
Studio-Ablauf bleibt pro Funktion sichtbar. Build- und Konvertierungs-
funktionen werden am jeweiligen Werkzeugergebnis geprüft, nicht künstlich
in ein Spiel eingebaut. Ein zusätzliches Referenzspiel ist erst sinnvoll,
wenn ein wichtiger zusammenhängender Ablauf mit den bestehenden Spielen
nicht belegt werden kann.

### Inventur reproduzieren

Mit lokalem ScummC-Checkout, Git und einem C-Präprozessor:

```sh
python scripts/audit_scummc_surface.py /pfad/zu/scummc 2f61ce0f7b5051e920876dc4b71935dc99f38fff \
  docs/scumm-v6-reference/scummc-surface.json
```

Der Scan liest die gewählte Revision, expandiert die Builtin-Makros und
baut oder startet ScummC nicht. Mehrdeutige Einträge bleiben getrennt
sichtbar. Er ist der belegbare Ausgangspunkt, kein Ersatz für die Sichtung
von Sprachsemantik, Ressourcen und Werkzeugoptionen.
