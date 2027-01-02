# SCUMM-v6-Funktionsmatrix

Einziger Katalog für Studio-Fähigkeiten und ihre Nachweise. Für den vollständigen Upstream-Umfang siehe [ScummC-Abdeckung und Quellinventur](scumm-v6-reference/SCUMMC_COVERAGE.md). Aktive Paketauswahl und CI-/PR-Konsolidierung ausschließlich in [PROJECT_STATUS.md](PROJECT_STATUS.md); Reihenfolge in [roadmap.md](roadmap.md). Historische Statusprotokolle unten sind keine aktiven Aufträge. Keine pauschale V-Freigabe.

**Priorisierungsregel (27.11.2026):** Die Matrix ist ein technischer
Abdeckungs- und Evidenzkatalog, keine lineare Entwicklungsreihenfolge.
Neue Pakete werden ausschließlich nach konkretem Nutzen für das vollständige
Referenzadventure gemäß [PRODUCT_VISION](PRODUCT_VISION.md) und dem aktiven
[PROJECT_STATUS](PROJECT_STATUS.md) gewählt. Isolierte Chore-/Pose-/Opcode-
Details ohne benötigtes Spielszenario sind zurückgestellt. Historische
Paketangaben haben keine aktive Priorität.

## Auf einen Blick: Was fehlt im Studio?

Für einen gezielten Vergleich einzelner ScummC-Namen und Werkzeuge:
[ScummC–Studio-Abgleich](scumm-v6-reference/SCUMMC_ABGLEICH.md).

