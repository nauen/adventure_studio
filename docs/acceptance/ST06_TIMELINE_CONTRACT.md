# ST06 – Vorbereitung der visuellen Station-7-Timeline

Diese Abnahme ist noch offen und beginnt erst nach den nötigen Phase-2-Abnahmen.
Sie ändert kein Studio- oder Exportverhalten.

1. Das vorhandene Station-Projekt öffnen. Im bestehenden Ablauf **Luftschleuse →
   Evakuierung** die drei Spuren Kamera, Figur und Ton im zeitlichen Zusammenhang
   anzeigen. Wartepunkte wie „bis Figur/Kamera angekommen“ als Abhängigkeit
   darstellen, nicht ohne Nachweis in feste Zeitstempel umrechnen.
2. In der Timeline die Kameraposition des gehaltenen Shots von X=480 auf X=472
   und die Dauer der Musikphase von sechs auf neun Sekunden ändern. Die
   Actor-Kette, die Übergänge und die Start- und Endbedingungen unverändert lassen.
3. Regulär speichern, frisch öffnen, beide Werte und ihre Spuren wiederfinden
   und das in diesem Tab geladene Projekt exportieren. Der Browserbericht
   enthält den SHA-256 der erneut gespeicherten Datei (reopened_sha256)
   und die SHA-256 beider Spieldateien (linked_sha256). Der native Lauf
   meldet dieselben Spieldateien; compare_linked_export prüft die
   Verbindung mit dem tatsächlich wieder geöffneten Projekt. Das [Datei- und Berichtsorakel](../../tests/station_st06_timeline_oracle.py)
   lässt genau diese zwei Änderungen zu. Keine Dateien oder exportierten
   Skripte außerhalb des Studios ändern.
4. In unverändertem ScummVM Kamerafolge und gehaltenen Shot anhand der
   tatsächlichen Frames unterscheiden. Die Musikdauer gegen einen Kontrolllauf
   mit denselben Assets und Einstellungen abgleichen. Escape erst in der
   beobachtet aktiven Inszenierung auslösen; anschließend sowohl den normalen
   als auch den übersprungenen Weg bis zum bestehenden Ende spielen.
5. Dasselbe Endbild reicht nicht: Kamerarückkehr, Standpose/Position,
   beendetes Audio, Evakuierungsbereitschaft, Schleuse, Reparaturstatus,
   Inventar und beide Endläufe nachweisen. Der bisherige Station-Replay enthält
   diese Endzustände und den separaten VOC-/MIDI-Audionachweis. Das Orakel prüft auch den gehaltenen X=472-Shot in aufeinanderfolgenden
   Bildern; echte Kandidatenaufnahmen und der Browser-Workflow fehlen noch.

