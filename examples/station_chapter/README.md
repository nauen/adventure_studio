# Notfall auf Station 7

**[Gemeinsame Distribution mit Studio und vier korrigierten Originalspielen (#1093)](https://github.com/nauen/adventure_studio/actions/runs/53329152439/artifacts/18477843835).** [Historische Distribution #1092](https://github.com/nauen/adventure_studio/actions/runs/53273398603/artifacts/18456965947).

**Aktueller [Spiel- und Studio-Projekt-Download](https://github.com/nauen/adventure_studio/actions/runs/53316296562/artifacts/18473667370) (#1093).**
[Aktuelle vollständige Spielabnahme, Normal-/Escape-Evakuierung und Audio](https://github.com/nauen/adventure_studio/actions/runs/53316296562/artifacts/18473288391);
[historische #1092-Spielbelege](https://github.com/nauen/adventure_studio/actions/runs/53273398603/artifacts/18456258075).
ZIP entpacken und den Spieleordner in ScummVM hinzufügen; alle Spieldateien
inklusive `.sou` zusammen im selben Ordner belassen. Das editierbare
Studio-Projekt ist separat im Download enthalten. GitHub-Anmeldung und
Repository-Lesezugriff können für Actions-Artefakte nötig sein.

## Korrigierter Spielstand nach Nutzerfeedback (#1093)

Zwei gemalte Treppen verbinden jetzt die beiden Decks im Roboterraum.
Der Weg führt tatsächlich über die Stufen; am Tisch und an den Türen
passen Bodenbereiche, Fußpunkt und Figurenmaßstab. Nach der Modulreparatur
erklärt eine neue sichtbare und gesprochene Zeile den nächsten
Reparaturschritt. Vorherige Geschichte, Hinweise, Zustandsbilder und
Originalmusik bleiben erhalten. Die reguläre Studio-Autorierung mit
Desktop-/Mobil-Export und unverändertes ScummVM haben die Reparatur,
Inventar und beide Ablaufvarianten derselben Evakuierung bestanden.

## Historische abgenommene Geschichte, Rollenstimmen und Originalmusik (#1069)

Im regulären Studio wurden Einleitung, drei NPC-Dialoge, zehn Hinweise,
fünf Objektrückmeldungen und vier weitere lesbare Sprechzeilen erstellt.
Alle sieben Sprachzeilen sind lokal in vier Rollen vertont. Vier eigene
48-Sekunden-Raumstücke werden durchgehend wiedergegeben; in der Luftschleuse
startet die zugewiesene MIDI-Partitur nur gezielt durch den Szenenablauf.
Die Raumkulisse pausiert während der Zwischenszene und wird danach
fortgesetzt. Die Pilotin steht frei vom Rückwegportal und lässt sich direkt ansprechen.
[Autorenbelege](https://github.com/nauen/adventure_studio/actions/runs/53128610642/artifacts/18397396684); Speicherung, erneutes Öffnen und bytegleicher
Desktop-/Mobilexport. [Spiel und editierbares Studio-Projekt](https://github.com/nauen/adventure_studio/actions/runs/53128610642/artifacts/18397119679).

[Native Erststrecke](https://github.com/nauen/adventure_studio/actions/runs/53129868220/artifacts/18397099532): Reparatur, beide hinter der gemalten Säule
bewegten Figuren, Einleitung, Zeitfenster, vier eindeutig identifizierte
Raumtracks einschließlich Weiterlauf über 48 Sekunden und sechs tatsächlich
gesprochene Zeilen. [Beide Endläufe](https://github.com/nauen/adventure_studio/actions/runs/53132101303/artifacts/18398459046) aus demselben echten nativen
Kontrollspielstand: Pilotengruß sichtbar/hörbar, Zeitfenster gelöst, echte
Kamerafahrt und Signalgeste, normales sowie übersprungenes Ende mit
identischem Zustandsvektor und pixelidentischem Abschlusstext (997 Pixel),
siebte Stimme hörbar. [Abschließende grüne Auswertung](https://github.com/nauen/adventure_studio/actions/runs/53133268969/artifacts/18399117551) der
tatsächlich in ScummVM aufgezeichneten WAVs: Signal-Quellenübereinstimmung
1,0 vor der getrennten MIDI-Phase (Raumton-Übereinstimmung 0,261/0,274),
danach Original-Raumton wieder 1,0 auf beiden Wegen. Die vorangegangene
Messung erfasste nur das Gehen zum Schalter; die vollständigen echten
Aufnahmen wurden erneut ausgewertet, nicht nachträglich verändert.

Studio-SHA256 `3f93c5443e6940a2c688ff77eb0e33696495cd574fda161a1099db4c4655c4db`;
Spiel-ZIP `57cafb51af204364999903c4e3cfed678af99ce053281863abdd2ae8bdc24c2c`;
gemeinsamer nativer Spielstand `b5156ccfaa12689730acc5eef5c8cc60a2eee8fb2e65e06c5d48884e432ebec7`.
Ungeführter Ersttest und künstlerische Gesamtbewertung bleiben offen.

## Gestaltete Originalwelt als Grundlage

Dieses Autorenpaket baut auf dem abgenommenen, im Studio bearbeiteten
[ST06-Schnitt](https://github.com/nauen/adventure_studio/actions/runs/50191114197/artifacts/17180372401)
auf. Die Datei `schnitt.studio.json` ist der tatsächliche Ursprung,
nicht eine neu generierte Testszene.

Die vier eigenen Originalkulissen, Lauf-/Sprechbildbögen und die
dreispaltige Sprech-/Signalpose der Pilotin sind in `source-art/`.
`authoring-art/` enthält ursprüngliche Figuren-unabhängige Objektbilder
und passgenaue Ausschnitte der eigens gezeichneten Objektzustände sowie
die auf der gemalten Säule basierende Z-Maske. Die
`station-visual-manifest.json` ist ein Autorenplan mit Eintragsnamen,
Positionen und Bildflächen; keine fertig gebaute Spielprojektdatei.
Alle Übernahmen erfolgen über die regulären Studio-Oberflächen.

## Historischer visueller und spielmechanischer Zwischenstand (#1068)

[Spiel und editierbares Studio-Projekt](https://github.com/nauen/adventure_studio/actions/runs/53113264152/artifacts/18391023512)
· [Autorenbelege](https://github.com/nauen/adventure_studio/actions/runs/53108699943/artifacts/18389741745)
· [Freistellung der Kühlmittelkartusche](https://github.com/nauen/adventure_studio/actions/runs/53113264152/artifacts/18391670764)
· [Reparatur und nativer Kontrollspielstand](https://github.com/nauen/adventure_studio/actions/runs/53113264152/artifacts/18389979785)
· [Normal- und Escape-Evakuierung, Spielbilder und Audio](https://github.com/nauen/adventure_studio/actions/runs/53114727872/artifacts/18390524708).

Die Gestaltung mit vier Originalkulissen, 17 bemalten Objektflächen und
vier vollständigen Figurenbildbögen (100 Posen) wurde im regulären
Studio gespeichert. Die Desktop- und Handy-Exporte sind bytegleich.
Die geordnete Reparatur, beide hinter der gemalten Säule bewegten
Nebenfiguren, Inventar, 12-Sekunden-Zeitfenster, die echte Kamerafahrt,
Signalgeste, Signal-VOC und separate MIDI-Phase sowie beide Endabläufe
sind in unverändertem ScummVM nachgewiesen. Beide Endläufe nutzen genau
denselben echten Kontrollspielstand SHA256
`de86091087227778b72cc02255ac6650c9c94b06be7a1e3c927a055abe3245c2`.

Dieser Zwischenstand wurde durch #1069 oben abgelöst.