ScummC ist eine Werkzeugkette. Das [Wiki](https://github.com/AlbanBedel/scummc/wiki)
stellt sie vor; die [Funktionsdokumentation im Quellbaum](https://github.com/AlbanBedel/scummc/tree/2f61ce0f7b5051e920876dc4b71935dc99f38fff/man/functions)
nennt konkrete native Befehle. Weder der Befehl noch ein positiver Test eines
einzelnen Bausteins beweist, dass Autorinnen und Autoren ihn im Studio nutzen
können. Die folgende Übersicht ist ein Einstieg in die 64 Matrixzeilen unten,
kein zweiter Studio-Katalog und keine neue Prioritätenliste. Nicht aufgeführte
ScummC-Funktionen bleiben verpflichtend; die Übersicht ist keine Scope-Grenze.

| Fähigkeit | ScummC- oder SCUMM-v6-Bezug | Was im Studio noch fehlt oder offen ist |
| --- | --- | --- |
| Raumgrafik, Hotspots, Laufwege und Übergänge (R01, R04, R08, R09, E04) | Raumressourcen, Boxen und Routen; [`setBoxFlags`](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/man/functions/setBoxFlags.xml). | Der [visuelle Raumworkflow am Leuchtturm](https://github.com/nauen/adventure_studio/actions/runs/47120175207) ist abgenommen: Grafik, Hotspot, Laufbereich und Übergang ändern, speichern, erneut öffnen und nativ spielen. Weitere ScummC-Varianten bleiben im [Abgleich](scumm-v6-reference/SCUMMC_ABGLEICH.md) separat offen. |
| Cutscenes und parallele Aktionen (S02–S09, E06) | Native Script-, Kamera- und Actor-Bausteine, z. B. [`panCameraTo`](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/man/functions/panCameraTo.xml) und [`walkActorTo`](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/man/functions/walkActorTo.xml). | Kamera, Actors und Skip-Endzustände sind teilweise vorhanden. Es fehlt die **visuelle Timeline** für mehrere Spuren, deren normaler und übersprungener Ablauf denselben erforderlichen Spielzustand erreichen ([ST06](REFERENCE_ADVENTURES.md#erweiterungen-als-autorenabnahme)). |
| Raum-Effekte (R14) | ScummC dokumentiert [Ein-/Ausblenden](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/man/functions/fadeOut.xml) und [Bildschirmwackeln](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/man/functions/setShakeOn.xml). | Studio-Aktionen und sichtbare Laufzeitnachweise für Wackeln, direktes Ein-/Ausblenden sowie ein getrennt konfiguriertes Raumwechselpaar vorhanden. Weitere Varianten offen. |
| Interaktive Musik (U02) | [`soundKludge`](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/man/functions/soundKludge.xml) ist eine Schnittstelle zu iMUSE. | Pegel, endliche Phrasenwiederholung und [Positionswechsel in der laufenden Raummusik](acceptance/V6_INTERACTIVE_MUSIC_POSITION_PLAN.md) sind für die belegten MIDI-Abläufe vorhanden. [Gezielter Start, Pegel und Stopp eines zusätzlichen Musikstücks](acceptance/V6_ADAPTIVE_MUSIC_WORKFLOW_PLAN.md#nachweis-im-regulären-studio) sind ebenfalls nachgewiesen. [Warten, Springen und Fortsetzen an einem ausgewählten Zusatzstück](acceptance/V6_NAMED_SCORE_SYNC_PLAN.md#nachweis-im-regulären-studio) sind ebenfalls im unveränderten ScummVM nachgewiesen. [Status eines ausgewählten MIDI-Stücks als Spielwert speichern](https://github.com/nauen/adventure_studio/actions/runs/48216561847/artifacts/16243419282) ist für 0/1 und bei Escape nachgewiesen. [Vorgemerkter Start an einer echten nativen Musikmarke](https://github.com/nauen/adventure_studio/actions/runs/48220796837/artifacts/16245906586) belegt auch den Status 2. Queue-Löschung und -Abfragen, weitere Profile und Pegelgruppen bleiben offen. |
| Objekt- und Verbverhalten je Spielprofil (u. a. R11, O10) | Die Engine unterstützt Varianten; Sam-&-Max-Sortierung und Klickmodell stehen separat in der Matrix. | Nicht allein aus einem Opcode oder einem anderen Spiel ableiten. Zuerst klären, was zum [gewählten SCUMM-v6-Zielprofil](scumm-v6-reference/README.md#verbindlicher-scope) gehört; Varianten nicht stillschweigend in die Pflichtliste übernehmen. |
| Compiler/Dateiformat gegenüber eigenem Produktumfang (R02, E01–E10) | [`scc`](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/man/tools/scc.xml) und Linker erzeugen die Spieldateien; interne Ressourcenformate sind keine Autorenbedienung. | Ein stabiles Paket ist Pflicht, aber kein Studio-Regler pro Compiler-Option. Vorschau, visuelle Editoren, KI und Distribution sind eigene [Produktanforderungen](PRODUCT_VISION.md#definition-der-fertigstellung-des-gesamten-produkts). |

**Wie wir fehlende Funktionen feststellen:** Für jede relevante Matrixzeile
brauchen wir getrennte Belege für **nativ im Zielprofil nutzbar**, **im Studio
bearbeitbar und speicherbar** und **im exportierten Spiel nachgewiesen**.
„Geplant“, „teilweise“ und „nicht geprüft“ sind keine Abnahmen. Wo eine Zeile
beispielsweise einen Actor-/Costume-Editor als offen führt, während die
Actor-Zeilen bereits PNG-Import und Frame-Bearbeitung belegen, ist der
konkrete Restumfang zu klären, nicht alles erneut zu bauen.

[Technische Zeilen ab Räume und Grafik](#1-räume-grafiken-und-bildkomposition) ·
[Abnahme an den drei Referenzspielen](REFERENCE_ADVENTURES.md) ·
[Aktives Paket und nächste Arbeit](PROJECT_STATUS.md).

**Repräsentative echte Autorenwege (#1066):** Große Originalkulissen
gemeinsam farbverbindlich auf die native Raumgröße bringen; Hauptfigur
direkt aus Lauf-/Sprechbogen erstellen, bestehende Standfiguren mit
eigenen gespiegelten Sprechposen bei unveränderten Bindungen gestalten;
geladene Objektpositionsentwürfe und raumlokale Hintergrundabläufe
sicher bearbeiten. Vollständige gemalte Objektbildflächen verwenden
horizontal X und in der Größe Breite/Höhe als Vielfache von 8 Pixeln
(native SMAP-Streifen). Unaligned X würde das Bild in unverändertem
ScummVM nach links versetzen; vorhandene Projekte bleiben ladbar, neue
Bildflächen werden vor der Übernahme geprüft. Die reinen logischen
Anlaufpunkte bleiben pixelgenau, auch bei mehreren Bildzuständen.
[Aktuelle reale Studio- und Drei-Spielwege-Abnahme](PRODUCT_ACCEPTANCE.md#gestalterische-spielabnahme).
**Repräsentativer Sprach- und Raumton-Autorenweg (#1067):** Vorhandene
lineare NPC-Gespräche, gewählte Spielerantworten und native Sprechzeilen
gemeinsam lokal pro Rolle vertonen; Aussprache unabhängig vom Untertitel
bearbeiten, alle Aufnahmen überprüfen und übernehmen. Eigene vorhandene
VOC-Datei im Quellraum als wiederkehrende Raumkulisse ohne Kopie nutzen.
Die tatsächlichen zwölf nativen Dialogzeilen lassen sich fest sichtbar
positionieren, ohne ihre Aufnahmen zu verändern. Reguläres Studio,
bytegleicher Export und [native Drei-Spielwege-/Audio-Abnahme](https://github.com/nauen/adventure_studio/actions/runs/53100453474)
belegen die realen Stimmen und Raumtracks einschließlich Weiterlauf.
**Repräsentativer bewegter Nebenfiguren-Autorenweg (#1068):**
Vollständige Lauf-/Sprechbildbögen für gebundene Nebenfiguren mit vier
Richtungen, stabilen Actor-Identitäten und ausdrücklich eigener
Signalpose einsetzen. Transparente Trennungen korrigieren ungleichmäßige
Bildraster; gemeinsam nutzbare Raumfarben erlauben die vollständigen
Originalfiguren bei bereits gemalten Hintergründen. [100 Posen im
normalen Studio gespeichert](https://github.com/nauen/adventure_studio/actions/runs/53108699943/artifacts/18389741745);
[aktuelle native Spielbelege](https://github.com/nauen/adventure_studio/actions/runs/53114727872)
und [verdeckte, gleichzeitig bewegte Figuren](https://github.com/nauen/adventure_studio/actions/runs/53113264152/artifacts/18389979785)
belegen die bestehenden Grundfunktionen im gestalteten Originalspiel.
**Repräsentativer Raum- und Szenenmusik-Autorenweg (#1069):**
Vorhandenen Original-VOC in vier Räumen als durchgehende Raumkulisse
übernehmen; Raummusik bei Beginn einer Zwischenszene pausieren und am
Ende fortsetzen. Die zugewiesene MIDI-Raummusik kann ausdrücklich nur
durch Abläufe statt automatisch beim Betreten gestartet werden; die
MIDI-Ressource und die vorhandene Regie bleiben erhalten. [Reguläres
Studio und bytegleicher Export](https://github.com/nauen/adventure_studio/actions/runs/53128610642/artifacts/18397119679), [tatsächliche native Musik-/Stimmen-
und Endwege](https://github.com/nauen/adventure_studio/actions/runs/53132101303/artifacts/18398459046), [abschließende Auswertung des Originalsignaltons](https://github.com/nauen/adventure_studio/actions/runs/53133268969/artifacts/18399117551)
belegen die realen Autorenschritte und sieben Sprechzeilen. 
**Erste neue Gesprächsfigur im neuen Projekt (#1070):**
Figur, erste Gesprächszeile, Inventarbelohnung und gebundene sichtbare
Nebenfigur regulär bearbeiten, lokal vertonen und als natives Spiel
ausgeben. Zugeordnete Nebenfigur ist Standardsprecher ihrer NPC-Zeilen;
explizite Rollen und Ego-Antworten bleiben erhalten.
[Echte Anlage aus leerer Story](https://github.com/nauen/adventure_studio/actions/runs/53134143905/artifacts/18399466547)
· [normaler Medienworkflow](https://github.com/nauen/adventure_studio/actions/runs/53137935393/artifacts/18401061791)
· [Desktop-/Mobilexport und unveränderte ScummVM-Abnahme](https://github.com/nauen/adventure_studio/actions/runs/53142326221).
Sichtbarer Dialog, passende Stimme, Schlüssel erst nach Gespräch und
tatsächlicher Übergang in Zielraum sind belegt.
**Örtliches Folgerätsel und neues Spielziel (#1071):**
Neues lokales Rätsel mit eigenem Objektnamen, Anschau-/Erfolgstext,
Inventarvoraussetzung und neuem Spielziel in regulärer Story-Vorschau
anlegen. Stabile bereits authorierte Weg-IDs bleiben erhalten.
[Modelltests und normaler Studio-Export](https://github.com/nauen/adventure_studio/actions/runs/53144259994),
[unveränderte ScummVM-Abnahme desselben Exports](https://github.com/nauen/adventure_studio/actions/runs/53146851094):
vorheriger Übergang, sichtbarer Hinweis, gemalte Truhe und neues Ende
durch tatsächliche Schlüsselbenutzung.
**Rätselbelohnung und verknüpftes lokales Spielziel (#1072):**
Inventargegenstand erst mit erfolgreicher Rätsel-Use-Regel erhalten,
unsichtbare Belohnung nicht anklickbar, Story-Solver und native
Rätselabhängigkeiten übereinstimmend; tatsächliche gemalte Räume bei
Zielwechsel, Speicherung und Wiederöffnung erhalten.
[Normales Studio und Stock-ScummVM](https://github.com/nauen/adventure_studio/actions/runs/53152907731)
belegen Buchaufnahme, Rückweg und Einsatz an der Karte samt tatsächlichem
neuen Bildzustand und regulärem Ende.
**Geschützte Story-Schlussregie (#1073):**
Der vorhandene native Interaktionseditor kann ein lokales Story-Spielziel als
authorierbaren Ablauf übernehmen: neue Aktionen vor dem terminalen EndGame,
bestehende Rätselvoraussetzung erhalten, ausdrückliches Zurücksetzen.
[Normales Studio und Stock-ScummVM](https://github.com/nauen/adventure_studio/actions/runs/53160337962)
belegen 17 gespeicherte Regieschritte, zwei lokal aufgenommene Stimmen,
Objektzustandsfolge, Figurenanimation und tatsächliches Ende nach der Rätselkette.
**Zusammenhängende KI-Story-Regie (#1074):** Startszene und Spielziel gemeinsam
mit Entitäten prüfen, auswählen, bearbeiten und übernehmen; native
Schlussregie bleibt geschützt. [Normale Studio-Autorenprüfung](https://github.com/nauen/adventure_studio/actions/runs/53166089150/job/164637594177)
und [ScummVM-Gesamtlauf der Funkwache](https://github.com/nauen/adventure_studio/actions/runs/53168182579/job/164645055259), einschließlich
neuer tragbarer Rätselbelohnung, Rückweg, Originalgrafik, Stimme und Spielziel.
Der korrigierte native Standardübergang zeigt auch die unteren acht Bildzeilen
nach dem Rückweg korrekt.
**Story-Bildauftrag und freigegebene Raumressource (#1075):** [Reguläres
Studio](https://github.com/nauen/adventure_studio/actions/runs/53173400842/job/164660728170) prüft das aus dem
[tatsächlichen Story-Bildauftrag](https://github.com/nauen/adventure_studio/actions/runs/53171044225/job/164653288674) erzeugte
Original-PNG, zeigt den sichtbaren Spielbereich, übernimmt die tatsächliche
Raumgrafik mit Herkunft und Inhaltshash, speichert und öffnet erneut.
[Unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/53175528421/job/164667420350) belegt den tatsächlich gemalten
Archivraum, die sichtbare Rufzeichenkarte, den Rückweg und das Ende erst
mit beiden tragbaren Hinweisen. Alte Räume, Ton und Stimme erhalten.
**Eigenständige KI-Neuanlage und tatsächliche volle Raumpalette (#1076):**
[Neues Projekt aus geprüfter Auswahl](https://github.com/nauen/adventure_studio/actions/runs/53180091682/job/164681886411) ohne
manuelles Ausgangsrätsel, [zwei Originalkulissen, Bildfreigaben,
Laufbereiche und native Objektzustände](https://github.com/nauen/adventure_studio/actions/runs/53180091682/job/164681886490), [Figuren, Originalton,
ausdrücklich geprüfte Farbangleichung und Desktop-/Mobil-Export](https://github.com/nauen/adventure_studio/actions/runs/53186806613/job/164702833468).
Bei der nativen 256-Farben-Grenze bleibt die Raumgrafik unverändert;
die ausgewählte Costume erhält im regulären Studio genau eine
sichtbar geprüfte, bestätigte Farbänderung. Der strikte Export wird
nicht abgeschwächt. [Unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/53186806613/job/164703922596) belegt
das vollständige Zweiraumspiel mit tatsächlicher Sprache, wiederholter
Originalmusik, gemalter geöffneter Tür und Teleskop-/Kometenzustand.
**Benannte editierbare Originalkostümkopie (#1077):**
Direkte Vorschau und ausdrücklich übernommene Kopie aus anderem Studio-Projekt;
34 Originalframes und zehn Gruppen der Fenna erhalten, Actor-Zuordnung
und vorhandener Dialogbezug geschützt. [Normaler Figuren-/Dialogeditor,
Desktop-/Handy-Export](https://github.com/nauen/adventure_studio/actions/runs/53190284909/job/164714039508);
[unverändertes ScummVM, vier tatsächliche Originalgesten und Spielende](https://github.com/nauen/adventure_studio/actions/runs/53192450557/job/164720707471).
Keine neue Grundfunktion oder zusätzliche Variantenpflicht.

**Story-gebundene Originalobjektbilder und gemalte Rätselzustände (#1078):**
Original-PNG ohne externe Transparenzaufbereitung, geprüfter
Story-Bildauftrag und native Raumreferenz; ausdrücklich geschützter
Bearbeitungsbereich für den gemalten Zustand. [Modell- und Studio-Abnahme](https://github.com/nauen/adventure_studio/actions/runs/53194484535/job/164727500330)
belegt tatsächliche Bildfreigaben, unveränderte Umgebung und
bytegleichen regulären Export; [unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/53194484535/job/164729149272)
bestätigt Sternscheibe und Teleskopzustand im vollständigen Spiel.
Keine neuen Opcode- oder Variantenpflichten.

**Erhalt der vorhandenen bemalten Objektposition beim Projekt-Roundtrip (#1079):**
Die reguläre 5-SETUP-Abnahme einer älteren breiten Leuchtturm-Datei
zeigte eine automatische X-Verschiebung von 200 auf 355. Der korrigierte
Story-Sync erhält bei bemalten Objekten ohne explizite Story-Position
die bereits vorhandene native Position. Eine gewollte Story-Position
bleibt änderbar. [Normaler Wheel-Studio-Export](https://github.com/nauen/adventure_studio/actions/runs/53196814382/job/164734714685),
[vollständiger nativer Spieltest](https://github.com/nauen/adventure_studio/actions/runs/53198657379/artifacts/18424843600).

**Gesprochene Regieblöcke und echte temporäre Vollbildeinstellungen (#1080):**
Sieben regulär übernommene Regieblöcke mit Figurenwendungen,
zehn neuen gesprochenen Zeilen und zwei deckenden Original-PNGs
(320×200, je 199 stabile gemalte Farben). Unveränderte bestehende
Costumes und 30 lokale Sprachaufnahmen. [Normale Studio-Autorenabnahme](https://github.com/nauen/adventure_studio/actions/runs/53205877726/artifacts/18427773599),
[Reexport auf Desktop und Mobil](https://github.com/nauen/adventure_studio/actions/runs/53208683996/job/164772411731).
Die native Hauptspielfeld-Clippinggrenze wird für die Vollbildeinstellung
temporär auf 200 Zeilen erweitert; normale kleinere Einblendungen behalten
ihren bisherigen Ausgabebereich. [Unverändertes ScummVM: beide Enden und
tatsächliche Stimmen](https://github.com/nauen/adventure_studio/actions/runs/53208683996/artifacts/18428613339),
[alle drei Ermittlungswege](https://github.com/nauen/adventure_studio/actions/runs/53208683996).
Alle gemessenen Originalbildpunkte einschließlich der unteren 56 Zeilen
stimmen mit dem jeweiligen Schlussbild überein.

**Eigenständige neue Räume, bewegliche Original-Nebenfigur und eigene
Dialoggeste (#1081):** Die Story-Komposition erhält vorhandene Actors und
Costumes und übernimmt neue; neue unbemalte Raumvorlagen werden an die
bestehende gemalte Palette angepasst. Directional-PNG-Sheets können
einem gewählten NPC statt Ego zugeordnet werden. Eine vom normalen
talk_start unterschiedliche Geste aus Slot 24 lässt sich im regulären
Dialogeditor über einen zusätzlichen nativen COST-Slot zuweisen, ohne
die ursprünglichen Lauf-/Sprechframes zu überschreiben.
[Reguläre Story- und Medienabnahme](https://github.com/nauen/adventure_studio/actions/runs/53212282543/artifacts/18430462302),
[28-Pose-Figur und Dialogbindung](https://github.com/nauen/adventure_studio/actions/runs/53217472961/artifacts/18432473795),
[Modell, Regie, sechs lokale Stimmen und bytegleicher Export](https://github.com/nauen/adventure_studio/actions/runs/53221332514),
[einheitliche native Bedienleiste und finaler Studio-Export](https://github.com/nauen/adventure_studio/actions/runs/53227889041/job/164834094979);
[unverändertes ScummVM: vier Räume, elf NPC-Positionen, drei Laufbilder
plus Stand, sichtbarer Messgerätzustand, Hinweis-/Gestenbindung,
Originalsturm nach Quellschleife und vollständiges Ende](https://github.com/nauen/adventure_studio/actions/runs/53229915923/artifacts/18437438270).
Die native Testkorrektur berücksichtigt die von ScummVM normalisierte
22050-Hz-VOC-Abtastung und beide Abtastphasen; die Identitäts- und
Kontinuitätsschwellen bleiben unverändert.

**Historische Originalspiele auf demselben installierten Studio (#1082):** Vier saubere Installationen des gleichen Wheels, reguläres Öffnen, Speichern, Wiederöffnen, bytegleicher Desktop-/Mobil-Export und vollständige native Spielwege aller vier Originalprojekte. Alle Projekt-/Spiel-/inneren Dateihashes stimmen mit den zuletzt akzeptierten Fassungen überein. [Abnahme](https://github.com/nauen/adventure_studio/actions/runs/53231301875) · [gemeinsame Distribution](https://github.com/nauen/adventure_studio/actions/runs/53231301875/artifacts/18438134887) · [endliche Acht-Aufgaben-Prüfung](PROJECT_STATUS.md#endliche-prüfung-der-acht-normalen-autorenaufgaben). Kein neuer Opcode- oder Variantenumfang.

**Spielweite klassische Präsentation (#1083):** Vorhandene Bedienleistenfarben als gemeinsame Projektvorgabe übernehmen; bewusst nur identische redundante lokale Farbabläufe ablösen, weitere lokale Inszenierung erhalten. Neue Story-Räume erben die Vorgabe. Verbindungs-/Rückwegwörter und sichtbare Portalnamen unabhängig vom Rätselerfolg im normalen Studio bearbeiten. [Modell, reguläre Studio-Abnahme und vollständiger nativer Spielweg](https://github.com/nauen/adventure_studio/actions/runs/53236865753) · [tatsächliche deutsche Aktionszeilen und Spielbelege](https://github.com/nauen/adventure_studio/actions/runs/53236865753/artifacts/18440388775). Unveränderte Altprojekte speichern bytegleich.

**Direkter überprüfter Bildauftrag aus Story-Raum und Objekt (#1084):** Ausdrücklich gewählter optionaler Anbieteraufruf, unveränderte Original-PNG-Ausgabe als unübernommener Entwurf, Herkunfts-/Auftrags-/Referenzhash und bestehende native Bildfreigabe. Die [tatsächliche fünfraumige Sternzeichen-Autorierung](https://github.com/nauen/adventure_studio/actions/runs/53239603510/artifacts/18442107438) nutzt drei originale KI-Bilder als lokale Anbieterantwort, kein Live-API-Nachweis. Schutz der echten nativen COST-RGB-Zuordnung und gemeinsam animierter Bedienleistenfarben beim Einpassen eines tragbaren Bildes. [Normale Studio-Wiederöffnung, bytegleicher Export und vollständiger nativer Spielweg](https://github.com/nauen/adventure_studio/actions/runs/53242422537/artifacts/18442808638). Art, Actor-Animation, Musik und bisherige Rätselweichen erhalten.

**Direkte überprüfte Originalfiguren aus Story-Rolle (#1085):** Sichtbarer Lauf- und Sprech-/Gestenbildauftrag mit je eigener ausdrücklicher Freigabe; zweiter Auftrag verwendet genau den sichtbaren ersten Originalbogen. [Normale Bildübernahme](https://github.com/nauen/adventure_studio/actions/runs/53245154448/artifacts/18445220114) von 28 nativen Posen mit Originalquellenhash und [vollständiger Studio-/ScummVM-Nachweis](https://github.com/nauen/adventure_studio/actions/runs/53247238757/artifacts/18445706283) zeigen Ruths eigenständigen Lauf, Stimme, Geste und notwendige Okularübergabe. Bestehende Räume, Originalfiguren, Audio und native Rätsel erhalten. Kein Live-API-Aufruf.

**Originalton direkt im Studio (#1086):** Normales PCM-WAV lokal in native 20-kHz-/8-Bit-Mono-VOC-Daten vorbereiten, tatsächliche Tonvorschau und Ziel-ID prüfen, erst bewusst übernehmen oder ersetzen. Bestehende Cue-Bindungen und alle übrigen Daten bleiben erhalten. [Regulärer Autoren- und nativer Spielnachweis](https://github.com/nauen/adventure_studio/actions/runs/53249344844/artifacts/18445469441) mit eigenständiger Meridiankammer-Musik nach Quellclipdauer, Rückweg zum Archivton und vollständigem Kometenfinale; bytegleicher Desktop-/Mobil-Export. Keine externe Übertragung.

**Aktuelle gemeinsame Requalifikation (#1087):** [Vier reguläre installierte Studio-Exporte und native Spielwege](https://github.com/nauen/adventure_studio/actions/runs/53250912819) aus demselben Wheel; exakt die vier zuvor akzeptierten Projekt-/Spiel-/inneren Dateihashes erhalten, einschließlich Ruth und Original-WAV-Ton in fünf Sternzeichen-Räumen. [Gemeinsamer Download](https://github.com/nauen/adventure_studio/actions/runs/53250912819/artifacts/18446369015). Kein neuer Opcode- oder Variantenumfang.

**Zusammenhängende Story-Kapitel (#1088):** Vorhandenes Inventar-Spielziel als erreichte Zwischenhandlung mit neuem Inventargeschenk, davon abhängigem Kapitelzugang, eigener Szene und neuem Ziel im normalen Studio prüfen und übernehmen. [Normale Studio-/ScummVM-Abnahme](https://github.com/nauen/adventure_studio/actions/runs/53257685535) in Sternzeichen mit zwei Originalkapiteln, sieben Räumen, 640-Pixel-Maschinenraum, erhaltenem Inventar und zwei notwendigen Gegenständen für die Funkrettung. [Belege](https://github.com/nauen/adventure_studio/actions/runs/53257685535/artifacts/18450630649) einschließlich sichtbarem Kometen und neuer Rettung, Musikwechsel sowie bytegleichem Desktop-/Mobil-Export. Kein neuer Opcode-Umfang.

**Geschützte Story-Belohnungsregie (#1089):** Im regulären Editor tatsächliches Inventarrätsel mit Voraussetzungen und Belohnung wählen, vorhandenen Ablauf öffnen oder mit gesprochener Zeile beginnen. Die native Use-Regel bleibt verbindlich. [Studio-/ScummVM-Nachweis](https://github.com/nauen/adventure_studio/actions/runs/53260473109): zwei getrennte native Vollbildeinstellungen (beide 1,0 Bildübereinstimmung) und beide neuen Stimmen im echten zweikapiteligen Sternzeichen, bestehende Rätsel, Audio und Inventar erhalten; Desktop/Mobil bytegleich. [Belege](https://github.com/nauen/adventure_studio/actions/runs/53260473109/artifacts/18450996929). Kein neuer Opcode-Umfang.

**Historische Distribution einschließlich Apple Silicon (#1090):** [Vier echte Linux-Studio-/ScummVM-Pfade](https://github.com/nauen/adventure_studio/actions/runs/53263273795) mit exakt aktuellem Wheel, Startskript und Compilerprofil. [Mac-Autoren-/Exportnachweis und gemeinsame Distribution](https://github.com/nauen/adventure_studio/actions/runs/53265316547) mit nativen ARM64-Compilerprogrammen, echter normaler Bearbeitung/Speicherung/Wiederöffnung/Export einer Kopie und bytegleichem ursprünglichem Desktop-/Mobil-/Linux-Export des zweikapiteligen Sternzeichens. [Gemeinsamer Download](https://github.com/nauen/adventure_studio/actions/runs/53265316547/artifacts/18453260534). Kein neuer Opcode-Umfang oder nativer Mac-ScummVM-Spieltest.

**Inszeniertes Story-Spielende als Zwischenhandlung erhalten (#1091):** [Vollständiger normaler Autoren-/ScummVM-Nachweis](https://github.com/nauen/adventure_studio/actions/runs/53270951630). Neue geprüfte belohnungsabhängige Kapitelfortsetzung bewahrt vorhandene Use- und Regieschritte einschließlich Originalbildern und Stimmen, verlagert nur das terminale Spielende, lehnt andere Zielwechsel ab. Acht Räume, drei Kapitel; beide früheren Vollbildeinstellungen, neuer Schlüssel, gemalter Archivgang, Raumton, Rückweg und Sternbuch-Ende in stock ScummVM. Aussprachekorrektur zeigt gespeicherten Sprechtext, bytegleicher Desktop-/Mobil-Export. [Spielbelege](https://github.com/nauen/adventure_studio/actions/runs/53270951630/artifacts/18455371260). Kein neuer Opcode-Umfang.

**Historische gemeinsame Distribution und Spieler-Save/Load (#1092):** [Vier Linux-Studio-/ScummVM-Pfade, Apple-Silicon-Autorenbearbeitung und Gesamtpaket](https://github.com/nauen/adventure_studio/actions/runs/53273398603). Reproduzierbare acht Räume/drei Kapitel, echter nativer Spielstand nach Rettung, vollständiger Neustart mit acht Inventargegenständen, erneut sichtbarer Schlüsselhinweis und gespieltes Ende. [Gemeinsamer Download](https://github.com/nauen/adventure_studio/actions/runs/53273398603/artifacts/18456965947) · [Spielbelege](https://github.com/nauen/adventure_studio/actions/runs/53273398603/artifacts/18456481741). Kein neuer Opcode-Umfang; 13/13 technische Pflichtabnahmen und acht repräsentative Grundaufgaben bleiben erfüllt.

**Spielerfeedback-Korrekturen (#1093):** vorhandene native Grundfunktionen
in normalen Autorenflächen zusammen nutzbar: alle Objektbild-Anlaufpunkte
gemeinsam setzen, proportionale Kostüme und SCAL-Perspektive, verbundene
Laufbereiche, gemalte/bestehende Farbzyklus-Bereiche neu prüfen, bei
gesperrter Interaktion kontrollierte Rückmeldung, vorhandene Rollenstimmen
auch für ausgewählte Aktionsbeschreibungen, Inventarquellenwechsel bei
erhaltener Kapitelregie und korrekte zweite Inventarquelle in der
deutschen Aktionsleiste. Repräsentativ im tatsächlich gespielten
[Station 7](https://github.com/nauen/adventure_studio/actions/runs/53316296562/artifacts/18473288391),
[Professor](https://github.com/nauen/adventure_studio/actions/runs/53309161940/artifacts/18471213454)
und [Sternzeichen](https://github.com/nauen/adventure_studio/actions/runs/53316295800/artifacts/18473269921)
belegt. Leuchtturm: [vollständiger nativer Nachweis](https://github.com/nauen/adventure_studio/actions/runs/53323603694/artifacts/18476293443),
vollständige Rettung erreicht.
Alle vier bytegleichen Projekte und Spiel-ZIPs sind in der [gemeinsamen #1093-Distribution](https://github.com/nauen/adventure_studio/actions/runs/53329152439/artifacts/18477843835) enthalten; die tatsächliche installierte Studio- und Mac-Exportabnahme ist belegt.

Diese Nachweise erweitern die Autorenwege vorhandener Grundfunktionen;
sie eröffnen keine weitere Opcode-Variantenmatrix.

## Statusmodell

| Status | Bedeutung |
| --- | --- |
| **A** | Quellcodepfad analysiert; relevante Dokumentation verlinkt |
| **I** | Im allgemeinen Adventure-Studio-Projektmodell **und** Export vorhanden (ggf. begrenzt) |
| **T** | Ein gezielter automatisierter Test existiert und war grün |
| **V** | Funktion im tatsächlich exportierten Spiel in stock ScummVM visuell/interaktiv nachgewiesen |
| **–** | Nicht nachgewiesen oder noch offen; bedeutet nicht, dass der native Opcode fehlt |

Zellen markieren **belegte Teilfähigkeiten**, keine universelle
SCUMM-v6-Abdeckung. `I/T/V (Teil)` bedeutet bewusst eine begrenzte
Implementierung. Für „fertig“ müssen der ausgewiesene Zielumfang und
die konkreten Akzeptanzkriterien nachgewiesen sein. Bestehende
CI-Workflows gelten nicht automatisch als erfolgreiche aktuelle Runs.

Die folgenden Nachweise stammen aus den früheren
[Source-Audits](scumm-v6-source-audit.md),
[Ressourcen-Audits](scumm-v6-export-gap-analysis.md),
dem sichtbaren Projektmodell und der
[bestehenden Roadmap](roadmap.md). Bei Änderungen bitte Links auf
konkrete Tests/Commits ergänzen, nicht nur Statusbuchstaben setzen.

## 1. Räume, Grafiken und Bildkomposition

| ID | Fähigkeit | Analyse | Studio | Test | ScummVM | Nächstes Gate |
| --- | --- | --- | --- | --- | --- | --- |
| R01 | Indizierte Room-Bitmaps/Paletten | A | I (Teil: #383 Studio-PNG/JSON-v1/Story/ScummC; indiziertes BMP/PNG ohne Neuindizierung) | T (Teil: [Core](https://github.com/nauen/adventure_studio/actions/runs/46126605994), [Native/Studio](https://github.com/nauen/adventure_studio/actions/runs/46126610242), [Main-Core](https://github.com/nauen/adventure_studio/actions/runs/46136138257) grün) | V (Teil: #335, 256 tatsächlich genutzte Farben, [Native 45908457318](https://github.com/nauen/adventure_studio/actions/runs/45908457318); #383 eigenes PNG persistent im regulären Studio, [ScummVM](https://github.com/nauen/adventure_studio/actions/runs/46126610242/artifacts/15256301668), [Chrome](https://github.com/nauen/adventure_studio/actions/runs/46126610242/artifacts/15256501215)) | #383 integriert (d61b065); #384 integriert (99fd276), [Chrome](https://github.com/nauen/adventure_studio/actions/runs/46147199272/artifacts/15264253049) und [ScummVM](https://github.com/nauen/adventure_studio/actions/runs/46147199272/artifacts/15264142721) 640→960×200, sechs RGB-Messungen jenseits X=640; [Pflicht-CI](https://github.com/nauen/adventure_studio/actions/runs/46147199272) und [Main-Core](https://github.com/nauen/adventure_studio/actions/runs/46158049856) grün. Feste Palettenplätze und Pixelindizes: [Chrome](https://github.com/nauen/adventure_studio/actions/runs/47245640455/artifacts/15793171923) und [verlinktes APAL/Stock ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47245640455/artifacts/15793644857) mit beiden Leuchtturm-Endläufen. R01 bleibt Teilfähigkeit. [Gemeinsame Aufbereitung vier eigener Raum-/Objektbilder](https://github.com/nauen/adventure_studio/actions/runs/52281953949/job/161684154897): 199 gemeinsame Kunstfarbplätze, 750 Farbzykluspixel erhalten, Browser-Speichern und unverändertes ScummVM bestanden. |
| R02 | SMAP-Strip-Encoding und Ressourcenblöcke | A | I via ScummC | T (Teil) | V (Teil) | Unabhängiger Binär-Roundtrip P0.1 |
| R03 | 8-Pixel-Breitenvalidierung | A | I (RoomGeometry; #384 horizontale PNG-Erweiterung, gleiche Höhe, 8er-Schritte bis 3280, keine Verkleinerung) | T (Core, Chrome und Native/Studio #384 grün) | V (Teil: [stock ScummVM 640→960×200](https://github.com/nauen/adventure_studio/actions/runs/46147199272/artifacts/15264142721)) | #384 integriert (99fd276); nicht alle zulässigen Breiten nativ nachgewiesen; dynamische Bewegung im neuen Raumabschnitt offen. |
| R04 | Mehrere Räume und Entry-/Exit-Scripts | A | I (Teil: #386 Ausgangspositionen, #389 individuelle Ankunft, #393 freie Verbindungen anlegen/ändern/entfernen; Studio/JSON-v1/Story-Sync/ScummC; LH04 [#414](https://github.com/nauen/adventure_studio/issues/414): lineare freie Passagen ohne Inventar, Vier-Raum-Referenz implementiert; L07.3 #543 Ein-Raum-Story mit explizitem lokalem Ende, L08 [#545](https://github.com/nauen/adventure_studio/pull/545) 3be6fea: 126 Autorenräume aus klassischer v6-Direkt-ID-Grenze minus Bootstrap, [native Grenzabnahme GREEN](https://github.com/nauen/adventure_studio/actions/runs/47015205242/artifacts/15674524947), [Core GREEN](https://github.com/nauen/adventure_studio/actions/runs/47014574498); PF02 [#425](https://github.com/nauen/adventure_studio/pull/425) freie WalkTo-Passage mit explizitem Zustands-Guard und Erfolgsschritten; PF03 [#426](https://github.com/nauen/adventure_studio/pull/426) zusätzliche native Besitzbedingungen; Referenzpfade nachgewiesen; L07.1 [#539](https://github.com/nauen/adventure_studio/pull/539) verzweigte Raumstruktur mit eindeutigen Eltern, gemeinsamen Layout-/Inventarvertrag und editierbare freie Passagen integriert (0d9bb74), Core/Native-Hub GREEN nach #540 (7a465e0); L07.2 #541 d75196a mehrere Eingänge und Zyklen mit nativen Traversierungs-Guards; L07.3 [#544](https://github.com/nauen/adventure_studio/pull/544) cc78afe finale Passage statt mehrdeutigem Zielraum, authorierte Guards und Vorschau konsistent, [native Passagen GREEN](https://github.com/nauen/adventure_studio/actions/runs/47015205242/artifacts/15674524947), [Core GREEN](https://github.com/nauen/adventure_studio/actions/runs/47014574498)) | T (Core, Chrome, Native/Studio und Main-Core grün) | V (Teil: [Ankunft und Rätsel-Rückwege](https://github.com/nauen/adventure_studio/actions/runs/46286190009/artifacts/15320955467); [freie Hin-/Rückwege, Zieländerung, Löschung](https://github.com/nauen/adventure_studio/actions/runs/46304749042/artifacts/15327772583)); [LH-Abnahme](https://github.com/nauen/adventure_studio/actions/runs/46968475873/job/143776066360) und [PF-Abnahme](https://github.com/nauen/adventure_studio/actions/runs/46968475873/job/143776066825) (freie Passagen, Guards und Rückkehr) (integriert #533/#536); [L07.1 beide Hub-Reihenfolgen](https://github.com/nauen/adventure_studio/actions/runs/47001684932/artifacts/15669597848); [L07.2 beide Zyklusreihenfolgen inkl. Save/Load](https://github.com/nauen/adventure_studio/actions/runs/47007118887/artifacts/15672537727) | #393 integriert (aec5ebb); [Chrome](https://github.com/nauen/adventure_studio/actions/runs/46304749042/artifacts/15327965249). Dekorationsobjekt bleibt beim Entfernen erhalten; generierte Rätselpfade unverändert. [#794](https://github.com/nauen/adventure_studio/pull/794): gewöhnlicher Ausgang mit wählbarem Ankunftsobjekt; [Chrome und stock-ScummVM](https://github.com/nauen/adventure_studio/actions/runs/48259142237/artifacts/16261739022) bestätigen zwei Objektpositionen, verschlossenen Zweig und Rückwege. Allgemeine Script-Lifetime weiterhin offen. |
| R05 | Objektbilder mit mehreren States | A | I (Teil) | T | V (Teil) | N Zustände/Parent-States [#613 Teilnachweis](https://github.com/nauen/adventure_studio/actions/runs/47285083194/artifacts/15817347891): exakt gewählter Objekt-Palettenplatz durch statischen Raumhintergrund im exportierten Bild ersetzt, übrige Pixel unverändert. [#616 Teilnachweis](https://github.com/nauen/adventure_studio/actions/runs/47287135318/artifacts/15819841967): native IM01-Notiz aus BMP und PNG behält gleichfarbige Plätze getrennt, zwei Gegenproben mit 98/98 Innenpixeln. [Vollständig bemalte native Objektfläche, IM01/IM02, Klickziel und Sichtbarkeitsabhängigkeit im normalen Studio](https://github.com/nauen/adventure_studio/actions/runs/53075552768/job/164352961500): Werkstatttür und Schublade, tragbarer Signalzettel im unveränderten ScummVM. |
| R06 | ZPxx-Masken der Raumgrafik | A (Teil: ScummC ZP01–ZP09 theoretisch; stock-ScummVM-v6 `Gdi::getZPlanes()` dekodiert ZP00–ZP04) | I (Teil: Studio-PNG → RoomAsset/JSON/Story → produktive ScummC-ZP01–ZP04, BOXD-Indizes 1–4; #218 bewahrt ZP05+ im Modell und blockiert inkompatiblen nativen Export vor Dateierzeugung; #220 zwei, #222 drei, #224 **vier** unabhängig authorierte PNG-Masken gleichzeitig in einem Spiel) | T (Teil: #242 auf Head `ee556e9` Core Push/PR, Gradio Push/PR, Inventar-/Dialog-PR und komplette native Push-/PR-CI grün (nativer PR-Vollretry ohne Codeänderung); Einzelmasken #198/#204/#208, Guard #218, simultane Kombinationen #220/#222; #224 Core Push `43335928391` und PR `43335934134` grün, vollständige native Push-/PR-Runs `43335928210`/`43335934414` je **104/104 grün** auf finalem Head `4590d046`) | V (Teil: [#242](https://github.com/nauen/adventure_studio/pull/242) Studio → JSON-v1/Story → ScummC-v6 → unverändertes ScummVM: weltfeste ZP01-Maske bei Kamera X=160→480→160 und Actor-Welt-X=390, Hinweg/Fernziel/Rückweg je 0 maskierte gegen 1540 transparente/wrong-box Actor-Pixel; [PR-Art. 14222939675](https://github.com/nauen/adventure_studio/actions/runs/43861497378/artifacts/14222939675), [Push-Art. 14223407787](https://github.com/nauen/adventure_studio/actions/runs/43861486561/artifacts/14223407787), Squash `9676b0e`; Einzelmasken ZP01–ZP04 in ScummVM belegt; #220 zwei simultan, #222 drei simultan, #224 **vier simultane ZP01–ZP04** einschließlich Actor-Walkbox-Ziele und Rückweg in einem unveränderten stock-ScummVM-Spiel mit je vier Einzelkontrollen + transparenter Kontrolle: [Artifact 13997602214](https://github.com/nauen/adventure_studio/actions/runs/43335934414/artifacts/13997602214) alle vier aktiv Box2/3/4/5 `100/100/100/100` gegen transparent `1616/1332/1516/1300`; Rückweg Box4/5 `100/100` gegen transparent `1572/1300`; `native_simultaneous_four_room_masks_passed=true`; #216 ZP05 stock-v6-negativ) | R06 stock-v6-ZP01–ZP04 gleichzeitig bewiesen, **kein universeller R06-Abschluss**: ZP05–ZP09 in stock-v6 nicht renderbar und sicher gesperrt. #224 erste native Versuche mit falsch gesetzten Walk-/Screenshot-Koordinaten rot, finaler Rückweg-Fix ohne Abschwächung des Prüfkriteriums grün. [#239](https://github.com/nauen/adventure_studio/issues/239)/[#242](https://github.com/nauen/adventure_studio/pull/242) als einzelnes R06-Kamerapaket abgeschlossen und auf `main` integriert (`9676b0e`), native Push- und PR-Gesamt-CI auf finalem Head `ee556e9` grün. Weltfester ZP01-Maskennachweis über Pan und Rückweg **nur für belegten Actor-/BOXD-/ZP01-Fall**, kein allgemeiner Abschluss bewegter Actors, weiterer Maskenkombinationen oder ZP05+; nächstes Paket erst nach separater Priorisierung, kein NPC-Komfort; **Historisches Folgepaket [#261](https://github.com/nauen/adventure_studio/issues/261), [PR #262](https://github.com/nauen/adventure_studio/pull/262):** Modell/Studio/JSON-v1/Story/ScummC für vier ZP01–ZP04 auf fünf BOXD/BOXM-Walkboxen während X=160→480→160 implementiert. [Native 45019052534](https://github.com/nauen/adventure_studio/actions/runs/45019052534) erzeugte **12 echte stock-ScummVM-Spiele** samt Screenshots/Report ([Artefakt 14752699463](https://github.com/nauen/adventure_studio/actions/runs/45019052534/artifacts/14752699463)); ZP01–ZP03 maskiert 0 Actor-Pixel, ZP04 maskiert 296 gegenüber 1540 Kontrollpixeln, auf Hin- und Rückfahrt. Kein vollständiges V-Gate: CI wurde durch den unpassenden Start-/Endbild-Farbunterschied bei absichtlich geschlossener Kamerafahrt blockiert (`scroll_expected=false`). Akzeptanz verwendet jetzt tatsächliche Frame-Variation sowie zeitgeordnete ScummVM-Kamerapositionen; **damals finaler Core/Native/Studio-Lauf ausstehend**, R06 bleibt Teilfähigkeit bis grün. ZP05+ weiter fail-closed, keine parallelen Features; aktueller integrierter Teilnachweis #325 (Native 45960522776, Positions-Artefakt 15180507693); #326–#331 fünf aktuelle native Gameplay-Teilnachweise auf addbb41 grün; Gesamtgates/Integration offen; #332 native Animationsgeschwindigkeit im Einzeltest grün; #350, #353 und #355 Einzel-Gameplay grün; aktuelle Gesamtgates offen; #352 Laufstopp in Abnahme (Pixelmess-Fix ba149f5); #357 in Abnahme; keine V-Erweiterung vor Integration; #352 nativer Stopp/Escape/Wiederaufnahme auf 18ae36b belegt (15200678329); #357 native Richtungssperre/Escape auf 3e6111c belegt (15200322612); Gesamtgates offen. #359 Standanimations-Zuordnung auf f20015f in stock ScummVM belegt (Artefakt 15201809120, fünfmal je 1536 Pixel in Original/Alternativ/Original, Escape 5,203 s); Gesamtgate offen. ; #352 Geometry-Gesamtgate rot, unabhängige B-Spur nach A-Abgang korrigiert auf 3850258 (Artefakt 15204131608), Gameplay weiterhin auf 18ae36b belegt, neue Pflichtgates offen ; #336 Final-Follow Escape auf a9545ca vollständig grün (15170594328), auf main 3735708 übertragen (f24cd3d), erneute Gesamtgates offen ; #359 separates Camera-Resume-Gate rot, Abtastungsfix 3ada837 (15205080791), Stand-Gameplay belegt; #368 native Laufanimations-Zuordnung auf a39c1a2 implementiert, neue Gameplay-Abnahme offen |
| R07 | Objektbilder mit Z-Masken | A (ScummC `imgdecl`/`scc_roobj_state_gen_imnn`) | I (Teil: **IM02/ZP04 #258 integriert und nativ abgenommen**;  **IM01/ZP04 #256 nativ abgenommen und auf main gemergt, eigene vierte PNG-/JSON-/Story-Maske bis produktiven ScummC-IM01-Export**;  **IM02/ZP03 #254 nativ abgenommen und auf main gemergt; eigenes PNG/JSON-/Story-Feld, unabhängiger ScummC-Open-State bis ZP03**;  [#251](https://github.com/nauen/adventure_studio/pull/251) gemergtes IM01/ZP03: unabhängig authorierbare dritte PNG-Maske für Grundbild via RoomHotspot, Gradio-PNG-Auswahl, JSON-v1/Story-Roundtrip und produktiver ScummC-Writer mit eigenem `CurtainZ03.bmp`; **abgenommen und auf main gemergt**; R07.3 zweites unabhängiges IM01/ZP02-PNG → RoomHotspot/optionales JSON-v1/Story-Feld → produktive ScummC-IM01 mit ZP01 und ZP02; R07.1 Studio-PNG → IM01/ZP01; R07.2 zwei unabhängig authorierte PNG-Masken für Grundbild und vorhandenen Open-State → RoomHotspot/JSON/Story → IM01/IM02 mit je eigener ZP01) | T (Teil: **#257 Core-/Chrome-/Native-Gesamt-CI noch ausstehend**;  **#256 Core 44208784590 und vollständige Chromium-/Native-/Dialogue-/Inventory-CI 44208821207 Versuch 2 erfolgreich**;  **#254 Core [44192422484](https://github.com/nauen/adventure_studio/actions/runs/44192422484) und vollständige Chromium-/Native-/Dialogue-/Inventory-CI [44192469948 (Versuch 2)](https://github.com/nauen/adventure_studio/actions/runs/44192469948) erfolgreich**;  #251 finale Core-CI [44181354103](https://github.com/nauen/adventure_studio/actions/runs/44181354103) und Browser-/4-Shard-Native-CI [44181364538](https://github.com/nauen/adventure_studio/actions/runs/44181364538) vollständig erfolgreich; die vorher abgeschlossene [CI-Konsolidierung #252](https://github.com/nauen/adventure_studio/pull/252) mit [vier grünen nativen Jobs](https://github.com/nauen/adventure_studio/actions/runs/44172203547) ist nur Infrastruktur-, **kein #251-Produktnachweis**; #246 finaler Head `fb83a41`: Core Push/PR, Gradio Push/PR, Inventar PR, Dialog PR nach unverändertem Retry und native PR komplett [118/118 grün](https://github.com/nauen/adventure_studio/actions/runs/43906300863), keine Reviewthreads; R07.1 PR #200 grün; R07.2 sieben finale Checks auf Head `48134c0` grün – Core 2×, Chromium 2×, Dialog, Inventar, native; PR #206 Merge `6350537`) [Chrome-Roundtrip nach Upload-Korrektur](https://github.com/nauen/adventure_studio/actions/runs/49840270753/artifacts/17020397207): IM01–03/ZP01–04 einschließlich visueller Ebenentrennung gespeichert und wieder geöffnet. | V (Teil: **#257 drei unabhängige stock-ScummVM-Kontrollen BOXD4/maskiert, transparent, falsch BOXD3 implementiert, Gameplay-Nachweis offen**;  **#256 drei unabhängige stock-ScummVM-IM01/ZP04-Spiele erfolgreich: BOXD4 0, transparent 1476, falsch BOXD3 1476 Actor-Pixel, `native_im01_zp04_passed: true`, [Artefakt 14385274768](https://github.com/nauen/adventure_studio/actions/runs/44208821207/artifacts/14385274768)**;  **#254 drei unabhängige stock-ScummVM-IM02/ZP03-Kontrollspiele erfolgreich: BOXD3 maskiert 0, transparent 1476, falsch BOXD2 1476 Actor-Pixel; `native_im02_zp03_passed: true`; [Artefakt 14376593665](https://github.com/nauen/adventure_studio/actions/runs/44192469948/artifacts/14376593665)**;  #251 IM01/ZP03-Gameplay in drei getrennten stock-ScummVM-Kontrollspielen **nativ bestätigt**: BOXD3 maskiert 0 Actor-Pixel, transparente ZP03 1556 und falscher BOXD2 1556, `native_im01_zp03_passed: true`; [Artefakt 14372951461](https://github.com/nauen/adventure_studio/actions/runs/44181364538/artifacts/14372951461) und [Browser 14373241003](https://github.com/nauen/adventure_studio/actions/runs/44181364538/artifacts/14373241003); #246 echte Chrome-PNG-Authoring/JSON-Reimport mit drei getrennt erhaltenen IM01-ZP01/IM01-ZP02/IM02-ZP01-Masken und drei produktiv exportierte stock-ScummVM-Gegenproben: Actor 0 bei ZP02/BOXD2, 1476 transparent, 1476 falscher BOXD1 ([Native-Artefakt 14244672820](https://github.com/nauen/adventure_studio/actions/runs/43906300863/artifacts/14244672820)); IM01 stock ScummVM `43225198702` mit 1476→0 Actor-Pixel; IM02 separate zweite Maskenvariante vs transparentem Kontrollfall in stock ScummVM `43260630627`; echter Editor-Export/Wiederöffnung in Chrome `43260617357` und `43260633388`) | **Einzelpaket [#245](https://github.com/nauen/adventure_studio/issues/245)/[#246](https://github.com/nauen/adventure_studio/pull/246) nativ vollständig abgenommen**, Squash [7b38872](https://github.com/nauen/adventure_studio/commit/7b3887210c5df52e71062bc4e1c0eab5e4fcccbc) gemergt; echte Studio-/JSON-/ScummC-/stock-ScummVM-Kette einschließlich Gegenproben; R07 bleibt Teilfähigkeit. **Nativ abgenommenes Paket [#247](https://github.com/nauen/adventure_studio/issues/247): Open-State IM02/ZP02 per Studio-PNG/optionalem JSON-v1-Feld bis produktivem ScummC-Writer und drei stock-ScummVM-Controls; [PR #248](https://github.com/nauen/adventure_studio/pull/248) finaler Head `e377a25`: Core, Gradio, Dialog, Inventar, CHAR, Multilingual und [native Gesamt-CI](https://github.com/nauen/adventure_studio/actions/runs/43930792577) grün; drei unveränderte ScummVM-Kontrollspiele [Artefakt 14256040233](https://github.com/nauen/adventure_studio/actions/runs/43923787336/artifacts/14256040233): 0/1476/1476 Actor-Pixel für BOXD2-Maske/transparente ZP02/falschen BOXD1; Squash `6d23500` gemergt. R07 insgesamt weiterhin Teilfähigkeit.** **IM01/ZP03 [#251](https://github.com/nauen/adventure_studio/pull/251) nativ abgenommen und Squash [48ea235](https://github.com/nauen/adventure_studio/commit/48ea23525e4f71b19e25a38ae407d9d86c17a17b) gemergt**, Issue #250 geschlossen. **IM02/ZP04 #258** ist mit Modell/Studio/JSON/ScummC, drei stock-ScummVM-Kontrollspielen und vollständiger CI nativ abgenommen (Squash `7527b8d`, Run `44218026305`, 0/1476/1476 Actor-Pixel). IM03 #348 vollständig als Einzelpaket auf main integriert ([19b887f](https://github.com/nauen/adventure_studio/commit/19b887f7c23985e1a0e53e127e4efe2d70763ed1), PNG/JSON-v1/Story/Writer/Zustandsaktion); [Core](https://github.com/nauen/adventure_studio/actions/runs/46059721878), [Native/Studio](https://github.com/nauen/adventure_studio/actions/runs/46059728975), [Main-Core](https://github.com/nauen/adventure_studio/actions/runs/46074285907) grün; [Gameplay](https://github.com/nauen/adventure_studio/actions/runs/46059728975/artifacts/15228222323): 4096 Pixel je Zustand 1→2→3→1; R07 bleibt V (Teil); #363 IM03/ZP01 vollständig als Einzelpaket integriert ([5160ba5](https://github.com/nauen/adventure_studio/commit/5160ba50f13e6a63348663ac2e3bc8c3162efcc7)); [Core](https://github.com/nauen/adventure_studio/actions/runs/46076209058), [Native/Studio](https://github.com/nauen/adventure_studio/actions/runs/46076214643) und [Main-Core](https://github.com/nauen/adventure_studio/actions/runs/46087334183) grün; [ScummVM](https://github.com/nauen/adventure_studio/actions/runs/46076214643/artifacts/15235770578) 108/1388/1388 sichtbare Actor-Pixel, [Chromium](https://github.com/nauen/adventure_studio/actions/runs/46076214643/artifacts/15235916147); #364 IM03/ZP02 vollständig als Einzelpaket integriert ([02103c0](https://github.com/nauen/adventure_studio/commit/02103c0a8b9feb54c6606dd2118ed03c8fe9cfb7)); [Core](https://github.com/nauen/adventure_studio/actions/runs/46088984888), [Native/Studio](https://github.com/nauen/adventure_studio/actions/runs/46088991186) und [Main-Core](https://github.com/nauen/adventure_studio/actions/runs/46099430752) grün; [ScummVM](https://github.com/nauen/adventure_studio/actions/runs/46088991186/artifacts/15240830887) 108/1388/1388 sichtbare Actor-Pixel, [Chromium](https://github.com/nauen/adventure_studio/actions/runs/46088991186/artifacts/15240507815); #365 IM03/ZP03 vollständig als Einzelpaket integriert ([f38cceb](https://github.com/nauen/adventure_studio/commit/f38cceb11036364670615840b5c6a18ab1de43eb)); [Core](https://github.com/nauen/adventure_studio/actions/runs/46100777990), [Native/Studio](https://github.com/nauen/adventure_studio/actions/runs/46100782325) und [Main-Core](https://github.com/nauen/adventure_studio/actions/runs/46109547164) grün; [ScummVM](https://github.com/nauen/adventure_studio/actions/runs/46100782325/artifacts/15245835046) 108/1388/1388 sichtbare Actor-Pixel, [Chromium](https://github.com/nauen/adventure_studio/actions/runs/46100782325/artifacts/15245895232); #366 IM03/ZP04 vollständig als Einzelpaket integriert ([6cd269f](https://github.com/nauen/adventure_studio/commit/6cd269fe6552bd776e1c1360a658b801147a913b)); [Core](https://github.com/nauen/adventure_studio/actions/runs/46110841737), [Native/Studio](https://github.com/nauen/adventure_studio/actions/runs/46110847056) und [Main-Core](https://github.com/nauen/adventure_studio/actions/runs/46119493770) grün; [ScummVM](https://github.com/nauen/adventure_studio/actions/runs/46110847056/artifacts/15249702989) 108/1388/1388 sichtbare Actor-Pixel, [Chromium](https://github.com/nauen/adventure_studio/actions/runs/46110847056/artifacts/15249319901); [Actor-Animationsprüfung](https://github.com/nauen/adventure_studio/actions/runs/46110847056/artifacts/15252384439) ebenfalls grün, historische Fehlerursache unbestätigt; IM01–03/ZP01–04 integriert und Gameplay belegt; ZP05+ fail-closed. Weitere Objektbildzustände und weitere Z-Ebenen je Zustand nur nach einzelnem Nachweis; keine universelle R07-Vollständigkeit |
| R08 | Walkbox-Polygone und Maskennummern | A (Teil: Studio-Drei- und Vierpunktbox (dreieckige BOXD-Eingabe), Netzwerk-Erweiterung; Maskennummern per Studio auswählbar; vier Ebenen nativ nachgewiesen) | I (Teil: drei Eckpunkte im Studio → validierte Dreieck-BOXD mit wiederholtem Endpunkt, JSON-v1/Story/BOXM erhalten; konvexe Box → JSON/Story → BOXD; R08.2 erhält existierende BOXM-Matrix beim isolierten Anhängen einer Box, danach explizite Verbindung) | T (Teil: R08.3/#244 Core Push/PR, Dialog PR, Gradio PR (Retry ohne Codeänderung), komplette native Push-/PR-CI je 118/118 auf `67af28d` grün; R08.1 + R08.2; sechs finale Pflichtchecks auf `4bfd0b2` grün; PR #202, Merge `58022c5`) | V (Teil: #244 drei real getrennt exportierte stock-ScummVM-Spiele mit Dreieck weit/eng und Rechteck-Kontrolle, Actor erreicht Fernziel/stoppt sichtbar, JSON/BOXD/ScummVM-Screenshots [Push-Art. 14233928033](https://github.com/nauen/adventure_studio/actions/runs/43884600266/artifacts/14233928033), [PR-Art. 14232414825](https://github.com/nauen/adventure_studio/actions/runs/43884615699/artifacts/14232414825); echter Gradio-Chromium-Walkbox-/JSON-Export und erhaltener BOXM-Pfad; R08.1 stock ScummVM `43081496152`; R08.2 verbunden/getrennt stock ScummVM Run `43242184897`, BOXM-Chromium Runs `43242185359`/`43242172287`) Erneute [Original-BOXD-Abnahme](https://github.com/nauen/adventure_studio/actions/runs/49829788951/artifacts/17016705459) für die Werkstatt: normaler Chrome-Roundtrip, erhaltener reservierter Eintrag im Link sowie Laufgrenze, Skalierung und beide Endläufe im unveränderten ScummVM. | [#243](https://github.com/nauen/adventure_studio/issues/243)/[#244](https://github.com/nauen/adventure_studio/pull/244) abgeschlossen und als Squash `363c6c7` auf `main` integriert: **konkrete R08-Dreiecks-Walkbox vollständig vertikal nativ belegt, nicht allgemeiner R08-Abschluss**. Allgemeine Polygone und komplexere Netze/Varianten bleiben offen; Studio-BOXD-Maskennummern schon vorhanden, R06.4 belegt Indizes 1/2/3/4 in stock ScummVM – nicht als neues R08.3-UI-Feature planen; #264 integriert (84beea1), konkaver Korridor aus nativen konvexen Walkboxen nativ teilverifiziert; #355 dynamische Actor-Walkbox-Führung: vollständige Gameplay-Abnahme auf 698b3bf (X=372/442/372, Artefakt 15198662109); Gesamtgate/Merge offen (siehe PROJECT_STATUS) |
| R09 | Walkbox-Verbindungen/Wege | A (Teil: native BOX/BOXM-Routen, ScummC v6 setBoxFlags 0x99 und createBoxMatrix 0x9A; kBoxInvisible=0x80) | I (Teil: #226 einmalige Tür-Abkürzung; #229 reversibles Gate; #230 natives Save/Load; #231 einzelnes Gate über Raumrückkehr; #232 zwei Räume; #236 zwei unabhängige Gates im selben Raum; **#260 historischer Implementierungsstand: zwei unabhängige reversible Gates plus echte Room-Exit-Hotspots und persistente Zustände über Raumrückkehr**) | T (Teil: bestehende #226–#236 Regressionen grün; #260 Core Push 44959050402 success; [Native Integration 44959056163](https://github.com/nauen/adventure_studio/actions/runs/44959056163) auf Head e06ad562d85c59bc3512d0c1c089d56951d3b9e3 damals in progress: Story/Actors/Mask success, Geometry führt kombinierten Probe aus; Studio/Dialogue/Inventory/Language/Font pfadbedingt skipped) | V (Teil: #231 beweist ein Gate über echte Raumrückkehr; #236 beweist zwei unabhängige Gates samt beiden Schaltfolgen ohne Raumrückkehr. **#260 kombiniert diese Fälle, der damalige kombinierte stock-ScummVM-Nachweis war noch offen.** Artefakt 14507014547 belegt nur ein Gate; 14726385584 belegt zwei Gates ohne Room-return. Die getrennten Belege nicht zusammenziehen) | R09 bleibt Teilfähigkeit; PR #260 geschlossen ohne Merge; konsolidierter Nachfolger #267 integriert (b5c7cc28), Native-CI 45064059570 grün, zwei reversible Gates über Raumrückkehr belegt. Keine vollständige R09-Freigabe |
| R10 | Perspektive/SCAL und Box-Skalierung | A | I (Teil: Studio-Kurven-Authoring Slot 1–4 mit Walkbox-Zuordnung → RoomAsset/JSON/Story → nativer SCAL-Writer) | T (Teil: R10-Core, Chromium und nativer CI auf PR #197 final sechsmal grün; Run 43093101278) | V (Teil: authorierte SCAL-Kurve in stock ScummVM bei drei Y-Positionen visuell verifiziert; PR #197, Merge b66287a) | Allgemeine Perspektiv-/Skalierungskurven und weitere Box-Konstellationen bleiben offen |
| R11 | Actor-zu-Actor-Tiefe / Sam-&-Max-Sortierung | A | I (Teil: Zeichenreihenfolge im regulären Interaktionseditor) | T (Modell, ScummC-Export und [Chrome](https://github.com/nauen/adventure_studio/actions/runs/47670470632/artifacts/15996970627)) | V (Teil: [unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47669990620/artifacts/15996576928) wechselt und restauriert die sichtbare Reihenfolge im DOTT-Profil, Wand und Endläufe unverändert) | [Abnahme und Restumfang](acceptance/V6_ACTOR_DRAW_ORDER_PLAN.md): [Lesbare Zeichenebene](acceptance/V6_ACTOR_LAYER_CONDITION_PLAN.md) im regulären Editor und DOTT-kompatiblen Export für 0/+1/−1 belegt; andere Profile und weitere Kontexte separat prüfen. |
| R12 | Palette-Cycling/Wasser-Effekte | A | I (Teil: Farbzyklen im visuellen Raumeditor mit Vorschau, Namen, Richtung und Tickdauer speichern, ändern oder entfernen; nativer CYCL-Export; benannter Laufzeitschritt zum Anhalten/Fortsetzen) | T (Modell, native Raumslots und [Chrome](https://github.com/nauen/adventure_studio/actions/runs/47247720526/artifacts/15793868966)) | V (Teil: [Wasser im Leuchtturmhafen](https://github.com/nauen/adventure_studio/actions/runs/47248845837/artifacts/15798770630), drei gemessene Farben an drei festen Bildpunkten, Himmel statisch, beide Endläufe) | [Pause/Neustart inkl. Escape](https://github.com/nauen/adventure_studio/actions/runs/47251394987/artifacts/15801403350) für den geprüften Zyklus belegt. [Gemalte Schaumkanten im regulären Studio ausgewählt und nativ animiert](https://github.com/nauen/adventure_studio/actions/runs/51965390515/job/160667851689): 750 ausgewählte Bildpixel, bytegleicher Desktop-/Handy-Export, vollständiger Rettungsablauf. Weitere Varianten sind keine Voraussetzung für diese Grundfunktionsabnahme. |
| R13 | Raum-/Actor-Paletten, Shadow, Tint | A (Teil) | I (Teil: Raumfarbe, einheitliche und kanalweise Intensität und Wechsel benannter Raumpaletten) | T (Persistenz, Skip und [Chrome](https://github.com/nauen/adventure_studio/actions/runs/47248935169/artifacts/15798206258)) | V (Teil: [Lichtwechsel in der Werkstatt](https://github.com/nauen/adventure_studio/actions/runs/47249980051/artifacts/15800050630), vier Farbzustände, unveränderte Kontrollfarbe, gleicher Endzustand nach Escape, beide Endläufe) | [Passenden Platz einer Live-Palettenfarbe abfragen](acceptance/V6_LIVE_PALETTE_COLOR_MATCH_PLAN.md#nachweis-im-regulären-studio). [Benannte Werkstattpaletten](https://github.com/nauen/adventure_studio/actions/runs/47255545475/artifacts/15804426727) im gespeicherten Ablauf, einschließlich Escape und Rückkehr zur Grundpalette. Schatten, Actor-Paletten, Sonderfarben und Kombination mit laufenden Farbzyklen getrennt prüfen. |
| R14 | Raum-Wackeln, Fade und Übergangseffekte | A | I (Teil: Start/Stopp und Escape #561, Ein-/Ausblenden #564, getrennte Raumwechsel-Effekte #572) | T (Chrome, Persistenz und native Station- und Lighthouse-Regressionen) | V (Teil: [Wackeln](https://github.com/nauen/adventure_studio/actions/runs/47136806487/artifacts/15743220728); [Raumfarbe, Pixelblende und Escape](https://github.com/nauen/adventure_studio/actions/runs/47166737242/artifacts/15759486595); [Raumwechsel 128/135 und Escape](https://github.com/nauen/adventure_studio/actions/runs/47217103841/artifacts/15779124062); beide ursprünglichen Endläufe grün) | Bildschirmwackeln und direktes Ein-/Ausblenden für die geprüften Effekte abgenommen. [Korrigierter Standardübergang 128 nach tatsächlichem Rückweg](https://github.com/nauen/adventure_studio/actions/runs/53168182579/job/164645055259); V1/V2-Inversiris übernahm Bildzeilen aus dem vorherigen Raum. Weitere Raumwechselvarianten sind kein eigener Arbeitsauftrag. Ausblenden 2 bricht im getesteten Stock-Profil ab; keine stillschweigende Ersetzung. ; [Direkte Farbfläche im laufenden Spiel](https://github.com/nauen/adventure_studio/actions/runs/48284193839/artifacts/16274480968) im Studio und in unverändertem ScummVM nachgewiesen |

## 2. Actors, Costumes und Animationen

| ID | Fähigkeit | Analyse | Studio | Test | ScummVM | Nächstes Gate |
| --- | --- | --- | --- | --- | --- | --- |
| A01 | Native Actor-Costume-Ressourcen | A | I ([Kostüm mit Originalpalette herunterladen](acceptance/V6_STANDALONE_COSTUME_DOWNLOAD.md); COST + Projekt-JSON/Actor-Bindung; PNG-Import, Actor-Anlage und Ego-Costume-Auswahl/-Wechsel/-Reset im Studio, #396; [vorhandenes klassisches Kostümbild mit Originalpalette ansehen](acceptance/V6_COSTUME_VIEW_PLAN.md)) | T | V (Teil: sichtbare Studio-PNG-Frames, CI `42494840322`; eigene Ego-Costume bei Start, Klick-Lauf und Raumwechsel, CI `46380150081`, #396) | NPC-Talk-Bindung #398 nativ belegt (CI 46441918628, Artefakt 15390287016); vollständige Verb-Animation separat nur bei Produktbedarf |
| A02 | Actor-Platzierung/Richtung/Teleport | A (Teil) | I ([an gemerkter Position platzieren](acceptance/V6_ACTOR_SAVED_POSITION_PLAN.md); [am benannten Objekt platzieren](acceptance/V6_PLACE_ACTOR_AT_OBJECT.md); [zur aktuellen Position einer Figur oder eines Raumobjekts drehen](acceptance/V6_FACE_NAMED_TARGET.md); Anfangsposition/Richtung; Actor im selben Raum versetzen und per `face_actor` N/E/S/W drehen; eigene Ego-Costume #396) | T | V (Teil: Mehr-Actor-Fixture und Verb-Klick-Script `42501905023`; #325 transferierte Actors regulär/Escape, CI `45960522776`; Ego Start/Klick-Lauf/Ankunft, CI `46380150081`); [PF-Abnahme](https://github.com/nauen/adventure_studio/actions/runs/46968475873/job/143776066825) (beide sichtbaren Labor-NPCs) (integriert #533/#536) | Eigener gebundener NPC an authorierter Position anklickbar (#398, Artefakt 15390287016); PF04 [#427](https://github.com/nauen/adventure_studio/pull/427) zwei unabhängige sichtbare Labor-NPCs authoriert, für Referenzpfad nachgewiesen; keine Mehrraum-Identität der Assistentin; [Station 7](https://github.com/nauen/adventure_studio/actions/runs/48157760147/artifacts/16213179172) belegt zwei gemerkte Positionen (normal/Escape) und den ungültigen Zielwert ohne Versatz. [Figur wenden und Blickrichtung halten](acceptance/V6_QUEUED_ACTOR_TURN_PLAN.md#nachweis-im-regulären-studio) |
| A03 | Actor-Walk/Pathfinding/Speed | A | I ([zu gemerkten Spielkoordinaten laufen](acceptance/V6_WALK_TO_SAVED_POSITION.md); [Automatischen Annäherungsabstand festlegen](acceptance/V6_ACTOR_APPROACH_WIDTH_PLAN.md#nachweis-im-regulären-studio); [Figurzustand oder Standard-Animationsrollen zurücksetzen](acceptance/V6_ACTOR_RESET_PLAN.md#nachweis-im-regulären-studio); [benannte Ziele für Figuren und Raumobjekte](acceptance/V6_WALK_TO_TARGET.md); #352 nativer StopActorStep auf offenem Branch; Demo sowie freie `walk_actor`- und `wait_actor`-Interaktionsschritte zu Raumkoordinaten bzw. Ankunft) | T (Teil) | V (Teil: Demo und abgeschlossener Studio-Verbablauf mit Walk/Wait, CI `42501905023`; konkreter Weg/Ankunftspunkt nicht isoliert belegt) | Laufpfad und Ankunfts-Wait des Projekt-Actors visuell nachweisen [#608 Teilnachweis](https://github.com/nauen/adventure_studio/actions/runs/47277848842/artifacts/15813384887): Station 7: horizontales X-Tempo getrennt von Kostümrhythmus authoriert, identischer Weg in 1,355/0,372 s. Escape und beide Endläufe grün. [Station 7](https://github.com/nauen/adventure_studio/actions/runs/48168838469/artifacts/16221839240): zwei dynamische Ziele mit tatsächlichen Zwischenpositionen und separatem Wartepunkt im regulären Export belegt. |
| A04 | Stand-/Walk-/Talk-Costume-Frames | A | I ([Kostümebene in der Zeitleiste bearbeiten](acceptance/V6_COSTUME_LAYER_TIMELINE.md); [Eigene unabhängige Kostümebene gestalten](acceptance/V6_AUTHOR_COSTUME_LAYERS.md); [Vorhandene Animation abspielen, pausieren und in Einzelbildern ansehen](acceptance/V6_COSTUME_ANIMATION_VIEW.md); [Ebenen beim Wechsel erhalten](acceptance/V6_COSTUME_LAYER_CONTEXT.md); Frames/Richtungen, Startanimation einschließlich Studio-Auswahl/Deaktivierung, deklarative Verb-Animationen; Studio-PNG-Frames, Mehrframe-COST-Folgen, visuelle Timeline und GIF-Editor-Wiedergabe; Story+Actors speicherbar; #396 native Ego-Rollenzuordnung; ST04 Pilotin mit eigenen Gang-/Signal-/Stand-Frames und explizitem Skip-Endstand authoriert, für Referenzpfad nachgewiesen) | T (Teil) | V (Teil: Erststart, Room-Reentry, sichtbarer Mehrframe-Wechsel aus Studio-PNGs `42494840322`; Verb-Ablauf `42501905023`; eigene Ego-Costume Start/Klick-Lauf/Raumwechsel `46380150081`, einzelne Walk-/Talk-Zwischenframes nicht isoliert belegt); [ST-Abnahme](https://github.com/nauen/adventure_studio/actions/runs/46970766153/job/143784442729) (Pilotin: Gang, Signal, Stand und Override) (integriert #533/#536) | Nur bei konkretem Bedarf wiederholte Verb-Animation und Zwischenframes nativ prüfen [#608 Teilnachweis](https://github.com/nauen/adventure_studio/actions/runs/47277848842/artifacts/15813384887): Station 7: bei unverändertem Lauftempo 10 statt 1 sichtbare Posenwechsel durch separat gespeicherte Ticks pro Kostümframe. ; [Ausgewählter Ablauf bei normaler Sprechanimation](https://github.com/nauen/adventure_studio/actions/runs/48270281216/artifacts/16267903787) im Studio und im nativen Professor nachgewiesen; Laufbindung bleibt offen |
| A05 | Actor-Skalierung/Z-Clip/Verdeckung | A | I (Teil: Z-Clipping-Profile und [Figurenhöhe schreiben und lesen](acceptance/V6_ACTOR_ELEVATION.md) im regulären Interaktionseditor; weitere Teilnachweise rechts) | T (Teil: #328 früherer Core grün) | V (Teil: Z-Clipping integriert; #328 frühere Höhenprüfung und #329 frühere Skalierungsprüfung erfolgreich, Gesamtgates offen) | R06/R10 + Actor; #350 native Actor-Zeichenreihenfolge im Gameplay nachgewiesen, Gesamtgate/Integration offen, Gameplay auf 53eddb5 erneut grün (Artefakt 15199387061), Gesamtgate offen; #353 native Palettenzuordnung auf 52bdc81 (Artefakt 15195927049: 672/0→0/672→672/0, Escape 0,349 s) im Gameplay nachgewiesen; aktueller Geometry-Aufnahmefix bc7ae1a, Gesamtgate offen; [#355](https://github.com/nauen/adventure_studio/pull/355) explizite Actor-Walkbox-Führung: stock-ScummVM X=372/442/372 inklusive Escape belegt (Artefakt 15198662109, Head 698b3bf); Gesamtgate/Merge offen; #357 native Richtungssperre in Abnahme, #352 Laufstopp in Abnahme: Originalbild belegt falsche Mehractor-Pixelmessung, Fix ba149f5; keine vollständige A05-Freigabe; #352 nativer Stopp/Escape/Wiederaufnahme auf 18ae36b belegt (15200678329); #357 native Richtungssperre/Escape auf 3e6111c belegt (15200322612); Gesamtgates offen. #359 Standanimations-Zuordnung auf f20015f in stock ScummVM belegt (Artefakt 15201809120, fünfmal je 1536 Pixel in Original/Alternativ/Original, Escape 5,203 s); Gesamtgate offen. ; #352 Geometry-Gesamtgate rot, unabhängige B-Spur nach A-Abgang korrigiert auf 3850258 (Artefakt 15204131608), Gameplay weiterhin auf 18ae36b belegt, neue Pflichtgates offen ; #359 separates Camera-Resume-Gate rot, Abtastungsfix 3ada837 (15205080791), Stand-Gameplay belegt; #368 native Laufanimations-Zuordnung auf a39c1a2 implementiert, neue Gameplay-Abnahme offen |
| A06 | Costume-`COUNT` und Abfrage | A | I (COST-Cues; Figurenmarker als Bedingung für normale Interaktionsvarianten) | T ([Chrome: anlegen, speichern und öffnen](https://github.com/nauen/adventure_studio/actions/runs/47627192009/artifacts/15978746152)) | V (Teil: Ego-/Actor-Fixtures; [Station 7: beide Reaktionen bei zwei Tempi und nach Neustart](https://github.com/nauen/adventure_studio/actions/runs/47627192009/artifacts/15978522256)) | [Wartepunkt](https://github.com/nauen/adventure_studio/actions/runs/47640317839/artifacts/15984716003) mit zwei Tempi, Frist und Escape belegt; Zahlenwert in anderen Ausdrücken und weitere native Kontexte bleiben offen. |
| A07 | Aktion während laufender Animation | A (Teil) | I (COUNT → Objektzustand; deklarative Push/Pull/Open/Close-Eingabegrenze mit zwei Zustandsausgängen) | T (JSON/ScummC + 0/1/2-Klick-, Rückkehr- und Save/Load-Fälle) | V (Teil: Push früh/spät/wiederholt; kein COUNT-Replay beim Room-Reentry oder nach Save/Load); [Laufende Szene folgt COUNT bei zwei Tempi](https://github.com/nauen/adventure_studio/actions/runs/47640317839/artifacts/15984716003); [ST-Abnahme](https://github.com/nauen/adventure_studio/actions/runs/46970766153/job/143784442729) (Quittierung während überlappender Actor-Wege) (integriert #533/#536) | ST01 Quittierung während laufender Actor-Wege authoriert, für Referenzpfad nachgewiesen; Mehrfach-Window-Reaktionen, explizite Animations-Neustarts, Save/Load während aktiver Animation und allgemeine Action-/Condition-IR [Aktive benannte Kostümanimation als Bedingung](acceptance/V6_ACTOR_CURRENT_ANIMATION_PLAN.md#nachweis-im-regulären-studio) |
| A08 | Mehrere synchronisierte Actors | A (Teil) | I (Teil: ST01 [#429](https://github.com/nauen/adventure_studio/pull/429) zwei gegenläufige native WalkActorTo-Aufträge ohne Wait im selben Verbablauf authoriert, für Referenzpfad nachgewiesen) | T (Teil: [Core 756 Tests, 2 Skips](https://github.com/nauen/adventure_studio/actions/runs/46970766153/job/143784443581)) | V (Teil); [ST-Abnahme](https://github.com/nauen/adventure_studio/actions/runs/46970766153/job/143784442729) (zwei unabhängige parallele WalkActorTo-Aufträge, Quittierung) (integriert #533/#536) | Kein allgemeiner koordinierter Scriptslot-/Synchronisationsnachweis |
| A09 | Figur/Objekt-Einstieg, Abfahrt, Reaktion | A (Konzept) | – | – | – | Filmische End-to-End-Sequenz |
| A10 | Actor-Talk-Position/Blase/Portrait | A (Teil) | I (Teil: #398 native NPC-Talk-Bindung, Studio/JSON-v1/Story-Sync, vorhandene Talk-Regeln; Sprechtextposition und -farbe als bestehende Sequenzschritte) | T (Teil: Modell/Export 0/1/2/N, ungültige Ziele, Dialogprobe) | V (Teil: eigener NPC-COST-Klick öffnet Dialog, alter Platzhalter unanklickbar, Antwort schließt Dialog; CI `46441918628`, Artefakt `15390287016`; bestehende Dialog-Gesten grün) | Kein separater nativer Mehr-NPC-Bindungsnachweis, keine Portrait-/vollständige Talk-Abdeckung [Sprechtext einer einzelnen Zeile im Spielbild platzieren](acceptance/V6_POSITIONED_SPEECH_PLAN.md#nachweis-im-regulären-studio) |

## 3. Objekte, Verbsteuerung und Inventar

| ID | Fähigkeit | Analyse | Studio | Test | ScummVM | Nächstes Gate |
| --- | --- | --- | --- | --- | --- | --- |
| O01 | Room-Hotspots und Verbs | A | I (Teil: Startbeschriftungen gemeinsam setzen; Beschriftung, Taste und Verfügbarkeit vorhandener Spielverben; Ansehen als Auslöser) | T (Teil: Studio-Rundlauf und Quelltest) | V (Teil: [Startbeschriftungen im Leuchtturm](https://github.com/nauen/adventure_studio/actions/runs/53066748230/job/164324497194); [Open/O → Scan/X und Rückstellung](acceptance/V6_VERB_LABEL_AND_KEY_PLAN.md); [Spieltext speichern, übernehmen und leeren](acceptance/V6_LIVE_NAMED_TEXT_VALUES_PLAN.md#nachweis-im-regulären-studio); [Ansehen-Hinweis und Fallback](acceptance/V6_LOOK_AT_CLUE.md); [Einblenden, Sperren und Ausblenden](acceptance/V6_VERB_AVAILABILITY_PLAN.md)) | Neue Verb-IDs, Darstellung und andere Eingabeprofile |
| O02 | Objekt-Sichtbarkeit/Zustandswechsel | A | I (Teil; ST03 [#431](https://github.com/nauen/adventure_studio/pull/431) eigenes IM02-PNG für Dekorationsobjekte und Story-Sync; native Zeitfenster-Zustandsänderung, für Referenzpfad nachgewiesen) | T | V (Teil: [Sichtbarkeit und Treffer abhängig von anderem Objekt](acceptance/V6_OBJECT_VISIBILITY.md)); [ST-Abnahme](https://github.com/nauen/adventure_studio/actions/runs/46970766153/job/143784442729) (Timer-/Hatch-Zustand und Persistenz) (integriert #533/#536); [längeres Objekt-Zeitfenster](acceptance/V6_LONG_OBJECT_WINDOW.md) | Parent-State-Hierarchie |
| O03 | `drawObjectAt` und bewegte Hitbox | A | I (Teil: Raumobjekt im regulären Interaktionseditor versetzen) | T (Core/Export #374) | V (Teil: [Leuchtturm](https://github.com/nauen/adventure_studio/actions/runs/47309887800/artifacts/15829165945); Bild und Klickziel wechseln zusammen. Alter Ort bleibt leer, Ansehen am neuen Ort setzt beide zurück.) | Weitere Befehlsvarianten und Escape- oder Kombinationsfälle prüfen. |
| O04 | Objekt-Parent/Child/Untouchable | A | I (Teil: Objektklasse setzen, entfernen und abfragen; Sichtbarkeit an einen Zustand der Abdeckung binden) | T (Teil: [Objektklasse im Editor](https://github.com/nauen/adventure_studio/actions/runs/47485632859/artifacts/15918597515) und [Abhängigkeit speichern und öffnen](https://github.com/nauen/adventure_studio/actions/runs/47689546370/artifacts/16004661097)) | V (Teil: [Leuchtturm](https://github.com/nauen/adventure_studio/actions/runs/47485632859/artifacts/15918023904), gesperrter Schalter reagiert nicht; [Station 7](https://github.com/nauen/adventure_studio/actions/runs/47689546370/artifacts/16004906106), Schalter wird erst sichtbar und anklickbar, wenn die Abdeckung offen ist.) | Mehrstufige Abhängigkeiten und kombinierte Klassen/Zustände separat prüfen. |
| O05 | Aufnehmen/Inventory-Owner | A | I (Teil: #400, optionaler Verbrauch eines Use-Inventargegenstands; #404, NPC-Inventarquelle; #407, optionale Pickups; PF02 gemeinsame Neun-Objekt-Fixturepalette ohne Rezepte und Archivkartenbelohnung; PF03 raumqualifizierte Pickup-Folgeaktion und native Besitzbedingungen an WalkTo (#426); für Referenzpfad nachgewiesen) | T (inkl. [Core #400](https://github.com/nauen/adventure_studio/actions/runs/46484040642)) | V (Teil: [Verbrauch und Raumrückkehr #400](https://github.com/nauen/adventure_studio/actions/runs/46484096084/artifacts/15408318409)); [LH-Abnahme](https://github.com/nauen/adventure_studio/actions/runs/46968475873/job/143776066360), [PF-Abnahme](https://github.com/nauen/adventure_studio/actions/runs/46968475873/job/143776066825) (NPC-Rewards, Aufnahmen, Wiederholung, Inventarerhalt) (integriert #533/#536) | Weitere Owner-Varianten/Grenzen; kein Actor-Inventartransfer |
| O06 | Use Objekt mit Objekt | A | I (Teil: #400, Studio-Use-Regel mit optionalem Verbrauch, JSON-v1/Story-Sync; PF02 raumübergreifende Inventar-Use-Regeln und authoriertes Use am NPC und native Use-Folgesequenz; PF04 dasselbe Fundstück an zwei NPCs ohne Verbrauch; ST02 [#430](https://github.com/nauen/adventure_studio/pull/430) optionaler Zustandsguard vor allen Effekten einer bestehenden Use-Regel, selektiver Relais-/Kühlmittelverbrauch; für Referenzpfad nachgewiesen) | T (inkl. [Core](https://github.com/nauen/adventure_studio/actions/runs/46484040642) und [Chrome #400](https://github.com/nauen/adventure_studio/actions/runs/46484096084/artifacts/15409843024)) | V (Teil: [korrekter/falscher Use, selektiver Verbrauch, Rückkehr #400](https://github.com/nauen/adventure_studio/actions/runs/46484096084/artifacts/15408318409)); [LH-Abnahme](https://github.com/nauen/adventure_studio/actions/runs/46968475873/job/143776066360), [PF-Abnahme](https://github.com/nauen/adventure_studio/actions/runs/46968475873/job/143776066825), [ST-Abnahme](https://github.com/nauen/adventure_studio/actions/runs/46970766153/job/143784442729) (Use, Guards, selektiver Verbrauch, Wiederholung) (integriert #533/#536) | [#548 L10.1](https://github.com/nauen/adventure_studio/pull/548) mehrere Quellen pro Ziel, [Core 779 Tests](https://github.com/nauen/adventure_studio/actions/runs/47021082871), [beide nativen Reihenfolgen](https://github.com/nauen/adventure_studio/actions/runs/47021299045), [Chrome](https://github.com/nauen/adventure_studio/actions/runs/47021308356) GREEN; [#549 L10.2a](https://github.com/nauen/adventure_studio/pull/549) eine Erfolgssequenz je Use-Quelle, Zustandsgate vor quelleneigenen Effekten, v1-Altform und Studio-Speichern erhalten: gezielte [Core-](https://github.com/nauen/adventure_studio/actions/runs/47023612606/job/143971075209), [ScummVM-](https://github.com/nauen/adventure_studio/actions/runs/47023576748/artifacts/15678884543) und [Chrome-Evidenz](https://github.com/nauen/adventure_studio/actions/runs/47023588883/artifacts/15680851893) auf gleichem Produkt-/Testbaum; [#551 L10.2b Use](https://github.com/nauen/adventure_studio/pull/551) mehrere disjunkte Varianten je Quelle, Auswahl vor Verbrauch, ohne Treffer keine Effekte; [Station/Core-Recheck](https://github.com/nauen/adventure_studio/actions/runs/47083327685/job/144172699119) und [beide nativen Varianten](https://github.com/nauen/adventure_studio/actions/runs/47082385379/artifacts/15705579223) GREEN. Gemeinsame Walkbox-Gates bleiben offen; kein separates Give-Verb |
| O07 | Inventar-Kombinationsrezepte | A (Teil: raumübergreifende Rezepte) | I (Teil: #411, gemeinsamer Story-Raumexport und Studio-Rezepterstellung; #537 raumübergreifende Zutaten und Ergebnisressource) | T (Teil: [Core 756 Tests, 2 Skips](https://github.com/nauen/adventure_studio/actions/runs/46970766153/job/143784443581)) | V (Teil); [LH-Abnahme](https://github.com/nauen/adventure_studio/actions/runs/46968475873/job/143776066360) (beide Rezeptreihenfolgen, falsche Kombination, Save/Load) (integriert #533/#536) | [O07 #537](https://github.com/nauen/adventure_studio/pull/537): [beide nativen Reihenfolgen, falsche Kombination, Rückkehr und Zielraum](https://github.com/nauen/adventure_studio/actions/runs/46975400835/job/143801287271); [#547 alternative Rezepte mit gemeinsamem Input/Resultat](https://github.com/nauen/adventure_studio/pull/547), [Core 776 Tests, 2 skips](https://github.com/nauen/adventure_studio/actions/runs/47018368485), [vier native Pfade](https://github.com/nauen/adventure_studio/actions/runs/47018076066), [Cross-Room](https://github.com/nauen/adventure_studio/actions/runs/47018809076), [Chrome](https://github.com/nauen/adventure_studio/actions/runs/47019719349) GREEN |
| O08 | Mehrstufige Zustands-/Rätselketten | A | I (Teil: #374, native Variablen, Zähler, Objektzustände und kombinierte Bedingungen auf main; LH04 [#414](https://github.com/nauen/adventure_studio/issues/414): raumübergreifende Objektzustands-Guards, Lichtschalter implementiert, für Referenzpfad nachgewiesen; [Abstand zwischen Figur und Raumobjekt](acceptance/V6_RELATIVE_DISTANCE.md) oder [festem Raumpunkt](acceptance/V6_DISTANCE_ROOM_POINT.md); [Abstand eines gemerkten Raumpunkts als Spielwert](acceptance/V6_ROOM_POINT_DISTANCE.md); [Bildkanten und Maße von Raumobjekten](acceptance/V6_ROOM_OBJECT_GEOMETRY_PLAN.md); [mehrere Varianten mit verknüpften Zuständen](acceptance/V6_COMPOUND_LOOK_AT_VARIANTS.md); [weitere Bedingungszeilen ohne feste Zweiergrenze](acceptance/V6_INTERACTION_CONDITION_ROWS.md)) | T (Teil: [Core #374](https://github.com/nauen/adventure_studio/actions/runs/46034460101)) | V (Teil: [Zähler + Hebel → Zielraum](https://github.com/nauen/adventure_studio/actions/runs/46034467788/artifacts/15218128698), Merge d0ddbc6); [LH-Abnahme](https://github.com/nauen/adventure_studio/actions/runs/46968475873/job/143776066360), [PF-Abnahme](https://github.com/nauen/adventure_studio/actions/runs/46968475873/job/143776066825), [ST-Abnahme](https://github.com/nauen/adventure_studio/actions/runs/46970766153/job/143784442729) (Rätsel-/Bedingungsketten) (integriert #533/#536) | Generische Zustandsgraphen; Inventarübergabe #378 noch nicht abgenommen |
| O09 | Dynamisches Inventar-Layout/Scrollen | A (Teil) | I (Teil: klassisches Inventarraster im Tab Gegenstände mit Vorschau) | T ([Browser und Save/Load](acceptance/V6_INVENTORY_LAYOUT_PLAN.md)) | V (Teil: Leuchtturm 4×2 und 2×2; Blättern 4/4/1 und richtige Auswahl in ScummVM) | Freie Positionen, andere Größen und Eingabeprofile bleiben offen. |
| O10 | Zeigeraktionen und klassische Verb-Leiste | A | I (Teil: geordnete Auswahl im normalen Studio) | T ([desktop und mobil](https://github.com/nauen/adventure_studio/actions/runs/48563142461/artifacts/16415055858)) | V (Teil: DOTT-v6, Rechtsklickwechsel und gesperrte Aktion) | Ein separates Sam-&-Max-Zielprofil ist nicht mitabgenommen. |

## 4. Scripts, Cutscenes und Kamera

| ID | Fähigkeit | Analyse | Studio | Test | ScummVM | Nächstes Gate |
| --- | --- | --- | --- | --- | --- | --- |
| S01 | Native Script-/Objektscript-Lifetime | A | I (Teil: Studio-Verbfolgen mit Zustandsalternativen und optionalem Escape-Skip) | T (Teil: JSON-/ScummC-Vertrag und Skip-Commit) | V (Teil: drei Klicks desselben Verbs schalten native Objektzustände 1 → 2 → 1 → 2, CI `42506834029`) | Raumwechsel-/Slot-Test und allgemeinere Abbruchfälle |
| S02 | Parallele Scripts/`breakHere`/Wait/Freeze | A | I (Teil: ST01 nicht blockierender Alarm-Verbablauf nutzt zwei native Actor-Wege und Audio; ST03 [#431](https://github.com/nauen/adventure_studio/pull/431) lokales zeitverzögertes Objektzustands-Script mit Wiederholungs- und Rückkehrschutz authoriert; für Referenzpfad nachgewiesen) | T (Teil: [Core 756 Tests, 2 Skips](https://github.com/nauen/adventure_studio/actions/runs/46970766153/job/143784443581)) | V (Teil); [ST-Abnahme](https://github.com/nauen/adventure_studio/actions/runs/46970766153/job/143784442729) (Alarm, Parallelwege, Timer, Ablauf und Rückkehrschutz) (integriert #533/#536) | [Benannte lokale Hintergrundabläufe](acceptance/V6_STATION_ROOM_CUE.md) im regulären Editor mit Start, Stopp und Raumwechsel belegt; [automatischer Start beim Betreten](acceptance/V6_STATION_ROOM_CUE.md#nachweis-beim-betreten-eines-raums-starten) über zwei Türen und Abbruch beim Verlassen nativ geprüft; [auf einen gewählten Ablauf warten](acceptance/V6_WAIT_ROOM_CUE.md) mit Frist und Escape in unverändertem ScummVM bestätigt. [Derselbe spielweite Ablauf in zwei Räumen](acceptance/V6_STATION_GAME_WIDE_DIAGNOSIS.md) läuft über den Raumwechsel weiter und lässt sich aus einem anderen Raum abbrechen. [Automatischer spielweiter Start](acceptance/V6_GAME_START_EVENT_PLAN.md) ist vor der ersten Eingabe und ohne Neustart durch Rückkehr oder Laden im selben Export nachgewiesen. [Spielweiter Ablauf beim Verlassen](acceptance/V6_ROOM_EXIT_EVENT_PLAN.md) startet im Technikgang an beiden Ausgängen; Rückkehr und Laden lösen ihn nicht aus. [Laufende Rätselzeit während einer Szene anhalten](acceptance/V6_BALANCED_SCENE_PAUSE_PLAN.md#nachweis-im-regulären-studio) ist im regulären Studio und in unverändertem ScummVM nach normalem Ende und Escape belegt. [Einen ausgewählten Hintergrundablauf während der Pause weiterlaufen lassen](acceptance/V6_CUE_DURING_SCENE_PLAN.md#nachweis-im-regulären-studio) ist im regulären Editor belegt: Die Wartungsanzeige endet, während die normale Schaltfrist noch ausgesetzt ist. [Eine einzelne Objektaktion abbrechen](acceptance/V6_STOP_ROOM_OBJECT_PLAN.md#nachweis-im-regulären-studio) lässt in demselben Export den zweiten Ablauf weiterlaufen; der erste kann neu gestartet werden. [Mehrere Anforderungen an denselben Ablauf](acceptance/V6_PARALLEL_CUE_STARTS_PLAN.md#nachweis-im-regulären-studio) behalten ihre Startwerte und lassen sich gemeinsam abbrechen. Harte/verschachtelte Stopps und allgemeine Scheduler-/breakHere-Autorisierung bleiben offen. [Andere laufende Abläufe gemeinsam beenden](acceptance/V6_STOP_OTHER_RUNNING_SCRIPTS.md). [Eingabe und Mauszeiger auch bei alten Szenen-Sperren getrennt setzen](acceptance/V6_ABSOLUTE_GAMEPLAY_CONTROLS_PLAN.md#nachweis-im-regulären-studio) [Hintergrundablauf mehrfach ausführen und normal stoppen](acceptance/V6_CUE_REPETITION_PLAN.md#nachweis-im-regulären-studio) [Laufende Cues nach aktueller Bedingung fortsetzen](acceptance/V6_CUE_CONDITION_PLAN.md#nachweis-im-regulären-studio) [Je Startschritt einen anderen Wert übergeben](acceptance/V6_ROOM_CUE_CALL_ARGUMENTS_PLAN.md#nachweis-im-regulären-studio). |
| S03 | Cutscene-Stack/`begin`/`end` | A | I (Teil: „Mit Escape überspringbar“ für native Interaktionen) | T (Teil: [Chrome](https://github.com/nauen/adventure_studio/actions/runs/47532333842/artifacts/15938860526); Speichern, Öffnen und Export) | V (Teil: [Station 7](https://github.com/nauen/adventure_studio/actions/runs/47532333842/artifacts/15938334786); der native Block öffnet und schließt mit beiden Opcodes, Escape erreicht denselben sichtbaren Endstand.) | Verschachtelung, freie Start-/Ende-Hooks und mehrfache Unterbrechungen bleiben offen. |
| S04 | Skip-/Override-Endzustand | A | I (Teil: Studio-Verbsequenz mit Objekt-/Actor-/Inventar-/Raum-Endzustand, letztem Musik-Cue und letztem Cue je VOC-Sound-ID; ST04 [#432](https://github.com/nauen/adventure_studio/pull/432) expliziter finaler Stand im Override und gekoppelte Evakuierungssequenz, für Referenzpfad nachgewiesen) | T (Teil: ScummC-`try`/`override`, JSON-Roundtrip, terminales `startRoom`, Musik- und Sound-Commit) | V (Teil: Escape mit Actor-/Inventareffekt, `Harbor → Cellar → Harbor` und MIDI-Stop/Wiederstart mit PCM-Gate, CI `42517572328`; VOC-Soundstop per PCM-Gate, CI `42522610786`); [ST-Abnahme](https://github.com/nauen/adventure_studio/actions/runs/46970766153/job/143784442729) (normaler/Escape-Pfad gleicher Endzustand und Audio) (integriert #533/#536) | Allgemeinere Abbrüche |
| S05 | Kamerasprung `setCameraAt` | A | I (Raum-Cues und direkte Schnitte im normalen Interaktionseditor, auch mit gespeichertem X-Spielwert) | T | V (Raum); [gespeichertes X mit ungültigem Zwischenziel und Escape](acceptance/V6_CAMERA_SAVED_POSITION.md); [Kamerapause ohne frühere 600-Tick-Grenze](acceptance/V6_ROOM_CAMERA_HOLD_RANGE_PLAN.md) | Allgemeiner Shot-/Cutscene-Export |
| S06 | Horizontaler Pan + `waitForCamera` | A | I (Raum-Cues sowie feste und gespeicherte X-Ziele im Interaktionseditor; ST04 Pan/Wait in breiter Luftschleuse authoriert, für Referenzpfad nachgewiesen) | T | V (Raum); [ST-Abnahme](https://github.com/nauen/adventure_studio/actions/runs/46970766153/job/143784442729) (Evakuierungs-Pan/Wait und Rückkehr) (integriert #533/#536); [Schwenk zu gemerktem Ziel mit Wartepunkt und Escape](acceptance/V6_CAMERA_SAVED_PAN.md) | Multi-Track-/Cutscene-Synchronisation |
| S07 | Camera-Follows-Actor | A | I (Teil: vorhandener nativer FollowActorCameraStep; ST04 [#432](https://github.com/nauen/adventure_studio/pull/432) Follow beim Lauf und Rück-Pan im regulären Spiel authoriert) | T (Teil: [Core 756 Tests, 2 Skips](https://github.com/nauen/adventure_studio/actions/runs/46970766153/job/143784443581)) | V (Teil); [ST-Abnahme](https://github.com/nauen/adventure_studio/actions/runs/46970766153/job/143784442729) (Pilot-Kamerafahrt und Rück-Pan) (integriert #533/#536) | für Referenzpfad nachgewiesen; keine allgemeine Follow-/Abbruch-Abnahme; [Kameragrenzen beim Folgen](acceptance/V6_LIGHTHOUSE_CAMERA_AREA_PLAN.md) im normalen Interaktionseditor mit echter Laufbewegung und Escape belegt. Andere Geometrien separat prüfen |
| S08 | Shot: Totale/Nahaufnahme/Schnitt | A (Konzept) | – | – | – | Native Raum-/Bild-Komposition |
| S09 | Parallel laufende Aktionen in Cutscene | A (Teil) | – | – | – | Multi-Track-Export |
| S10 | Interaktion im bewegten Fahrgeschäft | A (Teil) | – | – | – | COUNT/Input/Objekt-Test |

## 5. Dialog, Audio und Persistenz

| ID | Fähigkeit | Analyse | Studio | Test | ScummVM | Nächstes Gate |
| --- | --- | --- | --- | --- | --- | --- |
| D01 | Einfache Textausgabe | A (Teil) | I (LH04: bewachte lineare TalkTo-Alternative, Text ohne VOC; PF04 zwei separate wissensabhängige Labor-Dialoge mit vorhandenen TalkTo-Folgen, für Referenzpfad nachgewiesen; Normaleditor: Raummeldung ohne Figur, mit Standard- oder eigener Position) | T ([Chrome](https://github.com/nauen/adventure_studio/actions/runs/47672908116/artifacts/15997558061)) | V (Teil); [LH-Abnahme](https://github.com/nauen/adventure_studio/actions/runs/46968475873/job/143776066360), [PF-Abnahme](https://github.com/nauen/adventure_studio/actions/runs/46968475873/job/143776066825), [ST-Abnahme](https://github.com/nauen/adventure_studio/actions/runs/46970766153/job/143784442729) (bewachte Dialoge und Abschlusszeilen) (integriert #533/#536); [Station-7-Raummeldung](https://github.com/nauen/adventure_studio/actions/runs/47669708791/artifacts/15996298781) | Echte NPC-Talk-UI; [Bildtext](acceptance/V6_RASTER_TEXT_PLAN.md), [vorübergehenden Bildtext im selben Raum entfernen](acceptance/V6_RASTER_TEXT_LIFETIME_PLAN.md#nachweis-im-regulären-studio) und [Bestätigungsfenster](acceptance/V6_MODAL_MESSAGE_PLAN.md) in Chrome und ScummVM belegt. Weitere Textausgaben und Varianten bleiben offen. [Raummeldung ausrichten und beide sichtbaren Kanäle aus der Spielpalette einfärben](acceptance/V6_TEXT_PRESENTATION_WORKFLOW_PLAN.md#nachweis-im-regulären-studio) [Tatsächliche Bestätigungsantwort als Spielwert](acceptance/V6_MODAL_RESPONSE_PLAN.md#nachweis-im-regulären-studio); [Raummeldung aus gespeichertem Text nativ belegt](acceptance/V6_ROOM_NOTICE_CAPTION_SOURCE_PLAN.md#nachweis-im-regulären-studio) [Leuchtturm: feste Story-Textlage und Objektreaktionen im regulären Studio, spielbar belegt](https://github.com/nauen/adventure_studio/actions/runs/51843646806/job/160279984170) |
| D02 | Verzweigte Gespräche/Antwortoptionen | A (Teil) | I (Teil: mehrstufige NPC-Auswahlgraphen und Rücksprung zu Einstiegsoptionen; Folgeknoten bearbeiten und Inventar nach gezielter Antwort übergeben ([Leuchtturm: Hinweis ohne Schlüssel, dann Schlüsselantwort](https://github.com/nauen/adventure_studio/actions/runs/53069042848/job/164331961714)); VOC-Sprachvarianten auch in späteren Stufen; PF01 Inventarbedingungen für Sichtbarkeit und Auswahl; [eigene Gesprächsthemen mit optionalem Inventar](acceptance/V6_PROFESSOR_MULTIPLE_TOPICS_PLAN.md), für Referenzpfad nachgewiesen) | T (Teil: JSON-/Editor-/SCUMM-Quelltest, 297 lokal) | V (Teil: native Mehrstufen-/Rückwegprobe mit sichtbar wechselnden Antwortobjekten und sauberem Dialogende, CI `42536777733`; VOC-Dialogprobe CI `42533774527`); [PF-Abnahme](https://github.com/nauen/adventure_studio/actions/runs/46968475873/job/143776066825) (Inventar-/Wissensabhängige Antwortauswahl) (integriert #533/#536) | Echte Menü-UI, Sprecherwechsel; [Leuchtturm: automatische umbrochene, direkt anklickbare Antwortliste aus bearbeitetem Text nativ belegt](https://github.com/nauen/adventure_studio/actions/runs/51843646806/job/160279984170) |
| D03 | Mehrere Sprecher/Costume-Lippensync | A (Teil) | I (Teil: Sprecher pro Dialogzeile, Actor-Blickrichtung und PNG-Sprechpose aus dem Studio; Frames direkt an der nativen Dialogzeile auswählbar und mit einem Klick als Geste gebunden; Schutz vor geteilter Costume; COST-Slots `stand` 12, `talk_start` 16, `talk_stop` 20, Geste 24 und weitere zeilenspezifische Posen und eigenständige, je N/E/S/W editierbare Mehrframe-Sprechfolgen ab 28 ohne Überschreiben bestehender Talk-Frames; `actorSay`/`animateActor`/optionaler Stand-Endzustand; im Costume-Editor je Blickrichtung ein eigener importierter PNG-Frame oder eine native, wiederholte Mehrframe-Sprechfolge für `gesture`/`talk_start` setzbar) | T (Teil: JSON-Roundtrip, zwei native Sprecher, Stand-/Talk-Slot-Validierung, SCUMM-Quelltest, PNG-zu-COST-Dialogpfad sowie zwei unterschiedliche Posen derselben Figur mit stabiler Indexwiederverwendung; Richtungszuweisung und Mehrframe-Sprechfolge mit Erhalt der anderen Richtungen, JSON-Roundtrip und COST-Quellprüfung; eigenständige, wiederbearbeitbare COST-Sequenzen für zwei Zeilen derselben Figur im Modell/SCUMM-Quelltest; richtungsbezogener Erhalt der drei anderen Kanäle und der zweiten Zeile; grafische Zeilen-/Richtungs-Timeline mit Frame-Anhängen, -Verschieben, -Entfernen und GIF-Editorvorschau; pro Dialogzeile einstellbarer nativer Gesture-Vorlauf und Mindestlaufzeit als `delay`-Ticks mit Legacy-Defaults 1/60; optionale Abschluss-COST-Animation nach `waitForMessage` mit positiver Tick-Laufzeit vor der Standpose; eigene Abschluss-PNG-Timeline und direkter PNG-Dateiimport mit Palettenvalidierung für Sprech- und Abschlussfolge je Dialogzeile/Richtung; sichere Copy-on-write-Vereinzelung einer geteilten Costume für den gewählten Sprecher mit Erhalt der anderen Actors; atomarer 1..N-PNG-Stapelimport in Auswahlreihenfolge und Voranzeige nativer Frame-IDs für zeilenspezifische Sprech-/Abschlussfolgen; grafisches Umordnen der Upload-Auswahl vor dem atomaren Stapelimport mit synchroner Vorschau und Zurücksetzen bei Dateiauswahl; gezieltes Ausschließen einzelner hochgeladener PNGs aus der Importauswahl ohne erneuten Upload, mit stabiler Reihenfolge, atomarem COST-Export und Ablehnung leerer Auswahl; Wiederaufnehmen ausgeschlossener, weiterhin hochgeladener PNGs ans Folgenende ohne neuen Upload, inklusive 0-zu-1 und erneuter Bearbeitung; echte pixelbasierte PNG-Miniaturgalerie der vorbereiteten COST-Importauswahl mit synchroner Reihenfolge bei Umordnen/Ausschließen/Wiederaufnehmen) | V (Teil: **sichtbare NPC-Sprechpose und Rückkehr zur Standpose im unveränderten ScummVM nachgewiesen**: 256 rote Gestenpixel statt 0 initial, anschließend 6 aufeinanderfolgende Frames mit 0 Gestenpixeln; GitHub-Commit `1edcf0c5`, Dialog-CI erfolgreich; zusätzlich zwei farblich unterscheidbare Sprechposen derselben Figur im nativen ScummVM-Dialogschritt auf PR #81 erfolgreich; reale automatisierte Chromium-Gradio-Bedienfolge inklusive Projektimport, Pose-Zuweisung, JSON-Export und Reimport erfolgreich, zusätzlich statische PNG-Pose-Vorschau aus nativen Palette-/Frame-Pixeln im Chromium-Browser mit roter und grüner Pixelprüfung nach Zeilenwechsel und Reimport nachgewiesen; menschliche UI-Abnahme offen; zusätzliche native Richtungs-Sprechpose als separates COST-Einzelbild je N/E/S/W im Gradio-Editor mit Pixel- und Richtungsbeschriftungsprüfung umgesetzt, native Dreh-/Sprech-Gameplay mit vier unterschiedlichen Farbframes und sechs stabilen Standframes bestanden (CI `42883775730`, Job `130066624232`, Code-Commit `6902dc7`; außerdem **zwei unterschiedliche Sprechframes innerhalb derselben Dialogzeile** mit Rückkehr zu sechs Standframes in stock ScummVM, CI `42886572422`, Job `130076341678`, Merge `634afb6`; **zwei eigenständige Mehrframe-Zeilen derselben Figur** in stock ScummVM mit anschließendem Standzustand nachgewiesen, Run `42890566896`, Job `130090292878`, Merge `482375e`; Gradio-Chromium-Export/Reimport zweier Zeilensequenzen ebenfalls bestanden; **Richtungskanäle zweier NPC-Zeilen** mit W-rot/grün und E-blau/gelb im stock ScummVM, inklusive Gradio-Chromium-Authoring und JSON-Reimport, bestanden: CI `42895287701`, Job `130106686621`, Merge `270be816`; **grafische Zeilen-/Richtungs-Timeline** mit Anhängen, Verschieben, Entfernen, GIF-Editorvorschau und Export/Reimport im Chromium bestanden (CI `42898953018`, PR #95, Merge `3410035`; **zwei native Sprechphasen pro Dialogzeile** mit 12/90-Tick-W und unveränderter 1/60-Tick-E-Geste im stock ScummVM bestanden, inklusive Chromium-Export/Reimport: CI `42901243477`, Job `130127449346`, Merge `208e619`; **optionale native Abschlussgeste je Zeile** mit magentafarbenem COST-Frame nach W-Rot/Grün und vor E-Blau/Gelb samt Standrückkehr im stock ScummVM und Chromium-Authoring bestanden: Run `42904734152`, Job `130139641706`, Merge `ead868b`; **direkt im Gradio-Dialogeditor erzeugte Abschluss-PNG-Folge** mit eigenem COST-Slot, Chromium-Export/Reimport und magentafarbenem Abschlussframe nach W-Sprechen und vor E-Sprechen im stock ScummVM bestanden: PR #101, Jobs `130151091545` und `130151090189`, Merge `8557ea0`; **direkter PNG-Dateiimport im NPC-Dialogeditor** für Sprech-/Abschlussfolge mit Chromium-Upload/Export/Reimport und nativer Magenta-Abschlussgeste zwischen W-/E-Sprechen und Standrückkehr im stock ScummVM bestanden: PR #103, Jobs `130161049750` / `130161082960` / `130161083496`, Merge `1cc99f7`; **Copy-on-write-Vereinzelung einer geteilten Sprecher-Costume direkt im Dialogeditor** mit Erhalt anderer Actor-Ressourcen, Chromium-PNG-Import/Export und nativer Magenta-Abschlussgeste samt Standrückkehr im stock ScummVM bestanden: PR #105, native Jobs `130167489043` / `130167388424`, Browser `130167488068` / `130167388133`, Merge `1595e1c`; **geordneter 1..N-PNG-Stapelimport direkt im Dialogeditor** mit Dateinamen-/Frame-ID-Vorschau, Chromium-Mehrfachupload/Export und zweiframiger nativer Abschlussanimation vor Ost-Sprechen samt Standrückkehr im stock ScummVM bestanden: PR #107, native Job `130175052358`, Chromium `130175056189` / `130175014763`, Merge `a685897`; **grafische Umsortierung der vorab hochgeladenen PNG-Folge** mit Chromium-Auswahl-/Verschiebeprüfung, geordneter Vorschau und Export/Reimport in zwei UI-Läufen und bestehendem nativen zweiframigem Abschlussdialog samt Standpose im stock ScummVM bestanden: PR #109, Chromium Jobs `130181832614` / `130181718511`, native Jobs `130181832477` / `130181719158`, Merge `e974946`; **einzelne hochgeladene PNGs vor dem nativen Stapelimport gezielt ausgeschlossen** bei stabiler Sortierung: zwei erfolgreiche Chromium-Abläufe mit Drei-Dateien-Auswahl, Ausschluss des dritten Bilds und JSON-Export/Reimport, ein stock-ScummVM-Lauf mit bestehender zweiframiger Abschlussgeste und Standrückkehr bestanden: PR #111, Chromium Jobs `130188492998` / `130188465475`, native Job `130188494313`, Merge `33c28f5`; **ausgeschlossene Upload-PNGs ohne Neu-Upload wieder aufgenommen** mit Chromium-Entfernen/Wiederaufnehmen/erneutem Ausschließen und exportierter nativer Folge in zwei erfolgreichen Browser-Läufen, bestehender zweiframiger Dialogabschluss und Standrückkehr in zwei stock-ScummVM-Läufen bestanden: PR #113, Chromium Jobs `130193752594` / `130193639385`, native Jobs `130193752872` / `130196817977`, Merge `36187ac`; **pixelbasierte PNG-Miniaturgalerie vor dem nativen Stapelimport** in realem Chromium mit Farben/Reihenfolge nach Upload, Umsortieren, Entfernen und Wiederaufnehmen sowie JSON-Export/Reimport zweimal bestanden; unveränderter zweiframiger Abschlussdialog mit Standrückkehr in stock ScummVM zweimal bestanden: PR #115, Chromium Jobs `130201926707` / `130201843676`, native Jobs `130201843845` / `130203561023`, Merge `6e495d5`))) | menschliche Gradio-Abnahme, eigenständiger Sichtnachweis für angehängte dritte Zeile, vollständiger Lippensync #611: Professor: separate eigene Mundmarken verschieben die sichtbare Sprechpose bei demselben VOC; [Stock-Kontrollvergleich](https://github.com/nauen/adventure_studio/actions/runs/47282618324/artifacts/15816014625). Separate Interaktionszeile, kein Nachweis verzweigter Gespräche. [Benannte Geste aus sechs Originalposen, zehn Schritten und drei Dialogzuordnungen](https://github.com/nauen/adventure_studio/actions/runs/52284549043/job/161692698186) im regulären Studio abgenommen; Schlüsselübergabe und vollständiger Rettungsablauf in unverändertem ScummVM. |
| D04 | Mehrsprachige Textressourcen | A (Teil) | I (Teil: Story-Katalog im gemeinsamen Studio-Projekt; gemeinsamer nativer Export für CHAR, Objektlabels und VOC-Untertitel mit `GameLanguage`) | T (Teil: alte Projektdateien unverändert, gesicherter Katalog und Spiel-ZIP nach Wiederöffnen bytegleich) | V (Teil: [Chrome](https://github.com/nauen/adventure_studio/actions/runs/47538306913), [ScummVM-Export](https://github.com/nauen/adventure_studio/actions/runs/47541555873): DE-/EN-Objektlabel, Untertitel und Stimme; Deutsch nach nativem Laden erhalten) | [Eine neue Zielsprache verlustfrei ergänzen](acceptance/V6_LANGUAGE_CATALOG_EDITOR_PLAN.md#vorhandenen-spielkatalog-um-eine-zielsprache-erweitern): getrennter Entwurf, Export-Sperre bis zur Aktivierung, 36 neue französische Zeilen und alle alten Übersetzungen unverändert, identischer Desktop-/Handy-Export sowie Sprachwechsel, Laden und beide Enden in unverändertem ScummVM. [Geänderte Ausgangstexte im laufenden Entwurf nachführen](acceptance/V6_LANGUAGE_CATALOG_EDITOR_PLAN.md#geänderte-ausgangstexte-im-offenen-sprachentwurf): DE und FR für einen geänderten Hinweis korrigiert, alte übrige Sprachdaten unverändert, bytegleicher Browserexport, neuer Hinweis und beide Enden in unverändertem ScummVM. Weitere Dialogkontexte und neue Sprachaufnahmen bleiben getrennt. [Sichtbarer Sprachschalter](acceptance/V6_LANGUAGE_SELECTOR_PLAN.md) getrennt geprüft; [größere Kataloge mit sichtbaren Seiten und Sprachwiederherstellung](acceptance/V6_LANGUAGE_CAPACITY_PLAN.md) im zehnsprachigen Leuchtturm belegt. [Textkatalog ohne Sprachaufnahmen](acceptance/V6_OBJECT_RENAME_PLAN.md) nutzt dieselben sichtbaren DE-/EN-Knöpfe; eine absichtlich enthüllte Objektbezeichnung bleibt über Sprachwechsel und Laden erhalten. |
| U01 | MIDI-/Soundresource | A (Teil) | I (Teil: Studio-MIDI-Import, SOUN-Export, Raumreferenz) | T (Teil: JSON-/Exporter-Test) | V (Teil: Studio-MIDI als native SOUN mit Stop/Start-PCM-Gate in stock ScummVM, CI `42517572328`) | Weitere Soundformate und allgemeines iMUSE |
| U02 | iMUSE-/Music-State-Übergänge | A (Teil) | I (Teil: benannte MIDI-Stücke getrennt starten, absenken, stoppen, am ausgewählten Musikschlag steuern und den Status als Spielwert erfassen; Start an einer Musikmarke vormerken) | T (Teil: Formular-, Reopen-, Export- und PCM-Test) | V (Teil: [Station 7 in stock ScummVM](https://github.com/nauen/adventure_studio/actions/runs/48209562115/artifacts/16240019007), unabhängiger Pegel und Stopp; [gewählter Takt, Sprung, Fortsetzen und Escape](https://github.com/nauen/adventure_studio/actions/runs/48212827934/artifacts/16242508137); [Aus/Aktiv des gewählten Stücks](https://github.com/nauen/adventure_studio/actions/runs/48216561847/artifacts/16243419282); [echte Musikmarke und wartender Start](https://github.com/nauen/adventure_studio/actions/runs/48220796837/artifacts/16245906586); [Vormerkungen verwerfen, ohne laufende Musik zu stoppen](https://github.com/nauen/adventure_studio/actions/runs/48223489268/artifacts/16247057283); [Anzahl und erste Musikvormerkung als drei Spielwerte](https://github.com/nauen/adventure_studio/actions/runs/48230763409/artifacts/16249714237); [echter Spielstand erhält offene Einsätze](https://github.com/nauen/adventure_studio/actions/runs/48234564888/artifacts/16252425659)) | Pegelgruppen, Geräteprofile und weitere Save/Load-Kontexte offen [Musik-Gesamtpegel speichern und wiederherstellen](acceptance/V6_IMUSE_MASTER_MIX_PLAN.md#nachweis-im-regulären-studio) |
| U03 | VOC-Sprache und Soundeffekte | A (Teil) | I (Teil: VOC-Import, Unicode-Sprachzeilen, eigene Sprach-VOC-/Untertitel-Varianten sowie VOC-Zuordnung zu NPC-Dialogzeilen und Antworten) | T (Teil: JSON-/Exporter-/Unicode-/Dialog-Audiobindungstests, 295 lokal) | V (Teil: VOC-Effekt CI `42522610786`; ASCII-Sprachzeile CI `42524819678`; Umlaut + VOC-Escape CI `42526681259`; Sprachvariante CI `42528788315`; native NPC-Dialog-Stimme und Antwortauswahl CI `42533774527`) | Actor-Lipsync und vollständige Dialoggraphen #611: Professor: [nativer VOC-SOU-Talk-Pfad](https://github.com/nauen/adventure_studio/actions/runs/47280428806/artifacts/15815536646) in einer gespeicherten Interaktionszeile hörbar, mit Untertitel und Ende nach Escape; beide bisherigen Endläufe bestanden. [Station 7: eigener VOC wird vor dem Start stumm geladen](acceptance/V6_RESOURCE_LIFETIME_PLAN.md#nachweis-voc-vorladen), mit bytegleichem mobilem Export und Kaltstart-Gegenprobe; Speicherschutz und Aufheben [im bytegleichen Studio-Export nativ geprüft](acceptance/V6_SOUND_RETENTION_PLAN.md#nachweis-im-regulären-studio). Vormerken ändert unter Druck die Verdrängungsreihenfolge, nicht die laufende Wiedergabe. Weitere Formate und Aufrufkontexte bleiben offen. [Eigenständiger raw2voc-Dateidownload ohne Projekt](acceptance/V6_STANDALONE_RAW_VOC_PLAN.md#nachweis-im-regulären-studio); [Leuchtturm: ganze Rolle, 15 vorbereitete und zugeordnete Sprachzeilen, bytegleicher Desktop-/Handy-Export und repräsentative Sprachzeilen in ScummVM hörbar](https://github.com/nauen/adventure_studio/actions/runs/51843646806/job/160279984170) |
| P01 | Globale Variablen/Objektzustände | A | I (Teil; LH04 raumqualifizierte Lese-Guards; PF02 Wissensvariable nach erfolgreichem Use und kombinierter Zustands-Guard für freie Ausgänge (#425); PF04 zwei unabhängig gesetzte Wissensvariablen im selben Raum; PF05 zwei bewachte Entscheidungsfolgen mit unterschiedlichen Variablen-/Objektzuständen; ST02 Hauptstrom als Guard vor Kühlmittelverbrauch und Kühlungszustand, für Referenzpfad nachgewiesen) | T | V (Teil); [LH-Abnahme](https://github.com/nauen/adventure_studio/actions/runs/46968475873/job/143776066360), [PF-Abnahme](https://github.com/nauen/adventure_studio/actions/runs/46968475873/job/143776066825), [ST-Abnahme](https://github.com/nauen/adventure_studio/actions/runs/46970766153/job/143784442729) (globale Zustands-/Inventarbedingungen) (integriert #533/#536); [Zufallswert im normalen Editor und ScummVM](acceptance/V6_RANDOM_VALUE_PLAN.md); [129. globale Variable und Laden](acceptance/V6_GLOBAL_VARIABLE_CAPACITY.md); [Wertelisten mit adressierbaren Plätzen und Save/Load](acceptance/V6_STATE_LISTS_PLAN.md); [Zeichencodes in Liste und Tabelle speichern und laden](acceptance/V6_CHARACTER_STORAGE_PLAN.md#nachweis-im-regulären-studio); [Gespeicherte Codes aus Liste oder Tabellenzeile als Text anzeigen](acceptance/V6_GLYPH_CODE_AUTHORING_PLAN.md#nachweis-im-regulären-studio); [Ausgewählten Listenbereich mischen und laden](acceptance/V6_STATE_LIST_SHUFFLE_PLAN.md); [Spielzustand wählt den Listenplatz](acceptance/V6_STATE_LIST_DYNAMIC_INDEX_PLAN.md); [Spielwert aus einem gewählten Listenplatz übernehmen](acceptance/V6_GAME_VALUE_TRANSFER_PLAN.md); [Zwei veränderliche Spielwerte vergleichen](acceptance/V6_COMPARE_LIVE_GAME_VALUES_PLAN.md); [Rätselzustand beim Abschluss oder Abbruch eines Hintergrundablaufs setzen](acceptance/V6_ROOM_CUE_PUZZLE_STATE_PLAN.md); [Eine aktuelle Raumkoordinate als Spielwert speichern](acceptance/V6_SAMPLE_ROOM_POSITION_PLAN.md#nachweis-im-regulären-studio) | Langzeit-/Room-Scope und weitere Zufallsvarianten; [vier Rechenarten mit aktuellen Werten im Studio und ScummVM belegt](acceptance/V6_GAME_VALUE_CALCULATION_PLAN.md#nachweis-im-regulären-studio) |
| P02 | Save/Load kompletter Spielzustand | A (Teil) | I (Teil: native Save/Load der reversiblen R09-Tür über den produktiven ScummC-Export #230, keine eigene Komplettzustands-Garantie; LH05 vollständiger Leuchtturm-Save/Load-Replay integriert; PF05 [#428](https://github.com/nauen/adventure_studio/pull/428) beide Enden aus demselben nativen Speicherstand und vier Wissensdialoge nach Reload als Replay authoriert; ST05 [#433](https://github.com/nauen/adventure_studio/pull/433) Pre-Timer-Slot, erneuter Versuch und Alarm/Inventar/Reparaturen nach Load in allen Ursprungsräumen authoriert, für Referenzpfad nachgewiesen) | T (Teil: #230 108/108 native CI grün) | V (Teil: echter ScummVM-Slot nach wieder geöffneter Tür, frischer Interpreter lädt sichtbaren Objektzustand und native Actor-Abkürzung; erneutes Use sperrt Walkbox und führt zum Umweg; [Evidenz 14006824948](https://github.com/nauen/adventure_studio/actions/runs/43359845966/artifacts/14006824948)); [LH-Abnahme](https://github.com/nauen/adventure_studio/actions/runs/46968475873/job/143776066360), [PF-Abnahme](https://github.com/nauen/adventure_studio/actions/runs/46968475873/job/143776066825), [ST-Abnahme](https://github.com/nauen/adventure_studio/actions/runs/46970766153/job/143784442729) (echte native Slots, Wiederherstellung und erneute Enden) (integriert #533/#536) | **Nicht vollständig:** Referenz-Savepoints inklusive Inventar, Variablen, Raum-/Questzustand belegt; keine allgemeine Gesamtsnapshot-Garantie für beliebige laufende Scripts/Animationen ; [spielgesteuerter Zwischenstand getrennt vom manuellen Spielstand](https://github.com/nauen/adventure_studio/actions/runs/48274285359/artifacts/16269159754) im regulären Studio und in unverändertem ScummVM belegt |
| P03 | Spielziel/Quest-Fortschritt | A (Projekt) | I (Teil; LH04 expliziter nativer Abschluss; PF05 [#428](https://github.com/nauen/adventure_studio/pull/428) zwei explizite bewachte Enden mit unterschiedlicher sichtbarer Konsequenz authoriert; ST05 [#433](https://github.com/nauen/adventure_studio/pull/433) bewachtes Rettungskapsel-Ende aus normalem und geladenem/übersprungenem Pfad authoriert, für Referenzpfad nachgewiesen) | T | V (Teil); [LH-Abnahme](https://github.com/nauen/adventure_studio/actions/runs/46968475873/job/143776066360), [PF-Abnahme](https://github.com/nauen/adventure_studio/actions/runs/46968475873/job/143776066825), [ST-Abnahme](https://github.com/nauen/adventure_studio/actions/runs/46970766153/job/143784442729) (erreichbare native Enden mit sichtbaren Konsequenzen) (integriert #533/#536) | Verschiedene Enden |

## 6. Editor-/Compiler-Qualitäten (nicht VM-Opcodes)

| ID | Fähigkeit | Stand | Nächstes Gate |
| --- | --- | --- | --- |
| E01 | Versioniertes JSON-/Story-Modell | I/T (Teil) | Vollständige SCUMM-Mechaniken |
| E02 | Deterministischer SCUMM-Compiler/Linker | I/T (Teil) | Native Gesamt-Abdeckung |
| E03 | Unabhängiger Ressourcen-Binärparser | I/T (Teil): [Spielpaket öffnen, Raumblöcke entnehmen und Strukturbericht herunterladen](acceptance/V6_EXPORT_PACKAGE_REPORT_PLAN.md) | P0.1: weitere Ressourcenvarianten prüfen |
| E04 | Visueller Raum-/Hotspot-Editor | I/T (Demo) | Masken/Walkbox-UI |
| E05 | Actor-/Costume-Editor | Offen | A01–A08 |
| E06 | Cinematic Shot-/Cutscene-Editor | Offen | S03–S09 |
| E07 | Interaktive ScummVM-Vorschau | Probe | Reproduzierbar im Studio |
| E08 | KI-gestützte, validierte Änderungen | I/T (Teil) | Größere Spielmechaniken |
| E09 | Eigene Spielkennung in stock ScummVM | Offen | Separates Kompatibilitäts-Gate |
| E10 | Original-Interpreter-Kompatibilität | Nicht nachgewiesen | Optionales eigenes Gate |

## Bearbeitungsregeln

1. Jede neue Fähigkeit bekommt eine **stabile ID** und ein Testziel.
2. Analyse-Link ist Pflicht, bevor native Kompatibilität behauptet wird.
3. `I` bezieht sich auf **allgemeinen Export**, nicht nur hartkodierte
   Fixture- oder Probe-Module; solche Ausnahmen als „Demo/Probe“ markieren.
4. Für `V` konkrete CI-Run-/Screenshot-/Interaktionsbelege angeben.
5. Nach jedem Arbeitspaket nur die **tatsächlich geänderten** Zeilen
   aktualisieren und den neuen Status in `PROJECT_STATUS.md` spiegeln.
6. Offene Mechaniken anhand der Quellcodebefunde priorisieren,
   nicht anhand der Anzahl früherer grüner Workflows.

Die konkrete Implementierungsreihenfolge für die nächsten Arbeitspakete
steht in [PROJECT_STATUS.md](PROJECT_STATUS.md).

## Archiv: bisherige Integrationsprotokolle

<details>
<summary>Frühere Pakete, Commits und CI-Belege</summary>

## Historischer Integrationsstand (26.11.2026) – nicht aktive Paketauswahl

- **Integriert (26.11.2026):** R06 [#314](https://github.com/nauen/adventure_studio/pull/314), native Wiederherstellung raumspezifischer Actor-Z-Clipping-Profile in regulären und per Escape abgeschlossenen Interaktionen; maskierte und transparente Kontrolle in stock ScummVM bestanden. Merge `459a51ab6a5738d989e37a0334f13df941e0044b`, [Native/Studio](https://github.com/nauen/adventure_studio/actions/runs/45785194352) vollständig grün, [Authoring-Guard](https://github.com/nauen/adventure_studio/actions/runs/45785192359) grün; Core übersprungen.
- **Integriert (26.11.2026):** R06 [#320](https://github.com/nauen/adventure_studio/pull/320), native Actor-Bewegung nach Raumwechsel mit Clipping-Kontrolle in stock ScummVM bestanden; [Native/Studio](https://github.com/nauen/adventure_studio/actions/runs/45803967171) 8/8 grün, Schritte 78/79 Gameplay und Evidenz erfolgreich. Merge `18f95154bfec1aaf6a6ed5b5dc9bfce8c42ab2b0`.
- **Integriert (26.11.2026):** R06 [#321](https://github.com/nauen/adventure_studio/pull/321), native Aktionsanimation eines übertragenen Actors im Zielraum in stock ScummVM bestanden; [Native/Studio](https://github.com/nauen/adventure_studio/actions/runs/45821006309) 8/8 grün nach erfolgreicher Geometry-Wiederholung, Schritte 80/81 Gameplay und Evidenz erfolgreich. Merge `3bdb2b3131e8497527fe8eb72463f081dfa0973d`.
- **Integriert:** R06 [#313](https://github.com/nauen/adventure_studio/pull/313), dynamisches Z-Clipping nach Raumtransfer inklusive Escape und Redraw; Merge `20b2c07bca2d0187a8133c614bbe39422409013f`; [Native/Studio](https://github.com/nauen/adventure_studio/actions/runs/45749196708) alle acht relevanten Shards grün, Geometry-Schritt 74 erfolgreich. R06 bleibt V (Teil).
- **Zurückgestellt:** #293/#295/#297/#299/#301/#303. Branches erhalten; ZP05+ fail-closed; R06 bleibt V (Teil).

- **Integriert:** [#312](https://github.com/nauen/adventure_studio/pull/312), Zielraumprofile nur für anwesende Actors, Merge `00d391fa69fde03e6a80db9faccfa4de4e4812ee`; [Core](https://github.com/nauen/adventure_studio/actions/runs/45538837093) und [Native/Studio](https://github.com/nauen/adventure_studio/actions/runs/45538842077) erfolgreich; [Gameplay-Artefakt](https://github.com/nauen/adventure_studio/actions/runs/45538842077/artifacts/14992198888).
- **Integriert:** [#311](https://github.com/nauen/adventure_studio/pull/311), wiederverwendbare Actor-Z-Clipping-Profile, Merge `9dbcb2a1870f5920a1ffe1d577a118b2dfdb6223`; [Core](https://github.com/nauen/adventure_studio/actions/runs/45523680607) und [Native/Studio](https://github.com/nauen/adventure_studio/actions/runs/45523686686) erfolgreich; [Gameplay-Artefakt](https://github.com/nauen/adventure_studio/actions/runs/45523686686/artifacts/14987105233). R06 bleibt V (Teil).
- **Integriert:** R08 [#264](https://github.com/nauen/adventure_studio/pull/264) konkaver Korridor, R09 [#267](https://github.com/nauen/adventure_studio/pull/267) zwei reversible Gates über Raumrückkehr; beide Teilfähigkeiten, keine vollständige Matrixfreigabe.

- **Integriert:** R06 [#310](https://github.com/nauen/adventure_studio/pull/310), native Actor-Raumtransfers mit Zielposition und Z-Clipping, Merge `d9be9e58541b3915c32cf1e600930d4bad93d8d1`. [Core](https://github.com/nauen/adventure_studio/actions/runs/45510002671), [Native/Studio](https://github.com/nauen/adventure_studio/actions/runs/45510010732) vollständig erfolgreich; [Transfer-Gameplay](https://github.com/nauen/adventure_studio/actions/runs/45510010732/artifacts/14980236628), [Retarget-Fix-Evidenz](https://github.com/nauen/adventure_studio/actions/runs/45510010732/artifacts/14976034924). R06 bleibt V (Teil).

- **Integriert:** R06 [#309](https://github.com/nauen/adventure_studio/pull/309), optionale Wiederherstellung der initialen Actor-Z-Ebene bei Raumrückkehr, Merge `f0c9e6ba8eac0fee344e976be59e72a6997862e8`. [Core](https://github.com/nauen/adventure_studio/actions/runs/45480583758), [Native/Studio](https://github.com/nauen/adventure_studio/actions/runs/45480592832) inklusive aller vier nativen Shards und Room-Return-Verify/Upload erfolgreich; [Gameplay-Evidenz](https://github.com/nauen/adventure_studio/actions/runs/45480592832/artifacts/14968500852). [Main-Core](https://github.com/nauen/adventure_studio/actions/runs/45499313071) grün. #306/#308 bleiben integriert; R06 bleibt V (Teil).

- **Integriert:** #327 Core-Testvertrag, Merge `7ee9aee`, Main-Core grün; keine Runtimeänderung.
- **Zurückgestellt:** #323/#325/#326 sowie die älteren gestapelten R06-Proben; keine parallele Featureentwicklung.

## Historische Matrix-Einleitung (älterer Integrationsstand)

### Vorheriger Integrationskopf (abgeschlossen)

- **Hauptziel:** Vollständiger nativer SCUMM-v6-Generator ohne Zusatzruntime; Studio/JSON-v1/Story → ScummC-v6 → unverändertes stock ScummVM. Kein NPC-Komfort nach #190.
- **Integriert:** #289 (R06/#288, native Kamera übernimmt bereits laufenden Actor B nach Inspektionsfahrt), Merge `07447b59c7071eddc8c179cd94548dc20f9bc319`, [Native-CI 45271886275](https://github.com/nauen/adventure_studio/actions/runs/45271886275) alle vier Shards grün, [Gameplay-Artefakt](https://github.com/nauen/adventure_studio/actions/runs/45271886275/artifacts/14868911102); [Main-Core 45287621440](https://github.com/nauen/adventure_studio/actions/runs/45287621440) grün. R06 bleibt V (Teil); R08 #264 und R09 #267 sind ebenfalls integrierte Teilfähigkeiten.
- **Jetzt – genau eine Fähigkeit:** [#290 / PR #291](https://github.com/nauen/adventure_studio/pull/291), Actor B während des laufenden Walks ohne WaitActor auf ein neues natives Ziel umlenken. PR gegen main, Head `b538de018c54896d0e4d716e30dfc69cffbe7ffb`.
- **Abnahme:** Nach echtem stationärem Kamera-Rundgang mindestens drei native Links- und drei Rechtsbewegungs-Frames mit Umkehr und mindestens 90 Weltpixel rechtsgerichteter Weiterfahrt, drei unabhängig exportierte masked/transparent/wrong-box-Spiele; kein Teleport, keine Lockerung bestehender Masken-/Walkbox-Gates. Der PR ergänzt Probes/Tests/CI, keinen neuen allgemeinen Modell- oder Writer-Pfad; der Nachweis vorhandener nativer WalkActor-Komposition ist nicht automatisch eine neue authorierbare Produktfähigkeit.
- **Blocker/Nachweis (24.11.2026):** [Core 45287762974](https://github.com/nauen/adventure_studio/actions/runs/45287762974) grün; [Native 45287770846](https://github.com/nauen/adventure_studio/actions/runs/45287770846) Actor/Mask/Story grün, Retarget-Gameplay-Schritt und Artefakt-Upload im Geometry-Shard grün ([Artefakt 14875277048](https://github.com/nauen/adventure_studio/actions/runs/45287770846/artifacts/14875277048)); Geometry-Gesamtgate noch laufend. Kein Merge und keine zusätzliche V-Freigabe vor vollständigem finalem Gate.
- **Danach – genau ein Folgepaket:** #293 (beide Actors während des Walks umlenken) nur nach #291-Integration und Prüfung, ob dies eine tatsächlich noch offene Produktfähigkeit oder lediglich erneute Kombination bereits belegter Primitive ist. Keine weitere Probe ohne konkrete offene Abnahme. #295 → #297 → #299 → #301 → #303 bleiben zurückgestellt; alte Native-Runs dieser fünf PRs rot, #293 alter Native-Run grün, aber nicht auf aktualisierter Basis. ZP05+ bleibt fail-closed.



**R06 – Konsolidierung 2026-11-22:** [PR #262](https://github.com/nauen/adventure_studio/pull/262) ist nach vollständiger nativer CI gemergt (`128c9ff`): vier gleichzeitige weltfeste ZP01–ZP04-Masken bei Kamera-Hin-/Rückfahrt mit getrennten Actor-Positionen und unabhängigen Kontrollen sind eine belegte **Teilfähigkeit**. Die ältere R06-Zeile unten enthält den historischen Zwischenstand vor Merge und ist nicht als aktueller Merge-Status zu lesen. **Neu aktiv, nicht abgenommen:** [Issue #265](https://github.com/nauen/adventure_studio/issues/265) prüft die noch offene Kombination eines durchgehend *laufenden* Actors über alle vier Masken bei Kamerafahrt im echten stock ScummVM. Bis zu Gameplay-Evidenz und grünen Pflichtgates kein neuer V-Abschluss. ZP05+ bleibt fail-closed; R08 #264 und R09 #260 bleiben ungemergt.


Stand: 2026-11-18. **Zentrale Liste der nativen Fähigkeiten, die wir für
typische vollständige SCUMM-v6-Adventures benötigen.** Die Matrix ist
ein fortzuschreibender Katalog und noch kein Anspruch, sämtliche
proprietären Varianten und Sonderfälle vollständig erfasst zu haben.

**Verbindlicher Referenzvertrag:** [SCUMM-v6-Referenzbibliothek](scumm-v6-reference/README.md)
mit [nativen Primitiven](scumm-v6-reference/NATIVE_PRIMITIVES.md),
[Abnahmeszenarien](scumm-v6-reference/SCENARIOS.md) und einem
[maschinenlesbaren Quellenindex](scumm-v6-reference/capability_sources.json).
Diese **Matrix bleibt die einzige Quelle** für Funktions-IDs und
Fortschrittsstatus; die Referenzbibliothek wiederholt sie nicht.
`tests/test_scumm_reference_contract.py` prüft den Quellenindex auf
Vollständigkeit gegenüber den 64 IDs.

**R07 – IM02/ZP04 Einzelpaket #257 (2026-11-18, nativ abgenommen und gemergt):**
Die vierte unabhängige Objekt-Z-Maske des geöffneten IM02-Bildzustands ist im Modell validiert, im realen Gradio-/Chromium-Studio als PNG authorierbar, im JSON-v1-/Story-Roundtrip erhalten und über den produktiven ScummC-IM02-`imgdecl`-Writer als `OpenZ04.bmp` exportiert; IM02 ZP01+ZP02+ZP03 sind Voraussetzung. [PR #258](https://github.com/nauen/adventure_studio/pull/258), Squash [`7527b8d`](https://github.com/nauen/adventure_studio/commit/7527b8d06662de15450b2ab581d5688f74b9b9c8). [Core 44217985572](https://github.com/nauen/adventure_studio/actions/runs/44217985572) und [vollständige Integration 44218026305](https://github.com/nauen/adventure_studio/actions/runs/44218026305) mit Studio, Dialogue, Inventory und 4/4 nativen Matrix-Jobs grün auf `f0c990de`. In **drei getrennten stock-ScummVM-Kontrollspielen**: BOXD4 maskiert **0**, transparente ZP04 **1476** und falsche BOXD3 **1476** sichtbare Actor-Pixel; `native_im02_zp04_passed: true`. [Native Spiele, Screenshot- und Pixel-Evidenz](https://github.com/nauen/adventure_studio/actions/runs/44218026305/artifacts/14388748875) · [echte Chromium-/Studio-Evidenz](https://github.com/nauen/adventure_studio/actions/runs/44218026305/artifacts/14388114712). **R07 bleibt Teilfähigkeit; weitere Objektzustände und ZP05+ sind nicht mitabgenommen.**

**R07 – IM01/ZP04 Einzelpaket #255 (2026-11-18, nativ abgenommen und gemergt):**
Vierte unabhängig authorierbare IM01-Objekt-Z-Maske über RoomHotspot, echtes Gradio-/Chromium-PNG, optionales JSON-v1-/Story-Feld und produktiven ScummC-Writer mit `Z04.bmp`; setzt IM01 ZP01+ZP02+ZP03 voraus, IM02 bleibt unabhängig bei ZP01–ZP03. [PR #256](https://github.com/nauen/adventure_studio/pull/256) als Squash [`d834f77`](https://github.com/nauen/adventure_studio/commit/d834f77faab5a31773bbe004ce1be0da9b6eb8a3) auf `main`, [Core-CI 44208784590](https://github.com/nauen/adventure_studio/actions/runs/44208784590) und [vollständige Studio-/Native-CI 44208821207 (Versuch 2)](https://github.com/nauen/adventure_studio/actions/runs/44208821207) inklusive Dialogue, Inventory und aller vier nativen Shards erfolgreich. Drei unabhängige echte stock-ScummVM-Kontrollspiele: BOXD4 maskiert **0**, transparente ZP04 **1476**, falsch BOXD3 **1476** sichtbare Actor-Pixel; `native_im01_zp04_passed: true`. [Native Spiel-/Screenshot-Evidenz](https://github.com/nauen/adventure_studio/actions/runs/44208821207/artifacts/14385274768), [Chromium-/Studio-Evidenz](https://github.com/nauen/adventure_studio/actions/runs/44208821207/artifacts/14385815321). **IM01 jetzt bis ZP04, IM02 bis ZP03 unabhängig authorierbar; R07 insgesamt weiter Teilfähigkeit.** Kein NPC-Komfort.

**R07 – IM02/ZP03 Einzelpaket #253 (2026-11-18, nativ abgenommen und gemergt):**
Dritte unabhängige Open-State-Maske IM02/ZP03 über RoomHotspot, reales Gradio-/Chromium-PNG, optionales JSON-v1-/Story-Roundtrip-Feld und produktiven ScummC-IM02-Writer mit `OpenZ03.bmp` (IM02 ZP01+ZP02 notwendig). [PR #254](https://github.com/nauen/adventure_studio/pull/254) als Squash [`53e8c4d`](https://github.com/nauen/adventure_studio/commit/53e8c4d1587f873878d7eb4ae4573dc75396a5ff) auf `main`, Core [44192422484](https://github.com/nauen/adventure_studio/actions/runs/44192422484) und vollständige Studio-/Native-CI [44192469948 (Versuch 2)](https://github.com/nauen/adventure_studio/actions/runs/44192469948) einschließlich aller vier nativen Shards, Dialogue und Inventory grün. Drei echte stock-ScummVM-Kontrollspiele: BOXD3 maskiert **0**, transparent **1476**, falsche BOXD2-Zuordnung **1476** sichtbare Actor-Pixel; `native_im02_zp03_passed: true`. [Native Spiel-/Screenshot-Evidenz](https://github.com/nauen/adventure_studio/actions/runs/44192469948/artifacts/14376593665), [Browser-Evidenz](https://github.com/nauen/adventure_studio/actions/runs/44192469948/artifacts/14378450483). IM01 und IM02 jeweils bis ZP03 unabhängig authorierbar; **R07 insgesamt weiterhin Teilfähigkeit**.

**R07 – IM01/ZP03 Einzelpaket #250 (2026-11-17, nativ abgenommen und gemergt):**
Drittes unabhängig authorierbares Grundbild-ZP03 von RoomHotspot und Studio-PNG über JSON-v1/Story-Roundtrip bis zum produktiven IM01-ScummC-Export mit ZP01/ZP02/ZP03. [PR #251](https://github.com/nauen/adventure_studio/pull/251) (Squash [`48ea235`](https://github.com/nauen/adventure_studio/commit/48ea23525e4f71b19e25a38ae407d9d86c17a17b)) auf `main`, Core [44181354103](https://github.com/nauen/adventure_studio/actions/runs/44181354103) und vollständige Studio-/Native-CI [44181364538](https://github.com/nauen/adventure_studio/actions/runs/44181364538) einschließlich 4/4 nativen Shards grün. Drei echte stock-ScummVM-Kontrollspiele: BOXD3-Maske **0**, transparent **1556**, falsche BOXD2-Zuordnung **1556** Actor-Pixel; `native_im01_zp03_passed: true`, [native Evidenz](https://github.com/nauen/adventure_studio/actions/runs/44181364538/artifacts/14372951461) und [Browser-Evidenz](https://github.com/nauen/adventure_studio/actions/runs/44181364538/artifacts/14373241003). **R07 bleibt Teilfähigkeit**; IM02/ZP03 ist nicht Teil von #251 und noch nicht implementiert.

**D03 – Editor-Ergänzung (2026-11-11, Abnahme ausstehend):**
Mehrere ungespeicherte NPC-Sprechfolgen können über die vorhandene
native Writer-/Validatorroutine gemeinsam in den Projektstand
übernommen werden. Ein Fehler blockiert die gesamte Übernahme;
eine explizite Bestätigung ist erforderlich. Kein neuer Opcode,
keine Änderung am Projektformat oder D03-Capability-Status.

**D03 – Editor-Ergänzung (PR #189, Core-/Chromium-CI bestanden):**
Ungespeicherte NPC-Sprechfolgen können aus der Entwurfsübersicht
einzeln nach ausdrücklicher Bestätigung verworfen werden. Andere
Sitzungsentwürfe bleiben erhalten; für das aktive Ziel erscheint
die gespeicherte Folge. Kein neuer nativer Opcode, keine Änderung
an COST-/SCUMM-v6-Ausgabe und kein geänderter D03-Capability-Status.

**D03 – Editor-Ergänzung (PR #187, CI-Abnahme bestanden):**
Die Gradio-6-Oberfläche bindet eine `beforeunload`-Warnung für
aktive und zwischengespeicherte NPC-Sprechfolgenentwürfe ein.
Core-/Chromium-CI je zweimal grün (Runs `43046439156`,
`43046446969`, `43046439114`, `43046447015`).
Menschliche Browser-Abnahme offen; D03-Capability-Status und
nativer COST-/SCUMM-v6-Export unverändert.

**D03 – aktuelle Editor-Ergänzung (PR #186, CI-Abnahme bestanden):**
Nach dem Speichern einer NPC-Sprechfolge während einer offenen
Projektwechselwarnung zeigt der Editor nur die verbleibenden
ungespeicherten Zeilen/Richtungen; bei vollständigem Speichern
wird dies ausdrücklich bestätigt. Kein automatischer Projektwechsel,
keine Änderung an Projektformat, COST-/Opcode-Ausgabe oder
Capability-Status. Core-/Chromium-CI je zweimal grün (Runs
`43029799583`, `43029813622`, `43029799611`, `43029813958`).
Native stock-ScummVM-Abnahme von PR #185 bleibt gültig.
Menschliche UI-Abnahme offen. Nächstes Editorpaket: Beim
Browser-Tab-Verlassen vor ungespeicherten Entwürfen warnen.

**D03 – aktuelle Editor-Ergänzung (PR #185, CI-Abnahme bestanden):**
Die Projektwechselwarnung kann eine betroffene ungespeicherte
Sprechfolge mit Zeilen-ID und Blickrichtung direkt im bestehenden
NPC-Editor auswählen, einschließlich der korrekten Costume-
Vorschau. Der Wechsel öffnet lediglich den Sitzungsentwurf;
native Projekt- und COST-/Opcode-Daten sowie Capability-Status
bleiben unverändert. Core-, Chromium- und stock-ScummVM-CI
je zweimal grün (Runs `43026977699`, `43026985048`,
`43026977821`, `43026985072`, `43026977775`,
`43026986314`). Menschliche UI-Abnahme offen.
Nächstes Editorpaket: die offene Verlustliste nach Speichern
einer betroffenen Folge neu berechnen.

**D03 – aktuelle Editor-Ergänzung (PR #184, CI-Abnahme bestanden):**
Vor dem Projektdateiwechsel nennt der Editor alle offenen
NPC-Sprechfolgenentwürfe mit Zeile, Blickrichtung und stabiler
ID, inklusive der aktiven Eingabe. Die Liste ist nur Anzeige,
keine Änderung an Projektformat, nativer COST-/Opcode-Ausgabe
oder Capability-Status. Core-/Chromium-CI je zweimal grün
(Runs `43024142670`, `43024150087`, `43024142817`,
`43024150372`); stock-ScummVM-CI nach gezieltem Timing-Retry
grün (`43024149992`). Menschliche UI-Abnahme offen.
Nächstes Editorpaket: betroffene Zeile/Richtung aus der
Warnung direkt zur Bearbeitung öffnen.

**D03 – aktuelle Editor-Ergänzung (PR #183, CI-Abnahme bestanden):**
Ein Wechsel der nativen Projektdatei erfordert bei noch offenen
NPC-Sprechfolgenentwürfen eine ausdrückliche Bestätigung.
Abbrechen erhält den bestehenden Projekt- und Sitzungsspeicher;
Bestätigen lädt die neue Datei und setzt den Entwurfsspeicher zurück.
Kein neuer Opcode, keine Änderung an COST-/Projektformat oder
Capability-Status. Core-, Chromium- und stock-ScummVM-CI je
zweimal grün (Runs `43013379811`, `43013386797`,
`43013379816`, `43013386909`, `43013379961`,
`43013386770`). Menschliche UI-Abnahme offen.
Nächstes Editorpaket: Betroffene Dialogzeilen und Blickrichtungen
im Bestätigungsdialog aufzählen.

**D03 – aktuelle Editor-Ergänzung (PR #182, CI-Abnahme bestanden):**
Ungespeicherte NPC-Sprechfolgenentwürfe bleiben je Dialogzeile und
Blickrichtung innerhalb der Editor-Sitzung beim Zielwechsel erhalten.
Auch Frame-Wiederholungen werden wiederhergestellt. Ein neu geladenes
Projekt startet ohne Entwürfe aus der vorherigen Datei. Kein Eingriff
in Projektformat, native COST-/Opcode-Ausgabe oder Capability-Status.
Core-CI zweimal, Chromium-CI zweimal und stock-ScummVM-CI grün
(Runs `43010611586`, `43010618494`, `43010611601`,
`43010618610`, `43010618465`). Menschliche UI-Abnahme offen.
Nächstes Editorpaket: Vor einem Projektdateiwechsel über noch
ungespeicherte Sprechfolgenentwürfe informieren.

**D03 – aktuelle Editor-Ergänzung (PR #181, CI-Abnahme bestanden):**
Der NPC-Sprechfolgeneditor unterscheidet den noch nicht gespeicherten
Entwurf vom nativen Projektstand der gewählten Dialogzeile und
Blickrichtung, auch nach Speichern oder Verwerfen. Frame-Reihenfolge
und Wiederholungen bleiben beim Vergleich relevant. Keine Änderung
an Projektformat, COST-/Opcode-Ausgabe oder Capability-Status.
Core-CI zweimal, Chromium-CI zweimal und stock-ScummVM-CI grün
(Runs `42997451056`, `42997457816`, `42997454461`,
`42997457721`, `42997457852`). Menschliche UI-Abnahme offen.
Nächstes Editorpaket: Ungespeicherte Entwürfe bei Zielwechsel
vor unbeabsichtigtem Verlust schützen.

</details>

<details>
<summary>Historische D03-Editor-Ergänzungen</summary>

**D03 – aktuelle Editor-Ergänzung (PR #180, CI-Abnahme bestanden):**
Der Editor kann ungespeicherte NPC-Sprechfolgenänderungen bewusst
verwerfen und die vorhandene native Folge der gewählten Dialogzeile
und Richtung aus dem Projekt wiederherstellen. Veraltete Editor-
Vorschauen werden geleert. Keine Projekt-/Costume-/Opcode-Änderung,
kein Capability-Statuswechsel. Core-/Chromium-CI je zweimal und
stock-ScummVM-CI grün (Merge `2ecc5143`, Runs `42991905022`,
`42991905238`, `42991905095`). Menschliche UI-Abnahme offen.
Nächstes Editorpaket: Entwurf gegenüber gespeichertem Stand als
ungespeichert/identisch kennzeichnen.

**D03 – aktuelle Editor-Ergänzung (PR #179, CI-Abnahme bestanden):**
Ein ausgewählter nummerierter NPC-Sprechfolgeschritt kann direkt
hinter sich dupliziert werden; die Frame-ID muss nicht erneut
ausgewählt werden. Nur der Editorentwurf ändert sich, native
COST-/SCUMM-v6-Ausgabe und Capability-Status bleiben unverändert.
Core-/Chromium-CI je zweimal und stock-ScummVM-CI grün
(Merge `bdf03581`, Runs `42989783006`, `42989782942`,
`42989783195`). Menschliche UI-Abnahme offen. Nächstes Paket:
Editorentwurf verwerfen und gespeicherte Folge wiederherstellen.

**D03 – aktuelle Editor-Ergänzung (PR #178, CI-Abnahme bestanden):**
Der Editor kann einen importierten PNG-Sprechframe unmittelbar vor
oder nach dem gewählten nummerierten Schritt einfügen. Wiederholte
Frames und beliebige gültige Einfügepositionen bleiben erhalten;
kein Schreibvorgang bis zur separaten Speichern-Aktion. Keine
Modell-/COST-/Opcode-Änderung und kein Capability-Statuswechsel.
Core-CI zweimal grün, Chromium im ersten und gezielten dritten
Lauf grün (ein später unabhängiger Sprite-Redo-Testfehler im
zweiten), stock-ScummVM-CI grün (Merge `21ceb449`, Runs
`42986776661`, `42986776696`, `42986776677`). Menschliche
UI-Abnahme offen. Nächstes Paket: ausgewählten Schritt duplizieren.

**D03 – aktuelle Editor-Ergänzung (PR #177, CI-Abnahme bestanden):**
Ein nummerierter NPC-Sprechfolgeschritt kann im Editor durch einen
anderen vorhandenen Costume-Frame ersetzt werden. Index und übrige
Folge bleiben erhalten; die Aktion schreibt keine Modell-/COST-
oder SCUMM-v6-Projektdaten. Kein neuer Opcode und keine Änderung
des Capability-Status. Core-/Chromium-CI je zweimal grün,
stock-ScummVM-CI nach gezielter Wiederholung des bekannten
Frame-Abtast-Timingfehlers grün (Merge `ec865541`, Runs
`42985182737`, `42985183040`, `42985182780`). Menschliche
UI-Abnahme offen. Nächstes Paket: Frame vor/nach gewähltem
Sprechschritt einfügen.

**D03 – aktuelle Editor-Ergänzung (PR #176, CI-Abnahme bestanden):**
Die nummerierte NPC-Sprechfolgenauswahl rendert die tatsächliche
Costume-Pixelpose des ausgewählten Entwurfsschritts. Auch beim
Ändern der Folge bleiben Schritt und Bild gekoppelt; es wird
nichts gespeichert oder an der nativen Engine geändert.
Kein neuer Opcode, keine Änderung des Capability-Status.
Core-/Chromium-CI je zweimal und stock-ScummVM-CI grün
(Merge `1aa9a3e4`, Runs `42983378901`, `42983378864`,
`42983378851`). Menschliche UI-Abnahme offen. Nächstes Paket:
einen vorhandenen nummerierten Schritt direkt durch einen anderen
Costume-Frame ersetzen.

**D03 – aktuelle Editor-Ergänzung (PR #175, CI-Abnahme bestanden):**
Die PNG-Frame-Auswahl des NPC-Sprechfolgeneditors zeigt die
gewählte Pose vor dem Anhängen mit echten Costume-Pixeln. Auswahl
und Bild reagieren auf Projekt-/Sprecherwechsel. Kein Modell-/COST-
oder Opcode-Eingriff und keine Änderung des Capability-Status.
Core-/Chromium-CI je zweimal grün (Merge `b41ae487`, Runs
`42981767588`, `42981767768`). Kein neuer ScummVM-Run für
den rein lesenden UI-Diff; letzter nativer Lauf `42979576719`.
Menschliche UI-Abnahme offen. Nächstes Editorpaket: Pixelbild des
gewählten bereits eingefügten Folgenschritts anzeigen.

**D03 – aktuelle Editor-Ergänzung (PR #174, CI-Abnahme bestanden):**
Sprechfolgen können jetzt im NPC-Dialogeditor per Frame-Dropdown
und nummerierter Schrittauswahl ohne Komma-Texteingabe erstellt,
verschoben und entfernt werden (auch wiederholte Frames).
Erst die vorhandenen Speicher-/Vorlagenaktionen schreiben das
Projekt; keine Modell-/COST-/SCUMM-v6-Opcode-Änderung und keine
Statusänderung der Capability. Core-/Chromium-CI je zweimal,
stock-ScummVM-CI grün (Merge `94a83464`, Runs `42979576693`,
`42979576683`, `42979576719`). Menschliche UI-Abnahme offen.
Nächstes Editorpaket: ausgewählte Pose vor dem Anhängen visuell
mit echten Costume-Pixeln zeigen.

**D03 – aktuelle Editor-Ergänzung (PR #173, CI-Abnahme bestanden):**
Der NPC-Dialogeditor kann jetzt auch die noch ungespeicherte
Sprechframe-Folge mit echten COST-Pixeln und einstellbarer Bilddauer
animieren. Die Vorschau validiert Frame-IDs, Ziel und Costume wie
der Speichervorgang, ändert aber keinerlei Projektdaten. Kein neuer
SCUMM-v6-Opcode; die Engine-Abspielrate wird nicht nachgestellt
und der Capability-Status bleibt unverändert. Core-/Chromium-CI
je zweimal, stock-ScummVM-CI grün (Merge `c6204ef8`, Runs
`42977464651`, `42977464576`, `42977464512`). Menschliche
UI-Abnahme offen. Als Nächstes die Framefolge klickbar erstellen
und umsortieren.

**D03 – aktuelle Editor-Ergänzung (PR #172, CI-Abnahme bestanden):**
Gespeicherte NPC-Sprechfolgenvorlagen zeigen vor ihrer Anwendung
zusätzlich eine echte COST-Pixelanimation mit nativen Frame-Versätzen,
gespeicherter Frame-Reihenfolge und frei wählbarer Editor-Bilddauer.
Projekt, zugewiesene Animation und nativer SCUMM-v6-Export bleiben
unverändert; die Engine-Abspielrate wird nicht simuliert. Kein neuer
Opcode und keine Änderung des Capability-Status. Core-/Chromium-CI
je zweimal, stock-ScummVM-CI grün (Merge `a155af14`, Runs
`42975787067`, `42975787111`, `42975787000`). Menschliche
UI-Abnahme offen. Nächstes Editorpaket: ungespeicherte Sprechfolge
vor der Übernahme visuell abspielen.

**D03 – aktuelle Editor-Ergänzung (PR #171, CI-Abnahme bestanden):**
Der NPC-Dialogeditor zeigt vor Anwendung einer gespeicherten
Sprechfolgenvorlage Costume, Framezahl, native Frame-Reihenfolge
und Zielkompatibilität. Bei fehlendem oder fremdem Costume-Ziel
ist die Anwendung deaktiviert; native COST-/SCUMM-v6-Ausgabe und
Capability-Status bleiben unverändert. Core-/Chromium-CI je zweimal
und stock-ScummVM-CI grün (Merge `68d0d207`, Runs `42974596952`,
`42974618351`, `42974597034`, `42974618382`, `42974618367`).
Menschliche UI-Abnahme offen. Nächstes Editorpaket: visuelle
Animationsvorschau der Vorlagenframes.

**D03 – aktuelle Editor-Ergänzung (PR #170, CI-Abnahme bestanden):**
Persistente Sprechfolgenvorlagen können validiert ins editierbare
PNG-Frame-Eingabefeld geladen werden, ohne die native Animation
oder das Projekt zu verändern. Erst das separate Aktualisieren
speichert den Vorlageninhalt. Kein neuer SCUMM-v6-Opcode und keine
Änderung des Capability-Status. Core-/Chromium-CI je zweimal grün,
stock-ScummVM-CI im gezielten Wiederholungslauf nach bekanntem
Timing-Fehler grün (Merge `7798745a`, Runs `42973044194`,
`42973066066`, `42973044123`, `42973065810` Versuch 2,
`42973065817` Versuch 2). Menschliche UI-Abnahme offen.
Nächstes Editorpaket: Vorlageninhalt und Costume vor Anwendung anzeigen.

**D03 – aktuelle Editor-Ergänzung (PR #169, CI-Abnahme bestanden):**
Der Inhalt persistenter NPC-Sprechfolgenvorlagen kann über das
Studio mit validierten Frame-IDs ersetzt werden. Die Bearbeitung
verändert keine bereits zugewiesenen COST-Animationen und fügt
keine nativen Ressourcen hinzu. Core-/Chromium-CI jeweils zweimal,
stock-ScummVM-CI grün (Merge `9dfc6676`, Runs `42972075904`,
`42972095162`, `42972075837`, `42972095157`, `42972095201`).
Menschliche UI-Abnahme offen. Nächste Editorfunktion: Vorlageninhalt
zum Bearbeiten in das Eingabefeld laden.

**D03 – aktuelle Editor-Ergänzung (PR #168, CI-Abnahme bestanden):**
Persistente NPC-Sprechfolgenvorlagen können im Gradio-Editor
umbenannt und gelöscht werden. Namen werden auf Duplikate geprüft;
Löschen ändert keine bereits zugewiesenen COST-Animationen.
Das optionale Projekt-JSON-Feld und der native Exportvertrag bleiben
unverändert. Core-/Chromium-CI je zweimal und stock-ScummVM-CI
bestanden (Merge `9bd627c7`, Runs `42971106128`, `42971131395`,
`42971106080`, `42971131510`, `42971131455`). Menschliche
UI-Abnahme offen. Nächstes Editorpaket: Vorlageninhalt aktualisieren.

**D03 – aktuelle Editor-Ergänzung (PR #167, CI-Abnahme bestanden):**
Benannte NPC-Sprechfolgenvorlagen bleiben nun über Studio-Sitzungen
erhalten: optionales, validiertes Projekt-JSON-Feld mit Costume und
nativen PNG-Frame-IDs, beim Reimport wieder in der UI auswählbar.
Bestehende v1-Dateien ohne Vorlagen bleiben lesbar; native COST-
Ressourcen und SCUMM-v6-Capability-Status unverändert. Core-/Chromium-
CI je zweimal, stock-ScummVM-Inventar-CI grün, stock-ScummVM-Dialog-
CI im Wiederholungslauf nach Timing-Fehler grün (Merge `1584c606`,
Runs `42969447126`, `42969455639`, `42969447250`, `42969455636`,
`42969455797`, `42969455654` Versuch 2). Menschliche UI-Abnahme
offen. Nächstes Editorpaket: Vorlagen umbenennen und entfernen.

**D03 – aktuelle Editor-Ergänzung (PR #166, CI-Abnahme bestanden):**
Benannte Sprechfolgenvorlagen können innerhalb einer Studio-Sitzung
zwischen NPC-Dialogzeilen derselben Costume angewendet werden.
Validierte native Frame-IDs werden pro Zielzeile über den bestehenden
COST-Authoring-Pfad gespeichert; Vorlagen selbst sind nicht Teil
der Projektdatei. Keine Änderung am SCUMM-v6-Opcode-/Ressourcenvertrag
oder der Matrixbewertung. Core-/Chromium-CI je zweimal,
stock-ScummVM-CI grün (Merge `075f76e9`; Runs `42967973393`,
`42967981930`, `42967973479`, `42967981911`, `42967981973`).
Menschliche UI-Abnahme offen. Nächste Editor-Funktion: persistente
Projektvorlagen mit kompatibler JSON-Versionierung.

**D03 – aktuelle Editor-Ergänzung (PR #165, CI-Abnahme bestanden):**
Die NPC-Dialog-Sprite-Sheet-Historie bietet jetzt beschriftete
Bearbeitungsstände und direkte Auswahl jedes verfügbaren Schritts.
Stale Sheet-/Raster-/Zellkontexte und ungültige Auswahlpositionen
werden abgelehnt. Dies ändert keine native COST-/SCUMM-v6-Fähigkeit
oder Matrixbewertung. Core-/Chromium-CI je zweimal und stock-
ScummVM-CI grün (Merge `039f22ad`; Runs `42966089591`,
`42966116983`, `42966089618`, `42966117054`, `42966117068`).
Menschliche UI-Abnahme offen. Nächste Editor-Funktion:
benannte Bildfolgenvorlagen zwischen NPC-Dialogzeilen wiederverwenden.

**D03 – aktuelle Editor-Ergänzung (PR #164, CI-Abnahme bestanden):**
Im visuellen Dialog-Sprite-Sheet-Editor sind jetzt bis zu 20
aufeinanderfolgende Änderungen der Abspielfolge rückgängig machbar
und wiederherstellbar. Die sichtbare Verlaufsposition und der
Sheet-/Raster-/Zell-Kontextschutz betreffen ausschließlich den Editor;
die native COST-/SCUMM-v6-Abdeckung und ihr Status bleiben unverändert.
Core-CI zweimal, Chromium-CI zweimal, stock-ScummVM-CI grün
(Merge `39fa8d07`; Runs `42965034647`, `42965029471`,
`42965034831`, `42965029443`, `42965034645`). Menschliche
UI-Abnahme offen. Nächste Editor-Ergänzung: Historieneinträge
benennen und gezielt anspringen.

**D03 – aktuelle Editor-Ergänzung (PR #163, CI-Abnahme bestanden):**
Die letzte rückgängig gemachte Sprite-Sheet-Folgenänderung kann
per Redo wiederhergestellt werden. Eine neue Bearbeitung löscht den
Redo-Eintrag, Undo nach Redo bleibt möglich; Sheet-, Raster- und
Auswahlwechsel sind durch den kontextgebundenen Editor-State
abgesichert. Keine Änderung am Projektmodell oder nativen
COST-Export. Core-/Chromium-CI je zweimal grün (Browser-Run
`42963555662` mit Undo/Redo/Undo, erneuter Bearbeitung,
Import und JSON-Export); stock-ScummVM-Regression grün
(Run `42963555655`, Merge `0744476c`). D03 bleibt
Teilfähigkeit; menschliche UI-Abnahme und vollständiger
Lippensync bleiben offen.

**D03 – aktuelle Editor-Ergänzung (PR #162, CI-Abnahme bestanden):**
Die letzte Bearbeitung der freien Dialog-Sprite-Sheet-Abspielfolge
lässt sich im Editor per Undo zurücknehmen. Die Rücknahme verwendet
kontextgebundenen Editor-State und verändert keine schon importierten
nativen COST-Frames. Ein zweites Undo ohne neue Änderung und ein
veralteter Raster-/Auswahlkontext werden abgewiesen. Core-/Chromium-CI
zweimal grün (Browser-Run `42962623007` mit Undo, erneuter
Bearbeitung, neun nativen Importframes und JSON-Export); stock-
ScummVM-Regression grün (Run `42962623016`, Merge `f9c78dd5`).
D03 bleibt eine Teilfähigkeit; menschliche UI-Abnahme und
vollständiger Lippensync bleiben offen.

**D03 – aktuelle Editor-Ergänzung (PR #161, CI-Abnahme bestanden):**
Ein markierter Sprite-Sheet-Bildblock kann mit beliebiger positiver
Anzahl zusätzlicher Kopien an der gewünschten Position in die
Abspielfolge übernommen werden. Die bestehende validierte Folge
liefert die Bildleiste und den nativen COST-Frame-Stapel; die
Batch-Funktion schützt das temporäre PNG-Editor-Staging mit einem
expliziten Limit von 2048 Abspielbildern (keine SCUMM-v6-Grenze).
Core-/Chromium-CI je zweimal grün, Chromium-Pixel-/Neun-Frame-
Import-/Export-Nachweis (Run `42961680499`) und stock-ScummVM-
Regression (Run `42961680844`, Merge `0ff8a565`) bestanden.
D03 bleibt eine Teilfähigkeit; menschliche UI-Abnahme und
vollständiger Lippensync bleiben offen.

**D03 – aktuelle Editor-Ergänzung (PR #160, CI-Abnahme bestanden):**
Ein visuell gewählter Sprite-Sheet-Bildblock kann unter Erhalt seiner
internen Reihenfolge an eine beliebige Grenze der ursprünglichen
Abspielfolge versetzt werden. Ungültige Ziele werden abgelehnt, Ziele
innerhalb des Blocks verändern nichts; der bestehende native
COST-Import verwendet die neue Abspielreihenfolge. Core- und Chromium-
CI je zweimal grün (Browser-Run `42960294415`); stock-ScummVM-
Regression im zweiten Versuch grün (Run `42960294253`, Attempt 2,
Merge `6c5d979e`). Im ersten nativen Versuch war eine unveränderte
Richtungs-Sprechprobe durch nicht reproduzierbare Frame-Abtastung
fehlgeschlagen; dies bleibt als Teststabilitätsrisiko beobachtbar.
D03 bleibt eine Teilfähigkeit; menschliche UI-Abnahme und
vollständiger Lippensync bleiben offen.

**D03 – aktuelle Editor-Ergänzung (PR #159, CI-Abnahme bestanden):**
Zusammenhängende Sprite-Sheet-Abspielbilder können im Dialogeditor
gemeinsam entfernt werden, sofern keine Quellzelle ihre letzte Kopie
verliert. Die Operation ist atomar und nutzt die bestehende validierte
Sequenz für den nativen COST-Import. Core- und Chromium-CI zweimal
grün; Chromium belegt Button, Restpixel, fünf native Importframes und
JSON-Export (Run `42959011637`), stock-ScummVM-Regression grün
(Run `42959011475`, Merge `d1e810fa`). D03 bleibt eine
Teilfähigkeit; menschliche UI-Abnahme und vollständiger Lippensync
bleiben offen.

**D03 – aktuelle Editor-Ergänzung (PR #158, CI-Abnahme bestanden):**
Ein zusammenhängender Bildblock der Sprite-Sheet-Abspielfolge kann an
jeder Position einschließlich vor dem ersten Bild und mitten im
Ausgangsblock kopiert werden. Das Studio validiert Auswahl und
Zielposition, erhält die Originalsequenz und exportiert die verlängerte
Folge über den bestehenden nativen COST-Pfad. 334 lokale Tests laut
PR, Chromium-Pixel-/Import-/Export-Nachweis (Run `42958026815`) und
stock-ScummVM-Regression (Run `42958026806`, Merge `fea8d462`)
bestanden. D03 bleibt eine Teilfähigkeit; menschliche UI-Abnahme und
vollständiger Lippensync bleiben offen.

**D03 – aktuelle Editor-Ergänzung (PR #156, CI-Abnahme bestanden):**
Ein zusammenhängender Abschnitt der visuellen Sprite-Sheet-Folge lässt
sich über Startbild und Blockende markieren und gemeinsam nach vorne
oder hinten verschieben. Die interne Abspielreihenfolge bleibt erhalten;
die native COST-Sequenz nutzt dieselbe validierte Zellfolge. 334 lokale
Tests, Chromium-Blockauswahl-/Pixel-/Import-/Export-Nachweis (Run
`42956671612`) und stock-ScummVM-Regression (Run `42956671615`,
Merge `18fa208`) bestanden. D03 bleibt eine Teilfähigkeit;
menschliche UI-Abnahme und vollständiger Lippensync bleiben offen.

**D03 – aktuelle Editor-Ergänzung (PR #154, CI-Abnahme bestanden):**
Abspielbilder einer frei zusammengestellten Dialog-Sprite-Sheet-Folge
lassen sich direkt aus der visuellen Leiste einzeln vor- oder
zurücksetzen. Die Aktion erhält Zellanzahlen und native Frame-Zuordnung;
ungültige Positionen werden abgelehnt. 334 lokale Tests,
Chromium-Verschieben-/Pixel-/Import-/Export-Nachweis (Run `42955411892`)
und stock-ScummVM-Regression (Run `42955412129`, Merge `eb28062`)
bestanden. D03 bleibt eine Teilfähigkeit; menschliche UI-Abnahme und
vollständiger Lippensync bleiben offen.

**D03 – aktuelle Editor-Ergänzung (PR #152, CI-Abnahme bestanden):**
Eine anklickbare Bildleiste bildet die exakte Sequenz der nativen
Dialog-Sprite-Sheet-Frames ab, einschließlich wiederholter Zellen.
Der Bildklick wählt die Abspielposition für die bestehenden Aktionen;
bei null ausgewählten Zellen bleibt die Leiste leer. 334 lokale Tests,
Chromium-Pixel-/Positions-/Import-/Export-Nachweis (Run `42954277816`)
und stock-ScummVM-Regression (Run `42954277828`, Merge `169e21a`)
bestanden. D03 bleibt eine Teilfähigkeit; menschliche UI-Abnahme und
vollständiger Lippensync bleiben offen.

**D03 – aktuelle Editor-Ergänzung (PR #150, CI-Abnahme bestanden):**
Die frei konfigurierbare Sprite-Sheet-Sequenz lässt sich über eine
Quellzellen- und Positionsauswahl einfügen, bearbeiten und zurücksetzen.
Die letzte Kopie jeder eingeschlossenen Zelle ist geschützt; GIF und
nativer COST-Import verwenden die gleiche validierte Reihenfolge.
334 lokale Tests sowie Chromium-UI-/Import-/Export-Nachweis (Run
`42952683261`) und stock-ScummVM-Regression (Run `42952683322`,
Merge `eb82f1b`) bestanden. D03 bleibt eine Teilfähigkeit;
menschliche UI-Abnahme und vollständiger Lippensync bleiben offen.

**D03 – aktuelle Editor-Ergänzung (PR #148, CI-Abnahme bestanden):**
Eine frei angegebene Sequenz aus PNG-Sprite-Sheet-Zellnummern erlaubt
wiederholte Frames an beliebigen Abspielpositionen. Die gleiche
validierte Zellfolge steuert Editor-GIF und native COST-Frame-IDs;
Editoraktionen schreiben weiterhin nicht selbst ins Projektmodell.
334 lokale Tests, realer Chromium-Korrektur-/Pixel-/Import-/JSON-Export-
Nachweis (Run `42951315398`) und vollständige stock-ScummVM-
Regression (Run `42951315529`, Merge `36cb68a`) bestanden.
D03 bleibt eine Teilfähigkeit; menschliche UI-Abnahme und
vollständiger Lippensync bleiben offen.

**D03 – aktuelle Editor-Ergänzung (PR #146, CI-Abnahme bestanden):**
Ausgewählte PNG-Sprite-Sheet-Zellen können mehrfach direkt hintereinander
in die vorbereitete native Dialoganimation übernommen werden. Jede
Kopie erhält eine eigene stabile Frame-ID, und die GIF-Vorschau
entspricht der erweiterten Abspielzeit. 334 lokale Tests, echter
Chromium-Wiederholungs-/GIF-/Import-/JSON-Export-Nachweis (Run
`42949528331`) sowie vollständige stock-ScummVM-Regression (Run
`42949528349`, Merge `496814a`) bestanden. D03 bleibt eine
Teilfähigkeit; menschliche UI-Abnahme und vollständiger Lippensync
bleiben offen.

**D03 – aktuelle Editor-Ergänzung (PR #144, CI-Abnahme bestanden):**
Die bereits gewählte PNG-Sprite-Sheet-Abspielreihenfolge lässt sich vor
der nativen COST-Übernahme als Editor-GIF mit einstellbarer Framezeit
und unveränderten PNG-Zellpixeln abspielen. Die Vorschau hat keine
Auswirkung auf das Projektmodell oder native ScummVM-Timing. 334 lokale
Tests, Chromium-Pixel-/Timing-/Import-/JSON-Export-Nachweis (Run
`42948204777`) und vollständige stock-ScummVM-Regression (Run
`42948204871`, Merge `648b856`) bestanden. D03 bleibt eine
Teilfähigkeit; menschliche UI-Abnahme und vollständiger Lippensync
bleiben offen.

**D03 – aktuelle Editor-Ergänzung (PR #142, CI-Abnahme bestanden):**
Die Abspielreihenfolge der ausgewählten Sprite-Sheet-Zellen lässt sich
in der Schnittvorschau verändern und vor dem nativen COST-Import
kontrollieren. Ausgeschlossene Zellen bleiben wiederaufnehmbar;
der native Frame-Stapel folgt der gewählten Reihenfolge. 334 lokale
Tests, realer Chromium-Import-/JSON-Export-Nachweis (Run
`42946980608`) und vollständige stock-ScummVM-Regression (Run
`42946980481`, Merge `8409083`) bestanden. D03 bleibt eine
Teilfähigkeit; menschliche UI-Abnahme und vollständiger Lippensync
bleiben offen.

**D03 – aktuelle Editor-Ergänzung (PR #140, CI-Abnahme bestanden):**
Einzelne Zellen eines PNG-Sprite-Sheets können in der Schnittvorschau
vorbereitet, ausgeschlossen und wieder aufgenommen werden; nur die
ausgewählten Rasterzellen gelangen in den nativen COST-Stapelimport.
Die bestehende atomare Importvorprüfung bleibt maßgeblich. 334 lokale
Tests, Chromium-Auswahl-/Import-/JSON-Export-Nachweis (Run
`42944948283`) und vollständige stock-ScummVM-Regression (Run
`42944948354`, Merge `61d4484`) bestanden. D03 bleibt eine
Teilfähigkeit; menschliche UI-Abnahme und vollständiger Lippensync
bleiben offen.

**D03 – aktuelle Editor-Ergänzung (PR #138, CI-Abnahme bestanden):**
Die Sprite-Sheet-Raster-/Schnittvorschau zeigt vor dem Hinzufügen
die exakten Bildzellen und eingezeichneten Grenzen. Sie verwendet
dasselbe Raster wie die später nativ importierten COST-Frames;
fehlerhafte Parameter werden ohne Projektänderung angezeigt.
334 lokale Tests, Chromium-Vorschau-/Pixel-/Import-/JSON-Export-
Nachweis (Run `42943608437`) und vollständige stock-ScummVM-
Regression (Run `42943608322`, Merge `5f3fc04`) bestanden.
D03 bleibt eine Teilfähigkeit; menschliche UI-Abnahme und
vollständiger Lippensync bleiben offen.

**D03 – aktuelle Editor-Ergänzung (PR #136, CI-Abnahme bestanden):**
Für den vorbereiteten Sprite-Sheet-Import können horizontale und
vertikale Außenränder und Zellabstände unabhängig festgelegt werden;
Frame-Ausschnitte sind ohne Skalierung und Randpixel im bestehenden
nativen COST-Pfad nutzbar. 334 lokale Tests, realer Chromium-Pixel-/
Import-/JSON-Export-Nachweis (Run `42942425274`) und vollständige
stock-ScummVM-Regression (Run `42942425281`, Merge `396b9e8`)
bestanden. D03 bleibt eine Teilfähigkeit; menschliche UI-Abnahme und
vollständiger Lippensync bleiben offen.

**D03 – aktuelle Editor-Ergänzung (PR #134, CI-Abnahme bestanden):**
Ein PNG-Sprite-Sheet mit frei angegebenem Spalten-/Zeilenraster lässt
sich im NPC-Dialogeditor in separate native Animationsframes zerlegen,
die zeilenweise an eine bestehende Importauswahl angehängt werden.
Der etablierte PNG-zu-COST-Pfad und die atomare Vorprüfung bleiben
unverändert. 334 lokale Tests, Chromium-Pixel-/Import-/JSON-Export-
Nachweis (Run `42940798599`) und vollständige stock-ScummVM-
Regression im unveränderten zweiten Lauf (Run `42940798619`,
Merge `7972b25`) bestanden. D03 bleibt
eine Teilfähigkeit, menschliche UI-Abnahme und vollständiger Lippensync
offen.

**D03 – aktuelle Editor-Ergänzung (PR #132, CI-Abnahme bestanden):**
Alle Konflikte der nativen Frame-IDs im vorbereiteten Dialog-PNG-Stapel
lassen sich jetzt in einem Schritt auflösen; bereits freie IDs,
Auswahlreihenfolge und ausgeschlossene Uploads bleiben erhalten. Die
atomare COST-Importgrenze und der exportierte SCUMM-v6-Pfad sind
unverändert. 334 lokale Tests, echter Chromium-Bedien-/JSON-Exportpfad
(Run `42939456742`) und vollständige stock-ScummVM-Regression
(Run `42939456814`, Merge `c3ee855`) bestanden. D03 bleibt eine
Teilfähigkeit; menschliche UI-Abnahme und vollständiger Lippensync
bleiben offen.

**D03 – aktuelle Editor-Ergänzung (PR #130, CI-Abnahme bestanden):**
Für vorbereitete Dialog-PNGs können freie native Frame-IDs jetzt
direkt vergeben werden. Der Vorschlag berücksichtigt bestehende
Costume-Frames und andere eingeschlossene PNGs; der Import bleibt
atomar und die native COST-Abbildung unverändert. 334 lokale Tests,
Chromium mit zweifacher Konfliktauflösung und erneutem JSON-Export
(Run `42938168138`), stock ScummVM mit vollständiger Regression
(Run `42938168094`, Merge `854ca84`) bestanden. D03 bleibt eine
Teilfähigkeit; menschliche UI-Abnahme und vollständiger Lippensync
bleiben offen.

**D03 – aktuelle Editor-Ergänzung (PR #128, CI-Abnahme bestanden):**
Vorbereitete Dialog-PNGs können jetzt ohne externe Dateiumbenennung
eine selbst gewählte native Frame-ID erhalten. Diese bleibt beim
Umordnen und Ausschließen stabil und wird für Vorprüfung und nativen
COST-Import genutzt; doppelte IDs blockieren den atomaren Import.
334 lokale Tests, Chromium-Bedienung mit Pixelvorschau/JSON-Export
(Run `42936784836`, unveränderter zweiter Lauf) und vollständige
stock-ScummVM-Regression (Run `42936784961`, Merge `d96954d`)
bestanden. D03 bleibt ausdrücklich eine Teilfähigkeit; menschliche
UI-Abnahme und vollständiger Lippensync bleiben offen.

**D03 – aktuelle Editor-Ergänzung (PR #126, CI-Abnahme bestanden):**
Die vorbereitete native 1..N-Dialog-PNG-Folge unterstützt jetzt den
gezielten Austausch eines ausgewählten Bilds per Einzelupload, ohne
Sortierung, Ausschlüsse oder andere Uploads zu verlieren. Unit-Tests
prüfen den direkten Pfad bis zum nativen Stapelimport; Chromium
bestätigt Austausch, Pixelvorschau und JSON-Export (Run `42934763618`),
stock ScummVM die unveränderte Dialog-/Rezept-Regression im zweiten
Lauf (Run `42934763594`, Merge `eca2568`). Die D03-Teilstatus und
die offenen menschlichen UI-/vollständigen Lippensync-Abnahmen bleiben
unverändert.

</details>
