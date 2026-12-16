# ST06: Schnitt der vorhandenen Evakuierung als Autor abnehmen

Vorbereitung für Phase 3. Beginnt erst nach Abnahme von Phase 2;
dieses Dokument und der Prüfhelfer sind **keine** ST06-Abnahme.

**Ausgangspunkt.** Das vorhandene, über `examples/build_station.py`
erzeugte Studio-Projekt öffnen. Im Raum Schleuse die Aktion
`Airlock | EvacuationPanel | Push` in der visuellen Timeline wählen.
Der Typ der Aktion, ihre Zustandsbedingungen und ihr existierender
Skip-/Aufräumpfad bleiben erhalten. Keine neue Testszene, kein
spielbezogener Editorcode und keine manuelle Projekt- oder ZIP-Änderung.

| In der Timeline bearbeiten | Ursprünglich | Neuer Schnitt |
| --- | --- | --- |
| Pilotin: Ziel im rechten Schott | X=504, Y=132 | X=496, Y=132 |
| Signal: Ton an Start und Stopp | EvacuationSignal | EvacuationAlternate |
| Signal: Zeitfenster vor Sound-Stopp | 3 s | 2 s |
| Kamera: Halt an der rechten Bucht | X=480 | X=472 |
| Geste/Musik: Dauer bis zur Rückkehr | 6 s | 4 s |

Die Zeitskala unterscheidet feste Dauer, parallel laufende Aktionen und
Warten auf ein tatsächlich erreichtes Ziel. Sie darf insbesondere aus
`wait_actor` und `wait_camera` weder pauschale Zeitschritte berechnen
noch bei Drag/Drop eine Wartebedingung entfernen. Die Referenzsequenz
startet den Pilotinnenlauf während des Signaltons und beendet erst
danach die Bewegung, bevor die Kamera ihre Zielposition erhält.

**Browserabnahme.** Oben genannte Änderungen ausschließlich im
regulären Studio durchführen. Absichtliche Neuanordnung und Undo
prüfen; beim abschließenden Speichern muss der erwartete Schnitt wieder
vorliegen. Projekt schließen, im selben Studio erneut öffnen, die neuen
Werte an den richtigen Spuren vorfinden, exportieren. Der
[Prüfhelfer](../../tests/check_station_timeline_contract.py) prüft
maschinenlesbar den nativen Projektstand vor und nach der Bearbeitung
und den Projektstand im tatsächlich verlinkten ZIP. Story und Assets
außerhalb der Änderungen ebenfalls byteweise bzw. semantisch
vergleichen. Audio- und Kameravorschau ersetzen den Spieltest nicht.

**Laufzeitabnahme.** Die Hashes der aus dem Browser geladenen
`.000/.001` mit den Dateien im unveränderten ScummVM vergleichen.
Bestehenden [Station-Replay](../../src/adventure_studio/scumm_station_probe.py)
für Sperre vor der Vorbereitung, sichtbare Geste, getrennte VOC-/MIDI-
Intervalle, ruhiges Audio danach, erneute gesperrte Vorbereitung und
echtes Spielende erhalten. Seine bestehenden 504/480-Zielpunkte sind
für die neue Variante Referenzwerte, keine Toleranzreserve: Die
Beobachter müssen den neuen Kamerastrip und die geänderte Weltposition
von den alten Kontrollen unterscheiden. Belege die verkürzte Geste bis
zur beobachteten Rückbewegung gegen den unveränderten Schnitt. Escape
erst während der bereits sichtbaren Geste auslösen. Normaler und
übersprungener Ablauf müssen beide die Pilotin und Kamera in die
bisherige Ausgangsposition zurückbringen, Sound und Musik stoppen,
Reparaturzustand erhalten, den Start freigeben und mit Exitcode 0 enden.
Die beiden ursprünglichen Wege bleiben Kontrollfälle.

Keine Änderung am Exportvertrag: native Actors, Costumes, Kamera,
Scripts und Audio in SCUMM v6; kein Renderfilm und kein v7.