Der [bisherige Station-Lauf](https://github.com/nauen/adventure_studio/actions/runs/47294978512/artifacts/15822600191)
ist eine Kontrolle für das alte Spiel, nicht der Nachweis für eine neue Timeline.

## Sichtbare Spuren vor der ersten Änderung

Der [Spurvertrag für das unveränderte Station-Projekt](../../tests/station_st06_visible_track_contract.py)
ordnet dessen vorhandene Kamera-, Figuren- und Ton-Schritte ihren sichtbaren
Spuren zu. Wartepunkte und notwendige Endzustände bleiben dabei sichtbar;
sie gehen durch einen Spurfilter nicht verloren. Der Editor soll die
bestehende persistierte Schrittfolge darstellen und bearbeiten, keine zweite
unabhängige Abfolge speichern. Eine früher ausgewählte Karte darf nach einer
externen Neuordnung nicht einen anderen Schritt am selben Listenindex ändern.

Der vorbereitete [Projektionsvertrag](../../src/adventure_studio/studio_native_timeline.py)
liefert Spur, lesbaren Text und die ursprüngliche Positionsnummer je Karte.
Nur explizites Warten erhält eine Sekundenangabe; Motorereignisse wie „auf
Kamera warten“ bekommen keine erfundene Dauer. Beim Filtern bleiben
Synchronisierung und notwendige Ergebnisse sichtbar. Eine Karte enthält
eine kurzlebige Auswahlkennung, die nach Umordnen oder Wechsel der
Regelvariante ungültig ist, ohne unabhängige Sequenzen zu blockieren.
Es wurde noch keine Editoroberfläche und kein Export angepasst.

## Vorbereitete Bedienprobe

Die isolierte Vorarbeit zeigt die Reihenfolge mit benannten Spuren im normalen
Interaktionsbereich. Die beiden benötigten Zielwerte verwenden dieselbe
Validierung wie die vorhandenen Aktionsschritte. Beim Wechsel der Variante
werden überholte Karten nicht weiter bearbeitet. Der Desktop-/Mobil-Test
bearbeitet X=480 → 472 und 6 → 9 Sekunden, speichert und öffnet erneut.
Die eigentliche ST06-Abnahme braucht zusätzlich den daraus verlinkten,
in unverändertem ScummVM gespielten Export und beide Endpfade.

Die getrennte [Browserprobe](../../tests/gradio_browser_station_timeline.py)
kann mit der regulären Compiler-Konfiguration sowohl den frisch geöffneten
Kandidaten als auch das unveränderte Projekt im Studio verlinken.
[Der Spieltest](../../tests/replay_station_timeline.py) erhält genau diese
zwei ZIPs, vergleicht ihre Ressourcen-Hashes vor und nach ScummVM und
prüft die Kamerabilder, Musikdauer, die Escape-Abkürzung und beide Endläufe.
Der Diagnosezweig verändert die Produktpipeline nicht. Die vollständige
Timeline-Abnahme bleibt offen, bis auch Figuren- und Tonänderungen regulär
aus der Timeline heraus authoriert und nachgewiesen sind.

## Erweiterte Probe für Figur und Ton

Für den vollständigen Ablauf soll ein Autor über dieselbe Timeline die
erste Bewegung der Pilotin von Welt-X504 nach X500 verlegen und das
bestehende Funksignal durch einen neu importierten 1250-Hz-Testton ersetzen
(Start- und Stoppziel gemeinsam). Die Rückkehr der Figur nach X216, der
Musikstopp und die beiden Spielenden bleiben unverändert. Kamera und
Wartepunkt folgen dem ersten Szenario oben. Der
[erweiterte Vertrag](../../tests/station_st06_actor_tone_contract.py) prüft
die ursprünglichen Schrittpositionen, die tatsächlich gemessene Änderung
der Figurenposition im gehaltenen Shot und den neuen Ton anstelle des alten.
Tests mit erzeugten Negativdaten ersetzen die Browser- und Spielabnahme
dieser zwei Spuren nicht.

## Gemessen: erster Durchlauf für Kamera und Wartepunkt

Die [erste Browserprobe](https://github.com/nauen/adventure_studio/actions/runs/47498842090/artifacts/15923947523)
speicherte den vorhandenen Ablauf nach X480 → X472 und 6 → 9 Sekunden.
[Chrome bei 390 px](https://github.com/nauen/adventure_studio/actions/runs/47501049336/artifacts/15924897022)
öffnete genau diesen Stand über die reguläre Menü-Navigation und linkte
ihn erneut. [Unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47501049336/artifacts/15925522045)
spielte dieselben Ressourcen: Das Bild hielt bei X472 rund 9,1 Sekunden
statt rund 6,0 Sekunden bei X480 im Kontrolllauf. Escape kürzte weiter
ab und beide ursprünglichen Endläufe bestanden. Das ist der erste
Teilnachweis, nicht die Abnahme der Figuren- und Tonspur.

Die neue Kartenbedienung lädt den regulären Aktionseditor. Sie speichert
keine zweite Schrittfolge und zeigt Änderungen erst nach dem vorhandenen
„Ausgewählten Schritt speichern“. Die nächste Browser- und Spielprüfung
bearbeitet diese Karten direkt und prüft zusätzlich Positions- und
Tonänderungen. Die Phase bleibt bis dahin offen.

## Gemessen: alle vier Spuren über die direkten Timeline-Karten

[Chrome](https://github.com/nauen/adventure_studio/actions/runs/47506019987/artifacts/15926667689)
bearbeitete im bestehenden Station-Projekt fünf Karten (Kamera, Pause, Figur,
Ton-Start und Ton-Stopp), speicherte das Projekt, öffnete es bei 390 px wieder
und verlinkte den bearbeiteten und den unveränderten Kontrollstand. Die Karten
blieben antippbar, ohne Überbreite. Nur die geprüften fünf Werte und die neu
importierte Raumtonressource änderten sich. Das Spielformat blieb unverändert.

[Unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47506019987/artifacts/15927168842)
spielte exakt diese Ressourcen. Der gehaltene Ausschnitt wechselte von X480
auf X472 und von 6,084 auf 9,117 Sekunden; die Pilotin stand bei X499,75
statt X503,75. Der Ersatzton mit 1250 Hz war in Normal- und Escape-Pfad
messbar, der alte 880-Hz-Ton fiel dort auf unter 1 % seines Kontrollpegels.
Der Normal- und Escape-Pfad erreichten denselben erforderlichen Zustand;
beide ursprünglichen Endläufe bestanden vor und nach der Änderung.
Ergebnis, Export-Hashes und Projektvergleich wurden unabhängig nachgeprüft.

Der zusammenhängende Ablauf ist auf diesem Vorbereitungszweig belegt. Er
ist weder auf `main` integriert noch als Pflichtabnahme gezählt. Gemäß
Roadmap folgt die Integration erst nach der vollständigen Phase-2-Abnahme.

## Integrationsvorbereitung, 05.12.2026

Der Editor- und Probe-Diff lässt sich aus dem gemeinsamen Ausgangsstand
`660b426` ohne Konflikt auf den unveränderten Hauptzweig `bb0f17e`
sowie auf die vorbereiteten Änderungen für Inventarregeln und
Objektnamen anwenden. In einer getrennten lokalen Kopie mit dem
Objektnamen-Kandidaten waren zwölf gezielte Tests grün: Timeline-
Projektion, Datei-/Laufzeitorakel, Figuren-/Tonvertrag und das bestehende
Objektnamen-Formular. Das prüft nur die Vereinbarkeit der Änderungen.
Die frühere Browser-/ScummVM-Evidenz gehört weiter zum geprüften
Vorbereitungszweig. Phase 2 bleibt Voraussetzung für eine Integration.

## Integrationsvorbereitung, 06.12.2026

Der Karteneditor ist zusätzlich auf dem Stand mit den bestätigten
klassischen Verb-Einstellungen, LookAt-Bedingungen und der erweiterten
Spielvariablenzahl vorbereitet. Die normale Auswahl lädt den
Bedingungs- und Aktionsentwurf weiterhin in einer Antwort, ergänzt um
die Kartenansicht. Die Phase bleibt offen; diese Vorbereitung startet
keine erneute Laufzeitabnahme und ersetzt nicht den früheren
Chrome-/ScummVM-Nachweis auf seinem getesteten Stand.

## Vorbereitung auf den aktuellen Hauptzweig

Die vorbereitete Timeline lässt sich auf den Stand mit benannten Lauf- und
Blickzielen sowie dem reparierten Dev-Container-Start übertragen. Elf
gezielte Projektion-, Figuren-/Ton- und Laufzeitorakel-Tests sind in der
separaten Kopie grün. Die Browserprobe soll den bearbeiteten und den
unveränderten Export mit den bereits nativ geprüften Fassungen vergleichen.
Es folgt keine Integration vor der vollständigen Phase-2-Abnahme.

[Der aktuelle Chrome-Lauf](https://github.com/nauen/adventure_studio/actions/runs/47709623090/artifacts/16012224661)
hat alle vier Spuren im regulären Editor bearbeitet, bei 390 px wieder
geöffnet und erneut exportiert. Die Studio-Datei und beide ZIPs sind
bytegleich mit dem früheren Browser-Nachweis: bearbeitetes ZIP
`d634b36e1e1fc14ddd208e7fad4f107bc7ba61fc7bd3c894b30be2d265c2aa1e`,
Kontroll-ZIP
`b62be5e1307e7b5c420b0e34edf2881702a105712ed355fc6cabc2fc3a10ae2f`.
Auch die verlinkten Spieldateien stimmen exakt mit dem oben referenzierten
ScummVM-Nachweis überein. Kein redundanter nativer Lauf und keine
Phasenabnahme auf `main`.

### Verträglichkeitsprobe mit weiteren Bedingungszeilen

Der lokale Zusammenbau mit dem [Bedingungseditor-Kandidaten](https://github.com/nauen/adventure_studio/commit/708e4feb6dfe52bd1858aa988288a79fd49c7f87)
verbindet die Kartenansicht und das Laden der Bedingungszeilen ohne
zusätzlichen Zustandswechsel. Der einzige Textkonflikt im gemeinsamen
Spieltest war die Signatur der Station-Probe: Capture-Takt für die Timeline
und optionale Beobachtung nach der Schleuse bleiben getrennte Schlüsselwortparameter.
18 Projektions-, Daten- und Quelltests bestanden; neun weitere Checks
mit real geladenem Gradio bestätigten die verschachtelten Formulare und
die Abweisung eines veralteten Bedingungsentwurfs. Das war eine lokale
Integrationsprobe, keine Integration oder erneute Abnahme. Browser und
ScummVM bleiben für den späteren exakten Timeline-Kandidaten erforderlich.

## Abgleich mit dem Stand nach den Listenänderungen, 07.12.2026

[Die erneute Browserprobe](https://github.com/nauen/adventure_studio/actions/runs/47784075420/artifacts/16043587066)
auf Basis von main `2d1be9b` und dem aktualisierten Vorbereitungszweig
bestand mit der regulären verwalteten Compilerinstallation. Die regulär
bearbeiteten Karten, das mobile Wiederöffnen und beide Studio-Downloads
sind erneut bestätigt. Der Browserbericht und beide ZIPs waren vollständig
bytegleich mit der [früheren Browserprobe](https://github.com/nauen/adventure_studio/actions/runs/47506019987/artifacts/15926667689).
Damit bleiben die zugehörigen
[ScummVM-Ergebnisse](https://github.com/nauen/adventure_studio/actions/runs/47506019987/artifacts/15927168842)
für genau diese Spieldateien gültig; kein weiterer Spieltest war für
denselben Stand erforderlich. Keine Integration und keine Änderung
der Pflichtabnahme vor der vollständigen Phase 2.

## Integrationsvorbereitung, 08.12.2026

Auf dem Hauptzweig fcb292b vorbereitet, ohne ihn zu ändern. Die atomare
Auswahl der Interaktion und ihres Bedingungsentwurfs bleibt erhalten.
Der native Prüfhelfer vereint die vorhandene Nach-Alarm-Probe mit der
Timeline-Aufnahmefrequenz; 37 gezielte Modell-, Projektions- und
Orakeltests bestehen. Das ersetzt keine neue Chrome-/ScummVM-Abnahme auf
dem späteren Integrationsstand und ändert den Stand der Pflichtabnahmen nicht.

### Abgleich mit der Bildtext-Bearbeitung

Auf Basis von main ecea4f7 sind die zwei Überschneidungen bei der Auswahl
einer Interaktion geklärt. Dieselbe Auswahl lädt weiterhin die Timeline,
überschreibt aber keinen offenen Aktionsentwurf. Ein bewusst gewählter
anderer Schritt lädt seine eigenen Felder; die Bildtext-Ausrichtung und
der rechte Rand bleiben an denselben Aktionseditor gebunden.

17 gezielte Orakel-, Projektions- und Gradio-Tests bestanden. Das ist
Vorbereitung, keine neue Browser-/Spielabnahme und keine Integration
in main. Phase 2 bleibt Voraussetzung für die Phasenabnahme.

### Szenenzeit und unabhängige Hintergrundanzeige

Mit dem vorbereiteten Stand für getrennte Hintergrundabläufe wurde dieselbe
Projektdatei gespeichert, erneut geöffnet und in der Timeline von X480 auf
X472 geändert. Der Kamerabefehl liegt weiterhin zwischen Pause und Freigabe.
Die normale Schaltfrist behält ihren Standardstart; die unabhängig
weiterlaufende Wartungsanzeige behält ihren nativen Schutz beim Start.
16 gezielte Prüfungen bestanden; kein neuer Browser- oder Spielnachweis.

### Gespeicherte Raumposition bleibt ein sichtbares Ergebnis

Die neue Messaktion bleibt beim Filtern auf Kamerakarten als Ergebnis
erhalten. Ein Schnitt- oder Schwenk-Edit verändert weder Messkarte
noch Reihenfolge. Der zusammengesetzte Prüfstand behält außerdem die
Szenenpause und die einzeln davon ausgenommene Wartungsanzeige.
16 gezielte Prüfungen bestanden; kein neuer Browser- oder Spielnachweis.

### Gemerkte Figurenposition beim Kamera-Edit bewahren

Der gezielte Editortest prüft am aktuellen Phase-2-Stand: Eine Messung bleibt
beim Kamera-Filter als Spielergebnis sichtbar. Sowohl das Zurücksetzen als auch das Laufen
zu diesem Punkt gehören zur Figurenspur statt zum Ergebnis. Beide Aktionen
behalten ihre ausgewählte Figur und beide Spielwerte beim Ändern der Kamerakarte.
Dies ist eine Kompatibilitätsprüfung für die spätere Phase, keine neue
Browser-/ScummVM- oder ST06-Gesamtabnahme.

### Vorbereitet: Gemerkte Kameraausschnitte gezielt bearbeiten

Der Modelltest behandelt gemerkte Ausschnitte als Karten auf der Kameraspur.
Eine ausgewählte Karte öffnet den normalen X-Spielwert. Ein Wechsel dieses
Werts ändert weder die zweite Kameraentscheidung noch Warte- und
Figurenaktionen; die alte Kartenauswahl gilt nicht mehr. Der Zweig
setzt den Phase-2-Kameraschnitt voraus und ist noch keine Browser- oder
ScummVM-Abnahme der Zeitleiste.

### Aktueller Rätselwert neben gemerktem Kameraschwenk

Die Vorbereitung enthält den integrierten Stand der Raumpunktmessung.
Der Test wählt einen gemerkten Schwenk und ändert nur dessen Spielwert.
Die folgende Abstandsmessung bleibt auch im Kamera-Filter als Ergebnis
sichtbar. Erneutes Auswählen öffnet die beiden ursprünglichen Quellwerte,
den festen Punkt und das Ziel. Keine Änderung der normalen Scene- oder
ScummVM-Exportverträge und keine neue Phasenabnahme.

### Benannte Musikstücke auf der Tonspur (Vorbereitung)

Eine Pegelkarte zeigt den konkreten Namen des Musikstücks und öffnet
denselben regulären Picker wie der Interaktionseditor. Wenn der Autor
nur die gewählte Karte auf ein anderes Stück und einen neuen Pegel
umstellt, bleiben Start und Stopp der anderen Spur, Kamera, Figuren,
Wartepunkte und Raummusik identisch. Dies ist ein gezielter Modell- und
Projektionsnachweis auf kombiniertem Vorbereitungsstand, kein Merge und
keine zusätzliche Browser-/Spielabnahme.

### Auf den Takt einer bestimmten Spur warten (Vorbereitung)

Eine Karte zum Warten auf Musik bleibt als Wartepunkt auch in der
Kameraansicht sichtbar. Sie öffnet das ausgewählte Musikstück und den
genauen Schlag im normalen Formular. Wenn beides geändert wird,
bleiben Kamera, Umgebungsaktionen und die getrennte Fortsetzen-Karte
für das bisherige Stück unverändert. Kein Browser-/Spieldurchlauf
auf diesem kombinierten Stand und keine neue Phasenabnahme.

### Vorgemerkter Musikstart auf der Tonspur (Vorbereitung)

Eine vorgemerkte Musikaktion ist eine Tonkarte, kein Wartepunkt: Der
Ablauf läuft weiter. Die Karte zeigt die Spur, die den Schlag vorgibt,
sowie das beim Schlag startende Stück. Das Standardformular ändert
Spur, Schlag und Ziel. Kamera und die nachfolgende Statusmessung
bleiben auf ihren ursprünglichen Werten; ein alter Kartentoken ist
nach der Änderung ungültig. Noch keine zusätzliche native Abnahme
auf diesem kombinierten Vorbereitungszweig.

### Vorgemerkte Musikbefehle in der Timeline verwerfen (Vorbereitung)

Der Befehl zum Verwerfen liegt auf der regulären Tonspur und zeigt
keinen einzelnen Spieler als Ziel. Wird nur diese Karte verschoben,
ändert sich die Reihenfolge des vorgemerkten Starts und seiner
Löschung. Kamera und die anschließende Statusmessung bleiben
unverändert, alte Kartentoken werden verworfen. Lokaler
Projektionsnachweis, keine neue native Phasenabnahme.
