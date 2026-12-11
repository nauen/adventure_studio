# ScummC v6: Was die Werkzeuge liefern

Die Tabelle ist der Einstieg für Autoren. Sie trennt **was ScummC kann**
von **was im Studio belegt ist**. Der [vollständige Optionsindex](scummc-tool-options.json)
liest die Deklarationen aus der festgelegten Revision
`2f61ce0f7b5051e920876dc4b71935dc99f38fff`: 15 Programme, 83
deklarierte Schalter einschließlich Hilfe. Ein Kommandozeilenschalter
ist nicht automatisch eine eigene Studio-Funktion. Positionale Eingaben,
grafische Bedienung und feste Pfade haben ihre eigenen Quellverträge.

| Autorenaufgabe | ScummC | Im Studio belegt | Noch abgleichen oder belegen |
| --- | --- | --- | --- |
| Bilder und Walkboxen | `boxedit` | Im Raum bearbeiten; BOXD, BOXM und SCAL in belegten Varianten importieren, bearbeiten und exportieren. | Welche übrigen grafischen Editoroperationen zu einem v6-Autorenweg gehören. Flags sind nicht die ganze GTK-Oberfläche. |
| Tiefenmaske als Bild erschließen | `zpnn2bmp` | Native Raum-Z-Maske mit Vorschau als BMP/PNG herunterladen oder passend zurück in den Raum übernehmen. [Original-ZP01 im Leuchtturm](https://github.com/nauen/adventure_studio/actions/runs/47273600690/artifacts/15811923751) belegt. | Weitere Quellen und Objektmasken prüfen; Konvertierung ist nicht gleich Unterstützung der höheren Ebenen im v6-Interpreter. |
| Sprites aus einem Bild schneiden | `imgsplit` | Indizierte Bögen in BMP-Kacheln mit eigener Größe und Dateinamenvorlage zerlegen; mehrere Bögen als ZIP herunterladen. Costume-Frames bleiben unabhängig zuweisbar. | Weitere Original-Quellformate und spezielle Namensmuster einzeln prüfen. |
| Indizierte Farben bearbeiten | `imgremap`, `palcat` | Zwei Palettenplätze in einem oder mehreren Bildern ohne sichtbare Farbänderung tauschen; mehrere Paletten verbinden und die Bildquelle auswählen. Beide Werkzeuge liefern ein indiziertes BMP. | Batch-Tausch einzelner Bilder und weitere Quellenformate gesondert prüfen. |
| Figuren und Animationen bauen | `cost`, `costview` | Costumes und ausgewählte Animationen erstellen; [native COST mit Originalpalette und optionalen Animationsnamen herunterladen](https://github.com/nauen/adventure_studio/actions/runs/47699807682/artifacts/16008137780). Bestehende klassische COST-Einzelbilder mit separater PALS-Palette [originalgetreu ansehen](https://github.com/nauen/adventure_studio/actions/runs/47689660190/artifacts/16004068591); indizierte BMP-Palette im gezielten Modelltest. Vorhandene Lauf- und Gestenfolgen [bildweise prüfen](https://github.com/nauen/adventure_studio/actions/runs/47691223570/artifacts/16005126385), [abspielen und pausieren](https://github.com/nauen/adventure_studio/actions/runs/47691720388/artifacts/16005900157). [Ebenen beim Animationswechsel erhalten](https://github.com/nauen/adventure_studio/actions/runs/47692466772/artifacts/16006145430). | Weitere Writer-Einstellungen, komplexere mehrschichtige Abläufe und weitere Kostümformate. AKOS nur soweit für das vereinbarte v6-Profil nachgewiesen. |
| Schriften gestalten | `char` | Nativen CHAR ansehen/zuweisen, skalierbare Schrift verarbeiten und gezeichnete, indizierte BMP-Glyphen ab einem Startslot als CHAR herunterladen; native CHAR als editierbares, indiziertes BMP ausgeben. | NUT-Quelle, feste Breite/Höhe, horizontale/vertikale DPI, Zeilenabstand und weitere Fontformate gesondert prüfen. |
| MIDI für ein Spiel aufbereiten | `midi` | Spuren und Ereignisse einsehen, Spuren entfernen oder zusammenführen und eine geprüfte Variante als Raummusik übernehmen. Typ-1→Typ-0 im Station-Spiel hörbar belegt. | Weitere Typ-/Spurkombinationen und der Zeitbezug unabhängiger Typ-2-Sequenzen bleiben separat. |
| Rohes Audio und Gerätesounds | `raw2voc`, `soun` | 8-Bit-Mono-PCM als Raumsound übernehmen; VOC-Effekte, Stimmen und General MIDI verwenden. Aus derselben Sound-ID wählt das getestete Spiel hörbar zwischen General MIDI und AdLib. Einen [kompletten SOUN-Block wiederverwenden](../acceptance/V6_WHOLE_DEVICE_SOUND_REUSE_PLAN.md#nachweis-im-regulären-studio), ohne Gerätequellen zu trennen. [Eigenständiger VOC-Download](../acceptance/V6_STANDALONE_RAW_VOC_PLAN.md#nachweis-im-regulären-studio) ist ohne Projekt und bytegleich zu raw2voc belegt. | Roland, PC Speaker und Einzel-MIDI als eigene Autor-/Runtime-Pfade prüfen. |
| Kompilieren und verlinken | `scc`, `sld` | Regulärer Studio-Export kompiliert und verlinkt v6 direkt. [Raumnamen im Export ergänzen und im Inspektor lesen](../acceptance/V6_LINKER_ROOM_NAMES_PLAN.md#nachweis-im-regulären-studio) ist im normalen Ablauf belegt. | [Compilerursache mit Datei und Zeile](../acceptance/V6_EXPORT_TOOL_DIAGNOSTICS_PLAN.md#nachweis-im-regulären-studio) im normalen Studio belegt. [Eingabedateien des tatsächlichen Compilers je Raum und Spielstart](../acceptance/V6_EXPORT_BUILD_DEPENDENCIES_PLAN.md#nachweis-im-regulären-studio) optional im ZIP belegt. Ausgabewahl und übrige Linkeroptionen bleiben separat. Das interne v6-Ziel muss nicht als v7-Auswahl erscheinen. |
| Vorhandene Ressourcen prüfen | `rd` | Im normalen Exportbereich ein gebautes oder hochgeladenes Spielpaket prüfen, nach Raum und Typ filtern und Originaldateien einzeln oder als ZIP entnehmen. [Desktop und Handy](../acceptance/V6_EXPORT_RESOURCE_INSPECTION.md#nachweis-im-regulären-studio) bestätigen 144 Professor-Ressourcen und exakt gleiche Kostüm-Downloads. | [Original-MIDI und VOC aus den Geräte-SOUN-Blöcken zurückholen](../acceptance/V6_EXPORT_AUDIO_RECOVERY_PLAN.md#nachweis-im-regulären-studio) ist zusätzlich belegt. [Raumhintergründe als indizierte PNGs zurückholen](../acceptance/V6_EXPORT_ROOM_BACKGROUND_PLAN.md#nachweis-im-regulären-studio) und im Raumeditor wiederverwenden ist für den klassischen ScummC-Export ebenfalls belegt. [Undurchsichtige Objektzustände als indizierte PNGs zurückholen](../acceptance/V6_EXPORT_OBJECT_FRAMES_PLAN.md#nachweis-im-regulären-studio) und wieder einsetzen sind belegt. [Klassische transparente Einblendung getrennt zurückholen](../acceptance/V6_TEMPORARY_IMAGE_OVERLAY_PLAN.md#transparente-grafik-aus-einem-spielpaket-wiederverwenden) und ohne Änderung am Spielpaket wiederverwenden ist für den Leuchtturm belegt. Fremde Archivprofile und andere transparente Objektkodierungen separat prüfen. |
| Spielablauf diagnostizieren | `scvm` | [Separates Studio-Testspiel mit mehreren benannten Messwerten am selben Testpunkt](https://github.com/nauen/adventure_studio/actions/runs/48734812535/artifacts/16496442726) in Station 7 belegt. [Raum- und spielweite Abläufe prüfen](../acceptance/V6_INSPECT_RUNNING_CUES_PLAN.md#nachweis-im-regulären-studio). Normaler Export bleibt getrennt. | `scvm` ist der Interpreter/Debugger von ScummC, nicht ScummVM. [Vorhandene Diagnosefunktionen](../acceptance/V6_SCVM_DIAGNOSTICS_PLAN.md) getrennt von Startoptionen, tatsächlichen Prototypgrenzen und den Studio-Nachweisen prüfen. |

Der [ScummC-Abgleich](SCUMMC_ABGLEICH.md) enthält die zugeordneten Studio-
Zugänge und Belege. Ein fehlender Einzelnachweis ist kein automatischer
Beweis, dass eine Funktion fehlt. Nicht bereits aufgrund des Tabelleneintrags
als abgenommen werten. v7 bleibt außerhalb des Zielprofils.

Quellen: [Build-Gruppen](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/Makefile.defs),
[Quellverzeichnis der Werkzeughandbücher](https://github.com/AlbanBedel/scummc/tree/2f61ce0f7b5051e920876dc4b71935dc99f38fff/man/tools)
und [rd-Einstieg](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/rd.c#L62-L85).

Den Index aus der Originalrevision aktualisieren, ohne die Tools zu bauen:

```sh
python scripts/audit_scummc_tool_options.py /pfad/zu/scummc \
  2f61ce0f7b5051e920876dc4b71935dc99f38fff docs/scumm-v6-reference/scummc-tool-options.json
```