### Übergabe vom Browser an den Spieltest

Nach der Bearbeitung das gespeicherte Studio-Projekt am Desktop (1440 px)
und in einem frischen Handy-Viewport (430 px) öffnen. Beide ZIPs müssen
bytegleich sein. Der Prüfhelfer liest direkt die unveränderten Downloads,
vergleicht die Änderungen und die übrige Story und gibt die SHA-256
des ZIP sowie seiner beiden SCUMM-Dateien an den Spieltest weiter:

```sh
PYTHONPATH=src python tests/check_station_timeline_contract.py \
  start.studio.json wieder-geoeffnet.studio.json spiel-1440.zip \
  --mobile-zip spiel-430.zip
```

Vier lokale Tests prüfen den Helfer mit dem echten Station-Ausgangsprojekt
und synthetischen ZIP-Inhalten, darunter ein verlorener Timeline-Wert und
abweichende Exportbytes. Das ist noch kein Timeline-Browser- oder Spielnachweis.

### Vorbereitet: Zeitskala aus dem tatsächlichen Ablauf

Die vorhandenen Kostüm- und Sprech-Timelines zeigen Bildfolgen; sie
ersetzen noch keine Ton-, Figuren- und Kameraspuren für die Evakuierung.
Die vorbereitete Berechnung erzeugt aus den vorhandenen geordneten
Schritten die Spur, die Position im Ablauf und bekannte Wartezeiten.
Das Signal und der Start des Pilotinnenlaufs liegen vor derselben
Wartezeit. An „Auf Figur warten“ und „Auf Kamera warten“ beginnt danach
jeweils eine neue relative Zeit, statt eine Dauer zu erfinden.
Zwei lokale Tests, darunter der tatsächliche Station-7-Ablauf,
belegen diese Berechnung. Die Anbindung an die sichtbare Oberfläche
und der veränderte native Schnitt bleiben offen.

Der bestehende Dienst zum Bearbeiten und Verschieben von Aktionen kann
auch den Timeline-Editor versorgen. Der zusätzliche Test ändert alle
vier Werte über diesen Dienst und öffnet das gespeicherte Studio-Projekt
erneut. Die vier nativen Wartepunkte haben danach weiterhin keine feste
Dauer. Die beiden neuen festen Wartezeiten erscheinen in der Zeitskala.
Das Verschieben und Zurückschieben eines Schritts lässt den Schnitt
unverändert. Das testet noch nicht die Undo-Funktion der Oberfläche.

Der Undo-Dienst für die letzte Verschiebung nutzt denselben validierten
Schritteditor für den Rückweg. Er prüft die gewählte Szene und den
Schrittstand nach dem Verschieben. Eine spätere Änderung im gleichen
Ablauf wird nicht überschrieben; Bearbeitungen an einer anderen
Interaktion bleiben beim Undo erhalten. Zwei Tests mit dem vorhandenen
Station-Projekt belegen beides. Die sichtbaren Bedienknöpfe und die
Browserabnahme bleiben offen.

Die getrennte Formularbindung für „Schritt nach vorn“, „Schritt nach
hinten“ und „Verschieben rückgängig“ aktualisiert dieselbe native
Schrittauswahl. Ein Wechsel der Interaktion verwirft den temporären
Undo-Eintrag. Der Bindungstest ist grün; die Steuerelemente sind noch
nicht im regulären Studio eingebunden.

Der vorbereitete [Browser-Test](../../tests/gradio_browser_st06_timeline.py)
öffnet die vorhandene Evakuierung, bearbeitet die vier vorgesehenen
Schritte, prüft sichtbare Spurwerte und die beiden Ereignis-Wartepunkte,
macht eine absichtliche Schrittverschiebung rückgängig und prüft das
erneut geöffnete Projekt und die bytegleichen Exporte. Der Test ist
noch nicht im Browser gelaufen; er benötigt zuerst die montierte
Timeline in der regulären Oberfläche.

### Gemessener unveränderter Vergleichsschnitt

Als Kontrolle die echte Spur `both-endings/station-evacuation-traces.json`
aus [Station-7-Artefakt 16504669862](https://github.com/nauen/adventure_studio/actions/runs/48752717897/artifacts/16504669862)
verwenden, nicht die getrennte Live-Text-Diagnosespur. SHA-256 der
Kontrollspur:
`96b2d6f2c7dcf9d74348a59cc5519046329bc998f1d8097709af887b2b58cb44`.
Mit der vorhandenen Messfunktion beobachtet: Kamera 480, Pilotin X 503,75,
Geste 6,019 s im normalen Ablauf und 1,541 s beim Abbruch; Kamera danach
wieder 160. Die veränderte Timeline ist noch nicht abgespielt.

### Vergleich auf aktuellem Phase-2-Stand

Die isolierte Zeitskala, Formularbindung, Reihenfolge und der
Export-Prüfhelfer laufen auch gegen den Produktstand
[8902073](https://github.com/nauen/adventure_studio/commit/8902073f5de4d027d31590c918fa48699db695a2)
mit 18 erfolgreichen gezielten Tests. Das Studio-Layout wurde dafür
nicht verändert; die Timeline bleibt noch nicht eingebunden.

Die unabhängige [Station-Kontrollspur 16521463896](https://github.com/nauen/adventure_studio/actions/runs/48780523900/artifacts/16521463896),
`both-endings/station-evacuation-traces.json`, SHA-256
`4d7c0a9d4a2e4468bac3abe93415738abfa88c9fd4ad8376d81a5ae81d4b7133`,
misst Kamera 480, Pilotin X 503,75 und 5,992 s bzw. 1,567 s beim Abbruch;
Kamera jeweils zurück bei 160. Der unveränderte Schnitt scheitert
bewusst, wenn er als neuer Schnitt (Kamera 472, Pilotin X 496)
übergeben wird. Weiterhin kein Nachweis für eine bearbeitete Timeline.

### Kontrolle nach Übernahme klassischer Kostümgruppen

Auch [der echte Export aus #898](https://github.com/nauen/adventure_studio/actions/runs/48829976327/artifacts/16547576169)
hat den unveränderten Schnitt: in `native-station/station-evacuation-traces.json`
(SHA-256 `a62de34dd240322176334d8f0df1135f2c4eec84ac362874f9eaa1a4b1536512`)
misst derselbe Prüfer mit der jetzt klassisch nummerierten Laufgruppe der
Pilotin Kamera 480, Pilotin X 503,75 und den Gestenhalt 6,070 s normal /
1,564 s bei Escape. Die Kamera kehrt beide Male zu 160 zurück. Der Prüfer
lehnt diese beiden Spuren für das bearbeitete Ziel 472/496 ab. Damit ist
der aktuellere Kontrollschnitt unabhängig vom alten Kostümprofil belegt,
nicht die bearbeitete Timeline.

### Auswahl und Formulardaten gemeinsam aktualisieren

Der aktuelle Interaktionseditor lädt die Schrittdaten beim
Benutzerereignis native_step.input. Ein programmatischer Wechsel des
Dropdown-Werts nach Verschieben oder Rückgängigmachen löst dieses
Ereignis nicht aus. Die Timeline-Bindung gibt daher nicht nur Projekt
und Schrittindex zurück, sondern benutzt den bestehenden
Aktions-Publisher für Index, geladene Schrittidentität und Formularwerte
im selben Ergebnis. Beim späteren Einbau bleibt native-step-editor
die gemeinsame Warteschlange.

Im Browser nach Verschieben und Undo ohne erneuten Klick auf das
Dropdown prüfen, dass der Schrittname und die geladenen Werte
zusammenpassen. Einen unmittelbar folgenden normalen Ersetzen-Vorgang
in einer Kopie ausprobieren; er darf nicht auf dem zuvor geladenen
Schritt landen. Der vorbereitete Vertrag ist keine UI-Abnahme.

## Vorbereitung auf dem aktuellen Hauptstand

Die Spuren und die Verschiebe-/Rückgängig-Bedienung sind auf den
aktuellen Studio-Ablaufeditor übertragen. Der Editor veröffentlicht
die neue Auswahl und die normalen Eingabefelder gemeinsam; es wird
kein synthetisches Auswahlereignis benötigt. Die unabhängige
Vorbereitung verändert weder Phase-2-Abnahmen noch Standard-Grenzen
des Stations-Replays: Nur bei einer ausdrücklich angegebenen
geänderten Zielposition werden andere Messwerte erwartet.

Der Browser wählt die gespeicherte Evakuierung anhand ihrer echten
Bedingungsvariante. Exportgleichheit und Durchlauf in unverändertem
ScummVM wurden auf dem Vorbereitungszweig erneut nachgewiesen.

Lokaler Chromium-Lauf bei 1440 und 430 Pixeln: vier vorhandene Schritte
geändert, eine Verschiebung rückgängig gemacht und den zurückgesetzten
Schritt ohne erneute Auswahl bearbeitet. Die geeigneten Werte erschienen
nach dem Wiederöffnen am Handy; der kanonische Vergleich fand nur die vier
beabsichtigten Änderungen und eine unveränderte Story. Zusätzlich sind
18 fokussierte Projektions-, Editor- und Eingangsvertragstests grün.

### Regulärer Export und Spieltest auf dem Vorbereitungszweig

Die [Studio- und ScummVM-Prüfung](https://github.com/nauen/adventure_studio/actions/runs/48959308591/artifacts/16611326079)
bestätigt die vier Änderungen und den bytegleichen Desktop-/Handy-Export
(SHA-256 `dc84e4de3d5c70699a4bacf92afd418fc1b6cf2eff595706ed637bd019825a69`).
Im unveränderten ScummVM erreicht die bearbeitete Szene Kamera 472 und
Pilotin X≈496. Der normale Gestenhalt betrug 3,984 s, gegenüber 6,070 s
im unabhängig gemessenen unveränderten Schnitt. Escape während der
Geste beendete den Halt nach 1,523 s. Die Kamera kehrte in beiden
bearbeiteten Läufen nach X=160 zurück; beide Enden und der
Kontrollspielstand blieben erhalten. Das ist ein durchgehender
Nachweis für diesen Vorbereitungszweig, keine Integration in
`main` und keine formale Phasenabnahme.

### Erneuter Nachweis nach den Wiederholungsaktionen (#948)

Der [Lauf für den angeglichenen Vorbereitungszweig](https://github.com/nauen/adventure_studio/actions/runs/49078322152/artifacts/16661826724)
prüft denselben normalen Editorpfad samt vier Änderungen, Verschieben,
Rückgängig und Wiederöffnen. Desktop und Handy erzeugen erneut das
bytegleiche ZIP `dc84e4de3d5c70699a4bacf92afd418fc1b6cf2eff595706ed637bd019825a69`.

Unverändertes ScummVM: bearbeitete Kamera X472, Pilotin X495,75, Halt
4,034 s normal bzw. 1,541 s nach Escape. Der Kontrollschnitt bleibt bei
6,070 s; die Kamera kehrt jeweils zu X160 zurück. Beide Enden und der
Kontrollspielstand bestehen weiterhin. Der Nachweis steht auf dem
Vorbereitungszweig; weder eine Integration in `main` noch die formale
ST06-Abnahme sind damit erfolgt.

### Erneuter Nachweis mit aktuellem Hauptstand (`9d2fc49`)

[GitHub Actions 49313062335](https://github.com/nauen/adventure_studio/actions/runs/49313062335/artifacts/16767965815) bestätigt die vier Studio-Änderungen samt Rückgängig und Wiederöffnen. Desktop und Handy erzeugen erneut das bytegleiche ZIP `dc84e4de3d5c70699a4bacf92afd418fc1b6cf2eff595706ed637bd019825a69`.

Im unveränderten ScummVM: Kamera X472 und Pilotin X495,75; Gestenhalt 3,988 s normal, 1,544 s nach Escape, gegenüber 6,070 s im Kontrollschnitt. Kamera kehrt in beiden Läufen auf X160 zurück. Beide bestehenden Enden und der Kontrollspielstand bleiben erhalten. Nur Vorbereitungszweig, keine Integration in `main` und keine formale ST06-Abnahme.

[Wiederholung nach #983](https://github.com/nauen/adventure_studio/actions/runs/49388699536/artifacts/16808277459): Die gleiche reguläre Timeline-Bearbeitung am Desktop und bei 430 px erzeugt weiterhin denselben spielbaren Export `dc84e4de3d5c70699a4bacf92afd418fc1b6cf2eff595706ed637bd019825a69`. Unverändertes ScummVM misst die neue Kamera bei 472, die Figur bei x≈496 und die Rückkehr der Kamera auf 160, jeweils mit normalem Ablauf und Escape. Beide Enden und der Kontrollspielstand bleiben erhalten. Entwicklungsnachweis auf separatem Zweig; 2-V6 bleibt Voraussetzung für Phase 3.

## Tonspur: eigener Austausch als zusätzlicher Pflichtnachweis

Die vorigen Läufe haben bereits bestätigt, dass die ursprüngliche Tonspur
während des Schnitts hörbar bleibt. Sie haben sie jedoch nicht bearbeitet.
Der erweiterte Abnahmeschnitt bietet zwei benannte Geräusche im Projektraum
an. In der regulären Schrittansicht wird das Signal beim Start **und** Stopp
durch das andere ersetzt. Nach Wiederöffnen müssen beide Zuordnungen erhalten
bleiben; die Kombination aus Kamera, Figur, Wartepunkten und geändertem Ton
muss am Desktop und bei 430 px bytegleich exportieren.
Das Spiel misst in beiden Läufen (normal/Escape) den neuen Ton im getrennten
VOC-Abschnitt vor der MIDI-Musik und verwirft den ursprünglichen.
Dieser zusätzliche Ende-zu-Ende-Nachweis steht noch aus.

### Vorbereiteter Nachweis: Tonwechsel in beiden Abläufen

Der [Browser- und ScummVM-Lauf 49708621184](https://github.com/nauen/adventure_studio/actions/runs/49708621184)
und sein [Originalartefakt](https://github.com/nauen/adventure_studio/actions/runs/49708621184/artifacts/16959660650)
belegen die reguläre Bearbeitung und das erneute Öffnen bei 1440 und 430 px.
Beide ZIPs haben SHA-256 `0c616edd0aca3726e5ce46172f36ba9b0a8f47537bbd030710e920193fc04c56`.
Der ursprüngliche Testauswerter prüfte irrtümlich die Annäherung vor dem
Tonstart. Die korrigierte Auswertung verwendet exakt dieselben
aufgezeichneten ScummVM-Spuren und misst bis vor dem unabhängig
beobachteten Gesten-/MIDI-Start. In beiden Takes enthalten je 20 getrennte
100-ms-Intervalle den ausgewählten 1130-Hz-Ton statt des alten 880-Hz-Tons.
Der unveränderte Schnitt hielt 6,070 s, der bearbeitete 4,072 s und mit Escape
1,521 s; Kamera 472, Pilotin X=495,75, beide Enden und unveränderter
Kontrollspielstand sind belegt. Der ursprüngliche Lauf bleibt rot, die
Evidenz wurde ohne neuen Export oder Eingriff in die Aufnahmen ausgewertet.
Die [gezielte Neuauswertung im CI](https://github.com/nauen/adventure_studio/actions/runs/49716481499)
ist grün und liefert den [Messbericht](https://github.com/nauen/adventure_studio/actions/runs/49716481499/artifacts/16962565417).
Dies bleibt Vorbereitung: keine Integration und keine formale Abnahme
vor 2-V6.
