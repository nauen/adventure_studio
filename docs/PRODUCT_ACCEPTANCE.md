# Adventure Studio: messbare Pflichtabnahmen

**Erste Messbasis.** Diese Liste konkretisiert die fünf [Produktphasen](roadmap.md).
Sie liefert einen Zwischenstand je Phase, noch keinen Gesamtprozentsatz.
Der vollständige [ScummC-v6-Umfang](scumm-v6-reference/SCUMMC_COVERAGE.md)
bleibt auf Ebene der Grundfunktionen verpflichtend. Noch nicht zugeordnete
Grundfunktionen bleiben offen; weitere Varianten sind keine Pflichtnachweise.
Der [Abgleich](scumm-v6-reference/SCUMMC_ABGLEICH.md)
liefert die getrennten Zahlen für technische Nachweise.

- **Offen:** der vollständige Ablauf ist nicht nachgewiesen. Vorhandene
  Teile gelten deshalb nicht als fehlend.
- **Umgesetzt:** der vollständige Ablauf ist im regulären Studio auf
  `main` nutzbar; PR oder Commit belegen die Umsetzung.
- **Abgenommen:** zusätzlich belegt GitHub Actions die angegebene Prüfung.
  Automatisches Zählen ersetzt nicht die Prüfung des tatsächlichen Ergebnisses.

## Pflichtabnahmen

| ID | Autorenaufgabe | Abnahme | Stand | Nachweis oder Rest |
| --- | --- | --- | --- | --- |
| 1-LH | Leuchtturm durchspielen | Regulärer Export, Rätsel, Rückweg und Speichern/Laden | Abgenommen | [Leuchtturm-Abnahme](https://github.com/nauen/adventure_studio/actions/runs/46968475873) |
| 1-PF | Professor auf mehreren Wegen lösen | Regulärer Export, zwei Wege und beide Enden | Abgenommen | [Professor-Abnahme](https://github.com/nauen/adventure_studio/actions/runs/46968475873) |
| 1-ST | Station 7 bis zum Ende spielen | Regulärer Export, Alarm, Zeitfenster und Ende | Abgenommen | [Station-Abnahme](https://github.com/nauen/adventure_studio/actions/runs/46970766153) |
| 2-PF | Professor um Dialog und Laborweg erweitern | Im Studio speichern, erneut öffnen und alle drei Wege nativ prüfen | Abgenommen | [Neuer Weg](https://github.com/nauen/adventure_studio/actions/runs/47086010195), [bestehende Enden](https://github.com/nauen/adventure_studio/actions/runs/47087311962) |
| 2-LH | Raum und Rätselweg im Leuchtturm visuell ändern | Grafik, Hotspot, Laufbereich und Übergang speichern, erneut öffnen und nativ prüfen | Abgenommen | [Browser und Laufzeit](https://github.com/nauen/adventure_studio/actions/runs/47120175207) |
| 2-EDIT | Interaktionen zuverlässig bearbeiten | Richtige Variante und Aktion bleiben beim Bearbeiten, Speichern und Wiederöffnen erhalten | Abgenommen | [Chrome: zwei Varianten anlegen, bearbeiten, speichern und erneut öffnen](https://github.com/nauen/adventure_studio/actions/runs/47357244950/job/145124947404) |
| 2-V6 | Vollständigen ScummC-v6-Umfang im regulären Studio nutzen | Implementierung und repräsentativer Grundtest pro Autorenfunktion einschließlich dokumentierter Zielgrenzen | Abgenommen | Reguläre Studio-Exporte und unverändertes ScummVM: [Professor](https://github.com/nauen/adventure_studio/actions/runs/50186212960/job/154771493502), [Station 7](https://github.com/nauen/adventure_studio/actions/runs/50191110161/job/154788392039), [Leuchtturm](https://github.com/nauen/adventure_studio/actions/runs/50192637967/job/154793631599). [Checkliste für den Abschluss](#2v6-checkliste-für-den-abschluss), [V6-Abgleich](scumm-v6-reference/SCUMMC_ABGLEICH.md); Teilnachweise: [Raumumgebung](acceptance/V6_ROOM_ENVIRONMENT_PLAN.md), [bearbeitbare Kostümkopie](acceptance/V6_EDITABLE_COSTUME_RECOVERY_PLAN.md#direkt-aus-dem-spielpaket) und [Objektbildfolge](acceptance/V6_OBJECT_GRAPHICS_PACKAGE.md#vollständige-raum-bildfolge-direkt-übernehmen) aus dem Spielpaket; [Hintergrundabläufe kombinieren und lokale Werte übergeben](acceptance/V6_WAIT_ROOM_CUE.md#hintergrundabläufe-kombinieren-und-eingaben-übergeben); [Rätsel auf Inventarposition prüfen](acceptance/V6_INVENTORY_COUNT_PLAN.md#den-gegenstand-an-einer-bestimmten-inventarposition-prüfen); [Figurenbewegung und Position im laufenden Ablauf](acceptance/V6_LIVE_ACTOR_DECISIONS.md); [Ersatzreaktion bei nicht passender Zustandsvariante](acceptance/V6_ACTION_FALLBACK_BY_VERB_PLAN.md#ersatzreaktion-wenn-keine-zustandsvariante-passt); [sofortige und wartende Ablaufergebnisse](acceptance/V6_CUE_RESULTS_PLAN.md), auch [direkt aus einer Objektaktion mit Escape](acceptance/V6_CUE_RESULTS_PLAN.md#mit-escape-dasselbe-ergebnis-erreichen) und [nach Laden laufender Aufrufe](acceptance/V6_CUE_RESULTS_PLAN.md#zwei-wartende-aufrufe-nach-einem-spielstand-fortsetzen). |
| 3-ST | Evakuierung in Station 7 visuell inszenieren | Kamera, Figur, Ton und Wartepunkte in der Timeline ändern; Normalweg und Escape erreichen dasselbe notwendige Ende | Abgenommen | [Chrome und unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/50191114197/job/154788406340), [Browser-Exporte und Laufzeitbelege](https://github.com/nauen/adventure_studio/actions/runs/50191114197/artifacts/17180372401). |
| 4-KI | KI-Vorschlag prüfen und gezielt übernehmen | Validierte, nachvollziehbare Änderungen an Logik und Ressourcen bearbeiten, annehmen oder ablehnen | Abgenommen | [Reguläres Studio: Vorher/Nachher prüfen, Feldwert ändern, nur die geprüfte Auswahl übernehmen](https://github.com/nauen/adventure_studio/actions/runs/50201621815/job/154824130181). Vorhandenen Inventargegenstand neu platzieren und Rätselbedingungen ändern; abgewählte Szenenänderung fehlt im Ergebnis. [Zusammenhängender KI-Entwurf mit Startszene und Spielziel](https://github.com/nauen/adventure_studio/actions/runs/53166089150/job/164637594177), neue Rätsel und Rückwege gemeinsam überprüft und gezielt übernommen; vorhandenes inszeniertes Ende geschützt. [Story-Bildauftrag](https://github.com/nauen/adventure_studio/actions/runs/53171044225/job/164653288674) und [geprüfte tatsächliche Raumressource](https://github.com/nauen/adventure_studio/actions/runs/53173400842/job/164660728170) mit Herkunfts-/Inhaltshash und ausdrücklicher Freigabe. [Sternzeichen – eigenständige Neuanlage mit geprüfter Auswahl/Feldkorrektur](https://github.com/nauen/adventure_studio/actions/runs/53180091682/job/164681886411) ohne Story-Vorlage, bisheriges Projekt unverändert. [Sternzeichen: Story-Erweiterung um zwei zusammenhängende neue Räume und tatsächlichen Actor](https://github.com/nauen/adventure_studio/actions/runs/53212282543/artifacts/18430462302). |
| 4-PLAY | Aus KI-unterstützter Arbeit ein spielbares Projekt machen | Übernommene Änderungen speichern, erneut öffnen, ohne Nacharbeit exportieren und spielen | Abgenommen | [Browser- und Spielbelege](https://github.com/nauen/adventure_studio/actions/runs/50201621815/artifacts/17184396580): Projekt speichern, auf 430 px öffnen, regulär exportieren und genau die verlinkten Dateien in unverändertem ScummVM durchspielen. [Funkwache, normale Originalbild-/Objektgestaltung, exakter Reexport](https://github.com/nauen/adventure_studio/actions/runs/53168182579/job/164644146925) und [gesamter Stock-ScummVM-Pfad](https://github.com/nauen/adventure_studio/actions/runs/53168182579/job/164645055259). [Funkarchiv-Ressource und native Rätselkette](https://github.com/nauen/adventure_studio/actions/runs/53175528421/job/164667420350). [Eigenständiges Sternzeichen: regulärer Studio-Export und lokaler Ton](https://github.com/nauen/adventure_studio/actions/runs/53186806613/job/164702833468), [genau dieses ZIP in unverändertem ScummVM vollständig gespielt](https://github.com/nauen/adventure_studio/actions/runs/53186806613/job/164703922596). [Benannte editierbare Originalfigur und Dialoggeste im normalen Studio](https://github.com/nauen/adventure_studio/actions/runs/53190284909/job/164714039508), [vier Originalgesten und vollständiger nativer Spielpfad](https://github.com/nauen/adventure_studio/actions/runs/53192450557/job/164720707471). [Story-Bildauftrag, unbearbeitetes Original-Inventar-PNG und gemalter Rätselzustand](https://github.com/nauen/adventure_studio/actions/runs/53194484535/job/164727500330), [Spiel bis zum Ende](https://github.com/nauen/adventure_studio/actions/runs/53194484535/job/164729149272). [Professor: sieben Regieblöcke, 30 lokale Stimmen, regulärer Export](https://github.com/nauen/adventure_studio/actions/runs/53208683996/job/164772411731), [alle drei Ermittlungswege und beide vollständigen Schlussbilder in unverändertem ScummVM](https://github.com/nauen/adventure_studio/actions/runs/53208683996). [Sternzeichen: komplettes Vier-Raum-Projekt, Regie/Ton, Save/Reopen und bytegleicher Export](https://github.com/nauen/adventure_studio/actions/runs/53227889041/job/164834094979), [genau derselbe Export vollständig in unverändertem ScummVM](https://github.com/nauen/adventure_studio/actions/runs/53229915923/job/164840736515). |
| 5-SETUP | Studio in sauberer Umgebung starten | Dokumentierter Start ohne Entwickler-Workarounds; vorhandenes Projekt öffnen und exportieren | Abgenommen | [Frisches Wheel unter Ubuntu, dokumentierter Compiler, normaler Browser-Export und unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/50203049169/job/154828790665); [Wheel](https://github.com/nauen/adventure_studio/actions/runs/50203049169/artifacts/17185268659) und [Belege](https://github.com/nauen/adventure_studio/actions/runs/50203049169/artifacts/17185982552). [Vier aktuelle Ubuntu-Starts und Apple Silicon](https://github.com/nauen/adventure_studio/actions/runs/53273398603). |
| 5-BUILD | Spiel reproduzierbar exportieren und verteilen | Dasselbe Projekt und Profil reproduzierbar exportieren; Paket unabhängig spielen und typische Fehler verständlich diagnostizieren | Abgenommen | [Zweiter sauberer Runner: unabhängige ZIP-Gleichheit, falschen Compilerpfad erkennen, kein Teil-ZIP, nach Korrektur neu exportieren und in Stock ScummVM spielen](https://github.com/nauen/adventure_studio/actions/runs/50206794888/job/154841146195); [Belege](https://github.com/nauen/adventure_studio/actions/runs/50206794888/artifacts/17187337496). [Aktuelle vier Projekte mit bytegleichen Desktop-/Handy-Exporten](https://github.com/nauen/adventure_studio/actions/runs/53273398603), [geprüfte Distribution](https://github.com/nauen/adventure_studio/actions/runs/53273398603/artifacts/18456965947). |
| 5-RELEASE | Gesamtprodukt freigeben | Alle fünf Phasen, Rückwärtskompatibilität und Pflichtspiele bestanden; keine Produktblocker | Abgenommen | [Leuchtturm](https://github.com/nauen/adventure_studio/actions/runs/50205706197/job/154837573591), [Professor](https://github.com/nauen/adventure_studio/actions/runs/50205706266/job/154837573015), [Station 7](https://github.com/nauen/adventure_studio/actions/runs/50206794888/job/154841146195); [Rückwärtskompatibilität und korrigierte Kern-Gates](https://github.com/nauen/adventure_studio/actions/runs/50210620865/job/154853924835). [Umfang der Freigabe](#release-abnahme). Historischer Gesamtstand #1092: [Leuchtturm](https://github.com/nauen/adventure_studio/actions/runs/53273398603/artifacts/18456137611), [Professor](https://github.com/nauen/adventure_studio/actions/runs/53273398603/artifacts/18456033522), [Station 7](https://github.com/nauen/adventure_studio/actions/runs/53273398603/artifacts/18455947727), [Sternzeichen](https://github.com/nauen/adventure_studio/actions/runs/53273398603/artifacts/18456895835). [Gemeinsamer Download](https://github.com/nauen/adventure_studio/actions/runs/53273398603/artifacts/18456965947); kreativer Gesamtvergleich und weiterer ungeführter Spieltest bleiben getrennt. #1093: konkrete Nutzerkorrekturen im Abschnitt unten; [gemeinsamer Download abgenommen](https://github.com/nauen/adventure_studio/actions/runs/53329152439/artifacts/18477843835). |


## Gestalterische Spielabnahme

Die technische Release-Matrix prüft Studio, Runtime und Distribution. Sie
prüft nicht, ob die technischen Referenzpakete als eigenständige Adventures
überzeugen. Der erste gestalterische Nachweis ist das **Leuchtturm-Kapitel**:
eigene Hintergründe, animierte eigene Hauptfigur (kein Demo-Costume), lesbare
Objekte statt Diagnosemarkern, Motiv und Dialog, ein zusammenhängendes Rätsel
und ein erreichbares Ende. Das reguläre Studio-Projekt und der unveränderte
Stock-ScummVM-Export müssen vorliegen. Die Wirkung wird am Spiel beurteilt.

Aktuelles Spiel und editierbares Studio-Projekt: siehe [Leuchtturm-Kapitel](../examples/lighthouse_chapter/README.md).

**Präsentationsnachweis (#1063):**
[Regulärer Studio-Roundtrip und Spielabnahme](https://github.com/nauen/adventure_studio/actions/runs/53066748230/job/164324497194).
Klassische Startbeschriftungen gemeinsam im Studio gesetzt, den tatsächlichen
Rettungsshot erneut authoriert, mobile Wiederöffnung und bytegleicher Export
bestanden. Native Schlüsselübergabe und Schlussreaktion zeigen keine
interne Antwortnummer bzw. Aktionszeile im Vollbild.
[Spiel und Projekt](https://github.com/nauen/adventure_studio/actions/runs/53066748230/artifacts/18372033283)
· [Spielbilder](https://github.com/nauen/adventure_studio/actions/runs/53066748230/artifacts/18372795669).
Das Kapitel bleibt der laufende gestalterische Maßstab; ein ungeführter
Erstdurchlauf und der künstlerische Vergleich sind nicht damit abgenommen.

**Rätsel-/Dialognachweis (#1064):**
[Regulärer Studio-Roundtrip und Spielabnahme](https://github.com/nauen/adventure_studio/actions/runs/53069042848/job/164331961714).
Hinweisentscheidung ohne vorzeitiges Inventargeschenk; Frage erscheint erneut,
dann gezielte Schlüsselantwort, sichtbare Übergabe und Inventarzugang.
Die tatsächliche Autorierung, mobile Wiederöffnung und der bytegleiche
Export sind belegt. Die vollständige Rettung bleibt in unverändertem ScummVM
spielbar. [Spiel und Projekt](https://github.com/nauen/adventure_studio/actions/runs/53069042848/artifacts/18374000394)
· [Spielbilder](https://github.com/nauen/adventure_studio/actions/runs/53069042848/artifacts/18373117291).
Ein ungeführter Ersttest bleibt ausstehend.

**Aktueller Spielwelt- und Rätselnachweis (#1065):**
[Regulärer Studio-Roundtrip und Spielabnahme](https://github.com/nauen/adventure_studio/actions/runs/53075552768/job/164352961500).
Neue Story-Objekte, vollständige geplante native Bildflächen und
Zustände, gemeinsame vorhandene Palettenfarben, Sichtbarkeit nach
Öffnen der Schublade, Aufnahme des Signalzettels und dessen erneutes
Lesen am Zielort. Die gesamte Rettung samt bisherigen negativen Gates
ist im unveränderten ScummVM bestanden; Desktop und mobile Wiederöffnung
exportieren bytegleich. [Spiel und Projekt](https://github.com/nauen/adventure_studio/actions/runs/53075552768/artifacts/18375667533)
· [Spielbilder](https://github.com/nauen/adventure_studio/actions/runs/53075552768/artifacts/18374709615).
Ungeführter Ersttest und künstlerischer Vergleich bleiben ausstehend.

**Visueller Professor-Nachweis (#1066):**
[Regulärer Studio-Roundtrip, Modellvergleich und bytegleicher Export](https://github.com/nauen/adventure_studio/actions/runs/53089094956/job/164396225677).
Vier Originalkulissen, animierte eigene Hauptfigur und fünf Nebenfiguren,
gemalte Gegenstände und native streifengenaue Objektflächen, lesbare
klassische Verben und direkte Dialogantworten. Die drei bestehenden
Ermittlungswege und zwei Entscheidungen bleiben in unverändertem
ScummVM spielbar, beide Enden zusätzlich aus demselben echten
Kontrollspielstand:
[Archiv](https://github.com/nauen/adventure_studio/actions/runs/53090429759/artifacts/18381927072),
[Foto](https://github.com/nauen/adventure_studio/actions/runs/53089094956/artifacts/18382211784),
[Notizbuch](https://github.com/nauen/adventure_studio/actions/runs/53089094956/artifacts/18381782767).
[Spiel und editierbares Studio-Projekt](https://github.com/nauen/adventure_studio/actions/runs/53089094956/artifacts/18381916190).
Dieser visuelle Zwischenstand ist durch #1067 für die gestaltete
Referenz überholt; der ungeführte Ersttest bleibt getrennt offen.

**Professor mit Geschichte, Sprache und Originalmusik (#1067):**
[Stimmen und Story im regulären Studio](https://github.com/nauen/adventure_studio/actions/runs/53095997033/artifacts/18385090161),
[vier Raumtracks und vollständiger Modellvergleich](https://github.com/nauen/adventure_studio/actions/runs/53097348979/job/164422229374),
[lesbare native Untertitel, Speichern, mobiles Wiederöffnen und
bytegleicher Export](https://github.com/nauen/adventure_studio/actions/runs/53099157363/job/164427974886).
20 tatsächliche Sprachaufnahmen in sechs Rollen; die 106 Zeichen
lange Laborantwort steht in drei vollständigen Zeilen. Unverändertes
ScummVM belegt alle drei Ermittlungswege, hörbare Aufnahmen aus den
Rollen und das Ende; beide Enden aus dem gleichen Kontrollspielstand
sowie die vier unterscheidbaren Originaltracks mit Büro-Weiterlauf
über die Clipdauer:
[Archiv samt PCM-Aufnahmen](https://github.com/nauen/adventure_studio/actions/runs/53100453474/artifacts/18385943817),
[Foto](https://github.com/nauen/adventure_studio/actions/runs/53100453474/artifacts/18385807567),
[Notizbuch](https://github.com/nauen/adventure_studio/actions/runs/53100453474/artifacts/18386371107).
[Aktuelles Spiel und editierbares Projekt](https://github.com/nauen/adventure_studio/actions/runs/53099157363/artifacts/18386040999).
Ungeführter Ersttest und künstlerischer Gesamtvergleich bleiben offen.

**Eigenständig gestalteter Sternzeichen-Mehrraumablauf (#1081):**
Vier eigene miteinander verbundene Räume; 28 Posen der neuen Nebenfigur,
mehrere über Räume verteilte Rätselschritte, tatsächlich gemalte Zustände,
ein Hinweisdialog ohne vorzeitige Belohnung, gezielte Gegenstandsübergabe
nach der Messung, sechs lokale Sprachzeilen, Originalmusik und wiederholter
Sturmton. Alle Ressourcen/Story-Änderungen wurden im normalen Studio
geprüft, gespeichert, erneut geöffnet und desktop/mobil bytegleich
exportiert. [Spiel und Projekt](https://github.com/nauen/adventure_studio/actions/runs/53227889041/artifacts/18437261624)
· [vollständige native Spielbelege](https://github.com/nauen/adventure_studio/actions/runs/53229915923/artifacts/18437438270).
Das belegt den zusammenhängenden Autorenweg und ein spielbares Kapitel,
nicht einen ungeführten Ersttest oder den künstlerischen Vergleich.

**Historische gemeinsame Qualifikation (#1082):** [Vier unabhängige saubere Installationen, normale unveränderte Projekt-Roundtrips, bytegleiche Desktop-/Mobil-/frühere Spiel-ZIPs und alle nativen Spielwege](https://github.com/nauen/adventure_studio/actions/runs/53231301875). [Gemeinsames geprüftes Archiv](https://github.com/nauen/adventure_studio/actions/runs/53231301875/artifacts/18438134887). Die [endliche Prüfung der acht normalen Autorenaufgaben](PROJECT_STATUS.md#endliche-prüfung-der-acht-normalen-autorenaufgaben) unterscheidet implementierte und tatsächlich getestete Grundabläufe; der kreative Gesamtvergleich und der ungeführte Ersttest bleiben eigenständig.

**Spielweite Gestaltung statt redundanter Raum-Einrichtung (#1083):** [Normale Studio-Autorenabnahme und vollständiger nativer Spieltest](https://github.com/nauen/adventure_studio/actions/runs/53236865753): gemeinsame fünf Bedienleistenfarben einmal übernommen, vier identische reine Raumfarbcues ersetzt, drei echte Vorwärtspassagen mit Namen und Beschreibungen unabhängig von ihrem Rätselerfolg bearbeitet; übrige Bilder, Figuren, Rätsel und Töne erhalten. Native Aktionszeile „Nutze Kurbel mit Kuppeltuer“ sowie Rückwege lesbar. [Aktuelles Sternzeichen-Spiel und Studio-Projekt](https://github.com/nauen/adventure_studio/actions/runs/53236865753/artifacts/18441216391) · [Spielbelege](https://github.com/nauen/adventure_studio/actions/runs/53236865753/artifacts/18440388775). Kein künstlerischer Gesamtvergleich.

**Direkter Bildauftrag und fünf Räume (#1084):** Drei originale Bildantworten im normalen Studio erzeugen lassen, bewusst prüfen und freigeben; tatsächlicher [Autorenlauf](https://github.com/nauen/adventure_studio/actions/runs/53239603510/artifacts/18442107438) nutzt den lokalen Anbieter-Prüfadapter ohne Live-API. Neu autorierte Meridiankammer, gemalter Schrank mit echter Treppe und tragbares Polaris-Okular. Korrektur des tatsächlichen COST-Palettenkonflikts beim zusätzlichen Inventarbild, danach [normaler Studio-Roundtrip und vollständiger nativer Spieltest](https://github.com/nauen/adventure_studio/actions/runs/53242422537): mit zwei Hinweisen ohne Okular kein Ende, sichtbare Aufnahme, Rückweg und vollständiges Kometenfinale. [Spiel und Projekt](https://github.com/nauen/adventure_studio/actions/runs/53242422537/artifacts/18443322193) · [Belege](https://github.com/nauen/adventure_studio/actions/runs/53242422537/artifacts/18442808638). Künstlerischer Gesamtvergleich und ungeführter Ersttest sind gesondert.

**Direkte Originalfiguren (#1085):** Aus einer Story-Rolle zwei ausdrücklich freigegebene Original-Bildaufträge mit exakt sichtbarer Laufreferenz und nicht automatisch angewandtem Ergebnis. [Tatsächlicher Figureneditor](https://github.com/nauen/adventure_studio/actions/runs/53245154448/artifacts/18445220114) mit 28 nativen Posen, Übernahme und unverändertem Projekt vor der Bestätigung; lokaler Anbieter-Prüfadapter, kein Live-Aufruf. [Vollständige Autoren- und native Abnahme](https://github.com/nauen/adventure_studio/actions/runs/53247238757) mit Ruths Laufinszenierung, Dialogbindung, fünf neuen lokal vertonten Zeilen, Hinweis ohne Geschenk und hörbarer sichtbarer Okularübergabe gegen Jonas' Korrekturblatt, erhaltener vollständiger Spielweg und bytegleicher Mobil-/Desktopexport. [Spiel und Studio](https://github.com/nauen/adventure_studio/actions/runs/53247238757/artifacts/18445671350) · [Belege](https://github.com/nauen/adventure_studio/actions/runs/53247238757/artifacts/18445706283). Künstlerischer Gesamtvergleich und ungeführter Ersttest sind gesondert.

**Original-WAV direkt im Studio (#1086):** [Reguläre Autoren- und vollständige native Abnahme](https://github.com/nauen/adventure_studio/actions/runs/53249344844) mit lokal vorbereiteter 15-Sekunden-VOC-Vorschau, explizitem Ersetzen einer vorhandenen Sound-ID, unveränderten übrigen Daten und bytegleichen Desktop-/Mobil-ZIPs. In unverändertem ScummVM ist der eigenständige Meridianton nach Ablauf des Quellclips nachgewiesen; auf dem Rückweg ist wieder der Archivton hörbar. Das vollständige Kometenfinale bleibt erhalten. [Spiel und Studio](https://github.com/nauen/adventure_studio/actions/runs/53249344844/artifacts/18446750882) · [Belege](https://github.com/nauen/adventure_studio/actions/runs/53249344844/artifacts/18445469441). Keine neue Variantenpflicht.

**Aktuelle gemeinsame Requalifikation (#1087):** [Vier unabhängige saubere Installationen, unveränderte Projekt-Roundtrips und vollständige native Spielwege](https://github.com/nauen/adventure_studio/actions/runs/53250912819). Alle vier exakten Projektdateien, Spiel-ZIPs und inneren nativen Dateien erhalten; aktuelles fünfraumiges Sternzeichen einschließlich Ruth und wiederkehrendem Meridianton. [Gemeinsamer Download mit aktuellem Studio und vier Originalspielen](https://github.com/nauen/adventure_studio/actions/runs/53250912819/artifacts/18446369015), [Installation und Einzelbelege](acceptance/CLEAN_WHEEL_START_PLAN.md). Die technische Pflichtabnahme bleibt 13/13; eigenständiger kreativer Vergleich und ungeführter Ersttest bleiben getrennt.

**Abgenommen: echte mehrkapitelige Handlung im normalen Studio (#1088).**
Ein bestehendes Inventar-Spielziel lässt sich unter Szenen mit einem neuen
Handlungskapitel, eigener Belohnung, Zugang und neuem Ziel gemeinsam prüfen
und übernehmen. Aus dem exakt akzeptierten fünf Räume umfassenden
Sternzeichen (#1086) entstand „Das Licht im Tal“: zwei neue originale Räume
(Funkzentrale und 640-Pixel-Maschinenraum), Sternplatte, sichtbar öffnende
Funkluke, sichtbare Sicherung und Funkgerät-Zustand. Der Kometenmoment
bleibt als erstes erreichtes Ziel bestehen, die Sternplatte öffnet erst
danach die Luke. Das Funkgerät verlangt zusätzlich die Sicherung aus dem
Maschinenraum. Bestehende Bilder, Figuren, Dialoge und Töne erhalten.
Die [früheren normalen Autoren-Checkpoints](https://github.com/nauen/adventure_studio/actions/runs/53253943311/artifacts/18446929558)
und [Originalraum-/Objektübernahmen](https://github.com/nauen/adventure_studio/actions/runs/53255378336/artifacts/18449331928)
wurden im [abschließenden Browser-/Native-Lauf](https://github.com/nauen/adventure_studio/actions/runs/53257685535)
auf `2e4319219d09a0f011c4de893253295af6f7be51` aus dem exakt geprüften
Speicherstand fortgeführt. Save/Reopen und Desktop-/Mobil-ZIP bytegleich,
unverändertes ScummVM durch beide Kapitel bis zur Rettungsbestätigung;
Sperre vor dem Kometen, Inventarübernahme, fehlende Sicherung, begehbares
Panorama, Raumklangwechsel und beide Erfolgszustände nachgewiesen.
[Spiel und editierbares Studio-Projekt](https://github.com/nauen/adventure_studio/actions/runs/53257685535/artifacts/18450350672)
· [Studio-/Spielbelege](https://github.com/nauen/adventure_studio/actions/runs/53257685535/artifacts/18450630649).
Projekt-SHA256 `a33e4f0c21124965223f843a01df779d5ab478ee1c4d19c2b4a22f78431c2ed4`;
Spiel-ZIP-SHA256 `961447699fb28df2b8368fa8b18b80d8dab5b4832a04d549d816a08ee59e8074`.
Die gemeinsame #1087-Distribution bleibt der Stand vor Kapitel 2.

**Abgenommen: Kapitelbelohnung und Rettung als ursprüngliche Regie im Studio (#1089).**
Der normale Interaktionseditor bietet „Story-Rätselbelohnung inszenieren“:
das tatsächliche Rätsel, Inventarvoraussetzungen und erhaltene Belohnung
werden angezeigt; eine neue Regie beginnt mit einer Sprechzeile oder die
vorhandene wird geöffnet, ohne die Story-Regel zu ersetzen. Die vorhandenen
Regieblock-, Originalbild- und Rollenstimmwerkzeuge wurden weiterverwendet.
In Sternzeichen aus dem exakt abgenommenen #1088-Projekt wurde der
Kometenfund mit einer gemalten Notsignal-Einstellung und Maras vertonter
Wegweisung, die Funkrettung mit Maras vertonter Reaktion und einer
Originaleinstellung der sicher ausgestiegenen Passagiere inszeniert.
[Normale Studio-/ScummVM-Abnahme](https://github.com/nauen/adventure_studio/actions/runs/53260473109)
auf `a6c385a54eceba6b9e1ba8f3c3566e1342092422`:
beide Vollbildeinstellungen in exakt der gespeicherten nativen Palette
(je 1,0 Bildübereinstimmung), beide tatsächlichen neuen lokalen Sprachaufnahmen,
unveränderte Rätselbedingungen, Belohnung, Räume, Figuren, Töne sowie
vollständiges zweites Kapitel bis zum Spielende. Projekt und Desktop-/Mobil-ZIPs
bytegleich; beide Artefakte und tatsächlich gespielte innere Dateien geprüft.
[Spiel und editierbares Studio-Projekt](https://github.com/nauen/adventure_studio/actions/runs/53260473109/artifacts/18450233541)
· [Studio-/Spielbelege](https://github.com/nauen/adventure_studio/actions/runs/53260473109/artifacts/18450996929).
Projekt-SHA256 `e9d2420ef91e0967c683fa1a89844ceb94c568055be320847ddb4cd60334c257`;
Spiel-ZIP-SHA256 `65a0dba09394c0332c83a627203e9f2a79bb45e3aab1285686b4e975837c58be`.
Keine behauptete unabhängige Erstabnahme, kein kostenpflichtiger Live-Aufruf.

**Historische gemeinsame Distribution mit Apple-Silicon-Start (#1090).**
[Ein gemeinsamer Download mit Studio, vier Originalspielen und editierbaren
Projekten](https://github.com/nauen/adventure_studio/actions/runs/53265316547/artifacts/18453260534).
Normaler Start aus dem entpackten Archiv mit `bash Start-Studio.sh` unter
Ubuntu 24.04 und macOS 15 Apple Silicon; Wheel und Start-/Compilerdateien
werden geprüft, lokal isoliert installiert und das verwaltete ABI-Profil
wiederverwendet. Kein fremdes Compilerprofil wird ersetzt. Gleiche
Wheel-/Compiler-/Quellfassung auf beiden Plattformen
(`027d81e496e762e071769ceb6662ad0b5f52305c`).
[Vier reguläre Linux-Installationen und vollständige Spielwege in
unverändertem ScummVM](https://github.com/nauen/adventure_studio/actions/runs/53263273795)
inklusive aktuellem Sternzeichen mit beiden Kapiteln, sieben Räumen, zwei
originalen Vollbildeinstellungen und Stimmen: alle Projektdateien,
Desktop-/Mobil-ZIPs und inneren nativen Dateien bytegleich mit den
akzeptierten Vorlagen. Mac startete dieselbe Distribution, alle drei
Compilerprogramme scc/sld/cost sind native ARM64-Programme. Die tatsächlichen
Desktop-/Mobil-ZIPs und Projektdateien stimmen exakt mit dem Linux-Spiel
überein. Nach einem Testimport-Fehler ohne Produktänderung wurden diese
geprüften Checkpoints erhalten: [gezielte Mac-Autorenbearbeitung und
gemeinsame Paketprüfung](https://github.com/nauen/adventure_studio/actions/runs/53265316547)
auf `bd1f7197e45dd082a70daefbea3ffb44671fe5bf` belegen echten geänderten
Rätseltitel, Speichern, mobiles Wiederöffnen, Export der gesonderten Kopie
und erneute Prüfung des bereits installierten Compilers.
[Mac-Belege](https://github.com/nauen/adventure_studio/actions/runs/53265316547/artifacts/18451479144)
· [Startanleitung](acceptance/CLEAN_WHEEL_START_PLAN.md).
Beide Distributionsmanifeste, alle acht tatsächlich gespielten
End-/Wegbelege, vier Projekt-/Spiel-/native Dateisätze und Mac-Kopie
unabhängig geprüft. Wheel-SHA256 `f3097289734b4d3d239236ea4f6daa75db839e62918113ad049656cbe12e0f58`;
Archiv-SHA256 `b9e82b26828fbfbffd9e5821584f126f89599efca3f0d4fc008ae6c90d30c5a8`.
Mac-Exportvergleich, kein Mac-ScummVM-Spieltest, kein universeller
oder Offline-Installer. Ungeführter Ersttest bleibt getrennt.

**Abgenommen: inszeniertes Spielende ohne Regieverlust weiterführen (#1091).**
Der normale Story-Kapitelanschluss erhält die bisherige lokale
Inventar-Schlussregie als geschützte Zwischenhandlung mit ursprünglicher
Use-Regel; nur das bisherige terminale Spielende wird an das neue Ziel
verlagert. Ein andersartiger Zielwechsel bleibt gesperrt, statt Regie zu
verwerfen. Aus dem exakt abgenommenen #1089/#1090-Projekt entstand
„Vaters Vermächtnis“: nach der hör- und sichtbaren Gondelrettung übergibt
das Funkpult den Archivschlüssel, damit der gemalte Archivgang hinter dem
Maschinenraum geöffnet und Vaters Sternbuch im originalen Morgenarchiv
gefunden werden kann. Acht Räume, drei Handlungskapitel, neue gemalte
Objektzustände, lokaler Raumton und zwei neue lokale Sprachaufnahmen.
[Normale Kapitel-, Raum-, Objekt-, Ton- und Regieautorierung](https://github.com/nauen/adventure_studio/actions/runs/53268194191/artifacts/18454211699)
bis zum gespeicherten Checkpoint `c523673e6f6e245fd367a49aa324a44a96c7dc74a5cf92bb2499872d3145c802`.
Nach einer sichtbaren Rücksetzung des Sprechtextfeldes bei der
Aussprachekorrektur zeigt das Speichern den tatsächlich übernommenen
Sprechtext an. [Abschließende Studio-/ScummVM-Abnahme](https://github.com/nauen/adventure_studio/actions/runs/53270951630)
auf `bb7f85a44b2b919ff7f1826f86ac146a8ae18e71`: genau diesen
Browser-Speicherstand weiterbearbeitet, beide Stimmen zugeordnet,
Desktop-/Mobilprojekt und ZIP bytegleich. In unverändertem ScummVM
sind alle drei Kapitel einschließlich beider früheren Kinoeinstellungen
(je 1,0 Bildübereinstimmung), alter und neuer Stimmen, gesperrtem
Archivgang vor Rettung, sichtbarer Belohnung, gemalter Türöffnung,
Morgenarchiv-Raumton, Rückweg und sichtbarem Sternbuch-Ende bestanden.
Beide Artefakte, beide Projekt-/ZIP-Fassungen und die tatsächlich
gespielten nativen Dateien einschließlich Sprachbank geprüft.
[Spiel und editierbares Studio-Projekt](https://github.com/nauen/adventure_studio/actions/runs/53270951630/artifacts/18454254043)
· [Studio-/Spielbelege](https://github.com/nauen/adventure_studio/actions/runs/53270951630/artifacts/18455371260).
Projekt-SHA256 `460db86983ef8e1190c851b0d8196658ecba3071e9aa404be76de5f221ca3d52`;
Spiel-ZIP-SHA256 `355c9febe4ce3c46e1ce844ed7bb45cb3c56738f840fe06475782375aa7ac00c`.
Die historische #1090-Distribution enthält den früheren zweikapiteligen
Stand; #1092 enthält diese aktuelle Fassung. Kein neuer Opcode-Umfang, kein ungeführter Ersttest behauptet.

**Historisch abgenommen: Gesamtpaket und Spieler-Save/Load (#1092).**
[Gemeinsamer Download mit Studio, Compiler-Setup, vier Originalspielen
und editierbaren Projekten](https://github.com/nauen/adventure_studio/actions/runs/53273398603/artifacts/18456965947).
[Alle sieben Jobs der aktuellen Distribution](https://github.com/nauen/adventure_studio/actions/runs/53273398603)
auf `2143c17671cdef0b78c3e2d6757748411492b08b` grün: Wheel,
vier unabhängige saubere Ubuntu-Starts mit tatsächlichem normalen
Projekt-/Desktop-/Mobil-Export, vollständige Spielpfade in unverändertem
ScummVM 2.8.0, Apple-Silicon-Start und echte separate Autorenkopie,
gemeinsame Verpackung. Alle vier Projektdateien, Spiel-ZIPs und inneren
nativen Dateien einschließlich Sprachbank entsprechen bytegleich den
akzeptierten Originalen und tatsächlich gespielten Dateien.
Auf Apple Silicon native ARM64-Compilerprogramme, identische ursprüngliche
Desktop-/Mobil-/Linux-Exporte und bearbeiteter Sternbuch-Rätseltitel
in gesonderter Kopie, erneut geöffnet und exportiert.
[Mac-Belege](https://github.com/nauen/adventure_studio/actions/runs/53273398603/artifacts/18455698820)
· [Mac-Bericht](https://github.com/nauen/adventure_studio/actions/runs/53273398603/artifacts/18456341537).
In Sternzeichen nach der hör- und sichtbaren Rettung über das echte
ScummVM-Menü gespeichert, Prozess vollständig beendet und neu gestartet,
Slot 1 geladen: gelöster Funkzustand und acht Inventargegenstände erhalten,
Archivschlüssel erneut angesehen, vollständiger sichtbarer Hinweis in
drei Zeilen innerhalb des Bildes, Archivgang geöffnet, Morgenarchiv,
Rückweg, Sternbuch-Ende und Stimme erreicht. Tatsächlicher Spielstand
`8fab2974007fa935861403ad75879fd828fde53b41fc81fa9faac5318f640959`
und [Spielbelege](https://github.com/nauen/adventure_studio/actions/runs/53273398603/artifacts/18456481741) unabhängig geprüft.
Beide Manifeste, alle acht tatsächlichen End-/Wegbelege, vier genaue
Dateisätze, Mac-Kopie und nativer Spielstand verifiziert.
Wheel-SHA256 `641e27858c3318d27ef3bf522e519d873002ade93f6ee84bf41ca4206def4b85`;
Archiv-SHA256 `5095f16bfe6cb8a7c7244f83826ab9a401d88c05aa7ebf5860ce56728abf0857`.
[Installation und Einzelbelege](acceptance/CLEAN_WHEEL_START_PLAN.md).
Mac-Exportvergleich, kein Mac-ScummVM-Spieltest, kein universeller
oder Offline-Installer. Kein neu implementierter Opcode und kein
ungeführter kreativer Ersttest behauptet.

**Spielerfeedback (#1093): alle vier korrigierten Spiele abgenommen.** Ausgangspunkt waren konkrete
Beobachtungen des Nutzers an der gemeinsamen #1092-Distribution.
Station 7: [Autoren- und Spielbelege](https://github.com/nauen/adventure_studio/actions/runs/53316296562/artifacts/18473288391),
tatsächlich sichtbare gemalte Treppen, verbundene Laufwege, Raummaßstab,
gesprochener Kühlschritt und vollständige Normal-/Escape-Evakuierung auf
demselben nativen Kontrollspielstand. Sternzeichen:
[Autoren- und Spielbelege](https://github.com/nauen/adventure_studio/actions/runs/53316295800/artifacts/18473269921),
acht gemeinsame Anlaufpunkte, perspektivische Figuren, drei gemalte
Animationsbereiche, 45 zusätzliche deutsche Sprechzeilen, korrigierte
Kurbel-/Sicherungslogik, alle drei Kapitel und tatsächlicher Save/Neustart
mit verbrauchter Sicherung und den sieben erhaltenen übrigen Gegenständen.
Professor: [Autoren- und Spielbelege](https://github.com/nauen/adventure_studio/actions/runs/53309161940/artifacts/18471213454),
vier neue Originalmusikstücke, fünf zusätzliche Stimmen, verständlicher
Laborzugang und alle drei Wege einschließlich beider unterschiedlichen
Enden. Leuchtturm:
[Autoren- und vollständige Spielbelege](https://github.com/nauen/adventure_studio/actions/runs/53323603694/artifacts/18476293443)
für beidseitige Brandung (740/938 tatsächlich geänderte Bildpixel),
freigestellte Inventarbilder und alle drei direkt ausgewählten Dialogzeilen
bei verschobener Kamera (Ursprung 104), falsches Signal, Ton und vollständige
Rettung. [Projekt und Spiel](https://github.com/nauen/adventure_studio/actions/runs/53323603694/artifacts/18477100219).
Alle Korrekturen stammen aus regulären Studio-Bearbeitungen, nicht aus
nachträglicher Änderung der Exportdateien. **Abgenommen: gemeinsamer installierbarer #1093-Kandidat.**
[Distribution](https://github.com/nauen/adventure_studio/actions/runs/53329152439/artifacts/18477843835) mit unverändertem, auf Ubuntu installiert
qualifiziertem Wheel und vier bytegleichen Spiel-/Projekt-/Belegdateisätzen.
Normales Speichern, Wiederöffnen und Desktop-/Mobil-Export: [Leuchtturm](https://github.com/nauen/adventure_studio/actions/runs/53325612496/job/165144357739) · [Professor](https://github.com/nauen/adventure_studio/actions/runs/53325612496/job/165144357744) · [Station 7](https://github.com/nauen/adventure_studio/actions/runs/53325612496/job/165144357686) · [Sternzeichen](https://github.com/nauen/adventure_studio/actions/runs/53325612496/job/165144357712).
[Recovery](https://github.com/nauen/adventure_studio/actions/runs/53329152439) übernahm diese nachgewiesen bytegleichen Dateien, statt
unveränderte native Spielpfade zu wiederholen. Nur der Launcher wurde für
die private lokale Mac-Erreichbarkeit korrigiert, das Manifest und die
getrennte Launcher-Herkunft aktualisiert. Der tatsächliche Apple-Silicon-
Start, native ARM64-Compiler, erneutes Compilerprofil, bytegleicher
Sternzeichen-Desktop-/Mobil-Export und separate Autorenkopie sind
[im Mac-Nachweis](https://github.com/nauen/adventure_studio/actions/runs/53329152439/artifacts/18479155425) und [Bericht](https://github.com/nauen/adventure_studio/actions/runs/53329152439/artifacts/18478062464) belegt;
kein separater ScummVM-Mac-Spieltest. Wheel-SHA256 `c4a3ac71a5a54b3e5aa8aefc2f4e0dcaa479861e33bfbb113467083de12e9e81`, Wheel-Quellstand
`498e750cdfc357db155097675e3ece492a161465`; korrigierter Launcher
`302403704706aba3a05aa6a40143521a7ffc1fb0`, Launcher-SHA256
`cffbb7c574f51d2d533a016e5d63cc48ffa853f3c14e28510c2f4f48c736a29b`.
Downloadarchiv-SHA256 `1c9472af06caf9f074a591413a17603d46db6d7aae314e37cdc481ab1cc9c1cd`.
13/13 technische Pflichtabnahmen und acht normale Grundaufgaben bleiben
die bestehende Regressionsbasis, kein zusätzlicher Opcode-Scope und
keine Variantenmatrix.

**Historischer Textnachweis (LH-KAPITEL, #1051):** [Studio-Save/Reopen, bytegleicher Export
und unverändertes ScummVM bis zum Ende](https://github.com/nauen/adventure_studio/actions/runs/50831786757/job/156880599547).
[Damaliges Spiel mit Studio-Projekt](https://github.com/nauen/adventure_studio/actions/runs/50831786757/artifacts/17452031772) · [Belege aus dem laufenden Spiel](https://github.com/nauen/adventure_studio/actions/runs/50831786757/artifacts/17450649973).
Langer Fährenzettel, Aufheben und falsches Werkzeug zeigen ihren Text
innerhalb des Spielbilds; Dialogauswahl, Brandung und hörbare Stimmen
bleiben im selben Export erhalten.

**Station 7 – gestaltete Originalwelt und Evakuierung (#1068):**
[Reguläre Studio-Bild-/Figurenbearbeitung](https://github.com/nauen/adventure_studio/actions/runs/53108699943/artifacts/18389741745)
und [Freistellung des verdeckten Inventarobjekts, mobiles Wiederöffnen
und bytegleicher Export](https://github.com/nauen/adventure_studio/actions/runs/53113264152/job/164471725451).
Vier eigene Räume (einschließlich 640-Pixel-Panorama), 100 eigene
Lauf-/Sprech-/Signalposen und echte gemalte Objektzustände. Die native
[Reparatur-, Alarm-, Verdeckungs- und Inventarfolge](https://github.com/nauen/adventure_studio/actions/runs/53113264152/artifacts/18389979785)
erzeugte einen echten Kontrollspielstand. [Normal- und Escape-Finale](https://github.com/nauen/adventure_studio/actions/runs/53114727872/artifacts/18390524708)
aus exakt diesem Spielstand im unveränderten ScummVM: je 12-Sekunden-
Zeitfenster, Rückkehr und erneuter Versuch, realer Kamera-/Actor-Ablauf,
hörbares Signal und getrenntes MIDI, identische notwendige Endzustände
und sichtbarer Abschlusstext. [Spiel und editierbares Studio-Projekt](https://github.com/nauen/adventure_studio/actions/runs/53113264152/artifacts/18391023512).
Der visuelle Zwischenstand wurde durch #1069 abgelöst.

**Station 7 – Geschichte, Rollenstimmen und Originalmusik (#1069):**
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

**Autorenpaket – erste neue Gesprächsfigur aus leerem Studio-Projekt
(PR #1070, abgenommen).** Der normale Dialogeditor legt Figur,
Gespräch und erste Zeile zusammen an; der bestehende geprüfte Story-Pfad
verknüpft die Inventarbelohnung. Ohne vorbereitetes Story-Template entstand
„Die letzte Nachtwache“: zwei begehbare Räume, Mara und Fenna aus den
eigenen bereits abgenommenen Originalmedien, bemalte Hintergründe,
Schlüssel, Laufbereiche, Ankunftspunkt, durchgehender Originalton,
deutsche Nacht-Bedienleiste und lokal vertonte Sprechzeile.
[Leere Story und reguläre Dialoganlage](https://github.com/nauen/adventure_studio/actions/runs/53134143905/artifacts/18399466547),
[Originalmedien im Studio](https://github.com/nauen/adventure_studio/actions/runs/53137935393/artifacts/18401061791),
[Sprachbearbeitung und mobiler Export](https://github.com/nauen/adventure_studio/actions/runs/53138504365/artifacts/18401351771).
Beim Export ist die gebundene Nebenfigur automatisch Sprecher ihrer
NPC-Zeilen, wenn keine explizite Zeilenzuordnung vorliegt; Antworten der
Spielfigur und bestehende explizite Sprecher bleiben unverändert.

[Abschließende echte Studio-/Stock-ScummVM-Abnahme](https://github.com/nauen/adventure_studio/actions/runs/53142326221):
identisch gespeichertes Projekt erneut geöffnet, bytegleiche Desktop-
und Handy-Exporte; vor Gespräch gesperrtes Boot und kein Schlüssel,
Fenna direkt angeklickt, vollständig lesbarer zweizeiliger Untertitel
(671 erfasste Pixel), tatsächliche zugehörige Stimme, Schlüssel erst
nach Gespräch, Tür geöffnet und Kajüte erreicht. Gemalte Räume und
lesbare Nachtfarben sind im unveränderten ScummVM sichtbar; Original-
Raummusik läuft über die Quelldauer hinaus (Quellenübereinstimmung 1,0).
[Spiel mit editierbarem Studio-Projekt](https://github.com/nauen/adventure_studio/actions/runs/53142326221/artifacts/18403375683)
· [native Spielbilder und WAV-Belege](https://github.com/nauen/adventure_studio/actions/runs/53142326221/artifacts/18403051417).
Studio-SHA256 `865a8cdb8e0b055aca73324b2a6b17e7801854c69ed8a5fa335a3b039dfcf5cd`;
Spiel-ZIP `cc7b27e9f523b7be4e8ab86e55dc68fb1aafa3f59d86c5a6377c1ffe202c5de6`.
Dies ist die Abnahme des neuen normalen Autorenwegs, noch kein
vollständig gestaltetes längeres Adventure: Die bisherige Passage
beendet das Spiel schon beim Ankommen, das tatsächliche Logbuchziel
fehlte in diesem historischen Zwischenstand noch; siehe #1071. Kein unabhängiger ungeführter Ersttest behauptet.

**Autorenpaket – zusätzliches lokales Rätsel und neues Spielziel
(PR #1071, abgenommen).** Der normale Rätsel-Editor erstellt in einem
vorhandenen Raum ein benanntes Objekt mit eigenem Anschau- und Erfolgstext,
Inventarvoraussetzung und optional neuem Spielziel. Bereits authorierte
Hin- und Rückwege behalten ihre stabilen nativen Namen. Die zuvor echte
„Letzte Nachtwache“ wurde aus ihrem akzeptierten Studio-Projekt erweitert:
das Boot ist eine normale Passage; in der Kajüte die gemalte Truhe und
den Rückweg vorbereiten, den Schlüssel auf die Truhe anwenden. 
[19 gezielte Modell-/Exporttests](https://github.com/nauen/adventure_studio/actions/runs/53144259994/job/164568735632);
[reguläre Studio-Autorierung, Speicherung, mobiles Wiederöffnen und
bytegleicher Export](https://github.com/nauen/adventure_studio/actions/runs/53144259994/job/164568972493).
[Unverändertes ScummVM am exakt selben Export](https://github.com/nauen/adventure_studio/actions/runs/53146851094/job/164577036113):
Fennas Stimme, Schlüssel und vorher gesperrtes Boot erhalten; Kajüte
bleibt bis zur Lösung spielbar, Schloss-Hinweis zweizeilig (819 Pixel),
gemalte geöffnete Truhe samt sichtbarem Logbuch und Erfolgstext (676 Pixel),
anschließend reguläres Spielende. Originalgrafik und durchgehende Kai-Musik
(Quellenübereinstimmung 1,0) erhalten. Die gemalte Rückwegfläche ist gespeichert;
der Rückweg selbst ist in diesem Endlauf nicht durchgespielt.
[Spiel und editierbares Studio-Projekt](https://github.com/nauen/adventure_studio/actions/runs/53144259994/artifacts/18403233602)
· [Studio-Belege](https://github.com/nauen/adventure_studio/actions/runs/53144259994/artifacts/18403344855)
· [Spielbilder, Audio und Abschlussbericht](https://github.com/nauen/adventure_studio/actions/runs/53146851094/artifacts/18404003509).
Studio-SHA256 `716f097ed461fad8d29303816565998020b71bd21572363d236106acc4f6b172`;
Spiel-ZIP `565f8a271f49ffcd9a951be8f6fb6b0183ac6f6c5661764fbcac071779041077`.
Kein unabhängiger ungeführter Ersttest oder künstlerischer Gesamtvergleich behauptet.

**Autorenpaket – tragbare Rätselbelohnung und zusammenhängende
Rätselkette (#1072, abgenommen).** Der gewöhnliche Rätsel-Editor legt
einen Inventargegenstand als Belohnung nach Lösung des Quellrätsels an;
im Gegenstände-Editor bleibt seine Quelle sichtbar und änderbar.
Der Story-Solver behandelt die Belohnung nicht als frei aufnehmbaren
Gegenstand. Der native Export vergibt sie beim erfolgreichen Use
genau einmal. Unsichtbare Belohnungen sind im Raum nicht anklickbar,
auch wenn ihre Bildfläche über der Truhe liegt. Eine Änderung des
Spielziels verwendet die bereits authorierten Raumgrößen; bisherige
Bilder, Laufbereiche und Weg-IDs bleiben erhalten. Gespeicherte
abweichende Layoutbreiten werden explizit wiederhergestellt, ältere
unmarkierte Projekte behalten ihren bisherigen Ladeweg.

[20 gezielte Modell-/Exporttests](https://github.com/nauen/adventure_studio/actions/runs/53152907731/job/164595910290);
[eigene Logbuchgrafik und bemalte Karte im gewöhnlichen Studio](https://github.com/nauen/adventure_studio/actions/runs/53149938542/artifacts/18405797425).
[Abschließende Studio-Abnahme](https://github.com/nauen/adventure_studio/actions/runs/53152907731/job/164596191354):
exakt zuvor authoriertes Projekt wieder geöffnet, die Figur neben
statt über die Karte gestellt, gespeichert, auf 430 px wieder geöffnet
und bytegleich exportiert. [Stock-ScummVM-Endlauf](https://github.com/nauen/adventure_studio/actions/runs/53152907731/job/164597210132):
Fennas tatsächliche Stimme und Schlüssel, Bild/Musik erhalten; Logbuch
vor Öffnung nicht verfügbar, Schlüssel öffnet die sichtbare Truhe,
Logbuch im Inventar, echter Rückweg zum Kai und tatsächlicher Einsatz
an der gemalten Hafenkarte mit geändertem Bild und lesbarem
zweizeiligem Abschluss (812 Pixel); reguläres Spielende.
[Spiel und editierbares Studio-Projekt](https://github.com/nauen/adventure_studio/actions/runs/53152907731/artifacts/18407467150)
· [Spielbilder, Audio und Abschlussbericht](https://github.com/nauen/adventure_studio/actions/runs/53152907731/artifacts/18406952418).
Projekt-SHA256 `225e3199030344620634e8fe46d243a35c1ee16bb091756d93e3e1773812e1da`;
Spiel-ZIP `20975a3747cf7ea35fdfee3784dcba160d249cfb7ddc6682b699937f6ffd1ba1`.
Dies belegt die gekoppelte Autorenfunktion, nicht einen ungeführten
Ersttest oder den künstlerischen Gesamtvergleich.

**Autorenpaket – Story-Spielende im normalen Regieeditor (#1073, abgenommen).**
Der Autor übernimmt den lokalen Story-Abschluss als gewöhnliche Schlussregie;
Rätselvoraussetzung, geschützter EndGame und optionales Zurücksetzen bleiben
verbindlich. [Normales Studio und ScummVM](https://github.com/nauen/adventure_studio/actions/runs/53160337962)
belegen die aus dem gespeicherten Projekt authorierte Warnlichtfolge,
animierte Fenna, sichtbare Antwort der Fähre, zwei lokal erzeugte
Sprecherzeilen und das reguläre Ende nach derselben vollständigen
Rätselkette. [Aktuelles Autorenbeispiel und Nachweise](PROJECT_STATUS.md#die-letzte-nachtwache-autorenbeispiel).
Die bestehenden Pflichtabnahmen und die offene kreative Gesamtbewertung
bleiben unverändert.

## Release-Abnahme

- **Reguläre Pflichtspiele:** [Leuchtturm](https://github.com/nauen/adventure_studio/actions/runs/50205706197/job/154837573591), [Professor](https://github.com/nauen/adventure_studio/actions/runs/50205706266/job/154837573015) und
  [Station 7](https://github.com/nauen/adventure_studio/actions/runs/50206794888/job/154841146195) bestanden in unverändertem ScummVM. Die Browser-ZIPs
  wurden ohne manuelle Änderung der verlinkten Spieldaten verwendet.
- **Rückwärtskompatibilität:** Der [vollständige Core-Durchlauf](https://github.com/nauen/adventure_studio/actions/runs/50205706157/job/154837572840)
  fand zwei von einer fehlenden Gradio-Installation verursachte Testfehler.
  [Der Recheck mit den deklarierten Studio-Abhängigkeiten](https://github.com/nauen/adventure_studio/actions/runs/50210620865/job/154853924835) bestätigte
  beide Fälle, die Projekt-Persistenz, KI-Auswahl sowie den strikten
  Kontinuitäts- und Limitprüfer. Der vorhandene Entwurfs-Parser-Schutz wurde
  nur klassifiziert, nicht verändert. Seit der Spielqualifikation gab es
  keine Änderung an Editor-, Compiler- oder Exportverhalten.
- **Distribution:** [Qualifiziertes Python-Wheel](https://github.com/nauen/adventure_studio/actions/runs/50203049169/artifacts/17185268659) und separat
  [dokumentierte ScummC-Toolchain](acceptance/CLEAN_WHEEL_START_PLAN.md).
  Frische Ubuntu-Installation, unabhängige bytegleiche Exporte,
  Fehlerdiagnose und Spielprüfung sind belegt. Keine Veröffentlichung
  in einer Paket-Registry, kein zusätzlicher Installer oder aktueller
  plattformweiter Nachweis. [KI-Abnahme](https://github.com/nauen/adventure_studio/actions/runs/50201621815/job/154824130181) mit reproduzierbar
  importierter Anbieterantwort, kein kostenpflichtiger Live-Aufruf.

## Phase 4: Umfang des Nachweises

Der [durchgehende Lauf](https://github.com/nauen/adventure_studio/actions/runs/50201621815/job/154824130181) verwendet eine reproduzierbare Anbieterantwort
über den normalen JSON-Import; der Aufrufvertrag wird mit einem eingesetzten
Testanbieter geprüft. Ein kostenpflichtiger Live-Aufruf wurde nicht ausgeführt.
Der belegte Ressourcenfall ist ein bestehender Inventargegenstand mit geänderter
Platzierung, nicht die Erzeugung neuer Binärdateien. Übernahme, Projektdatei und
Spielpaket verwenden die regulären Studio-Wege.

## 2‑V6: Checkliste für den Abschluss

Die sieben Zeilen unten bilden die **feste Gliederung für die Abnahme von
2‑V6**. Sie sind keine sieben zusätzlichen Pflichtabnahmen und kein neuer
Funktionsumfang. Die ersten drei folgen der [Phase‑2-Priorität](roadmap.md).
Alle sieben Prüffelder sind auf Ebene der vereinbarten Grundfunktionen abgenommen. Die verlinkten Teilnachweise bleiben erhalten.

Die [Funktionstabelle](scumm-v6-reference/SCUMMC_ABGLEICH.md#funktionen-nach-autorenaufgabe)
zeigt die ScummC-Einträge unter genau diesen sieben Prüffeldern. Die
[CSV](scumm-v6-reference/scummc-studio-abgleich.csv) führt jede Funktion
einzeln mit **Implementiert**, **Grundfunktion getestet**, Studio-Zugang
und Beleg. Varianten stehen separat und zählen nicht als offene Grundfälle.

| ID | Durchgängiger Autorenablauf | Woran die Abnahme erkennbar ist | Repräsentative Nachweise und Abgrenzung |
| --- | --- | --- | --- |
| V6‑01 | **Spieloberfläche und Spielmenü:** Eine Spielaktion anlegen und ins Bedienkonzept einbinden. | Eigene und bestehende Aktionen, Spielmenü, Eingabe- und Anzeigezustände bearbeiten und wieder öffnen. Im exportierten Spiel führen sichtbare Klickflächen und die vereinbarten Eingabewege zur richtigen Aktion; verdeckte oder gesperrte Aktionen lösen nicht aus. | [Eigene Spielaktionen](acceptance/V6_CUSTOM_GAME_VERBS.md), [Spielmenü](acceptance/V6_PLAY_MENU_BASELINE_PLAN.md), [Aktionsplätze](acceptance/V6_MOVE_VISIBLE_ACTION_PLAN.md). |
| V6‑02 | **Figuren, Kamera und Szenen:** Eine Figur im Raum führen und eine kurze Szene steuern. | Figur, Kostüm, Bewegung, Interaktionspunkt, Kamera und Szenenverlauf im passenden Editor speichern und erneut öffnen. Das Spiel zeigt die gewollte Reihenfolge; wo Überspringen unterstützt wird, bleibt der notwendige Endzustand gleich. | [Figurenbewegung und Position](acceptance/V6_LIVE_ACTOR_DECISIONS.md), [Raum- und Objektziel](acceptance/V6_PLACE_ACTOR_AT_OBJECT.md). Der zusammenhängende Evakuierungsablauf ist separat **3-ST**. |
| V6‑03 | **Dialog, Text und Hinweise:** Ein Rätsel mit einer Figur, einer Raummeldung und einer notwendigen Bestätigung erklären. | Dialog, Hinweis und Bestätigung im normalen Studio ändern und wieder öffnen. Im Spiel werden sie im richtigen Kanal und zur richtigen Zeit gezeigt bzw. gesprochen. Sprache, Schrift und vorhandene Stimmen bleiben korrekt zugeordnet. | [Professor-Abnahme](https://github.com/nauen/adventure_studio/actions/runs/47086010195), [Raummeldung](acceptance/V6_ROOM_NOTICE_PLAN.md), [Bestätigung](acceptance/V6_MODAL_MESSAGE_PLAN.md). |
| V6‑04 | **Räume, Grafik und Laufwege:** Einen zusammenhängenden Raumweg mit veränderter Grafik und begehbaren Flächen bauen. | Grafiken, Masken, Objektzustände, Übergänge, Laufbereiche und Perspektive bleiben nach Wiederöffnen richtig verknüpft. Im Spiel funktionieren Weg, Rückweg und sichtbare Ebenen; importierbare Ressourcen sind wiederverwendbar. | [Leuchtturm-Raumworkflow](https://github.com/nauen/adventure_studio/actions/runs/47120175207), [Raumumgebung](acceptance/V6_ROOM_ENVIRONMENT_PLAN.md), [Objektbildfolge](acceptance/V6_OBJECT_GRAPHICS_PACKAGE.md). |
| V6‑05 | **Objekte, Inventar und Rätsellogik:** Ein mehrstufiges Rätsel mit Zustandsentscheidung und Rückweg authorieren. | Objektzustände, Inventaraktionen, Spielwerte und aufgerufene Abläufe werden gespeichert und wieder geöffnet. Richtiger und falscher Pfad sind im Spiel unterscheidbar; notwendige Zustände und Enden bleiben nach Laden erreichbar. | [Ersatzreaktion](acceptance/V6_ACTION_FALLBACK_BY_VERB_PLAN.md), [Inventarposition](acceptance/V6_INVENTORY_COUNT_PLAN.md), [Ablaufergebnisse](acceptance/V6_CUE_RESULTS_PLAN.md). |
| V6‑06 | **Ton und Musik:** Raumton, Musik und hörbare Rätselreaktionen kombinieren. | Ton- und Musikressourcen bleiben nach Wiederöffnen erhalten. Das native Spiel startet, ändert und beendet die vorgesehenen Töne im richtigen Moment; nicht betroffene Spuren oder Effekte bleiben erhalten. | [Adaptive Musik](acceptance/V6_ADAPTIVE_MUSIC_WORKFLOW_PLAN.md), [Musikverzweigung](acceptance/V6_MUSIC_BRANCH_HOOK_PLAN.md). |
| V6‑07 | **Import, Werkzeuge, Export und Diagnose:** native Quellen/Ressourcen im Studio verwenden, prüfen und als spielbare Ausgabe weitergeben. | Die im vereinbarten Zielprofil relevanten Formate, Konvertierungen, Inspektionsmöglichkeiten und ergebnisrelevanten Build-Optionen sind im normalen Studio nutzbar oder gleichwertig belegt. Verlinkte Spieldaten sind reproduzierbar und ohne Nacharbeit spielbar. | [Linker-Eingaben reproduzieren](acceptance/V6_LINK_BUNDLE_PLAN.md), [Werkzeugabgleich](scumm-v6-reference/SCUMMC_WERKZEUGE.md). Distribution und sauberer Installationsweg bleiben Phase 5. |

**Schlussregel (Nutzerentscheidung 17.12.2026).** Ausgangspunkt bleibt die
[festgelegte ScummC-Quellrevision](scumm-v6-reference/SCUMMC_COVERAGE.md#bestandsaufnahme-noch-keine-studio-abnahme).
Pro eigenständiger Grundfunktion genügt ein implementierter regulärer
Studio-Weg und ein repräsentativer Grundtest. Mehrere technische Einträge
dürfen denselben belegten Autorenweg nutzen. Eine Implementierung ohne
Test bleibt als solche sichtbar; eine fehlende Zuordnung ist kein
nachgewiesener Defekt.

Die Parameter eines durch ScummC bereitgestellten und eingebundenen Wegs
werden nicht einzeln durchgetestet. Varianten werden nur dann zum
Grundblocker, wenn die vereinbarte Autorenaufgabe ohne sie nicht funktioniert
oder ein konkret nachgewiesener Fehler sie verhindert. Weitere Varianten und
neue Wünsche kommen nicht automatisch in die Pflichtabnahme.

**2‑V6 ist abgenommen, wenn in allen sieben Bereichen die vereinbarten
Grundfunktionen implementiert und repräsentativ getestet sind oder ihre
Zielgrenze belegt ist, und die drei Referenzspiele aus regulärem Export
bestehen.** Die vier ursprünglich unklaren Einträge sind im technischen Abgleich zugeordnet: Pixelabfrage als Alias, Feinstimmung als Variante, Maskenpflege als interner Schritt im belegten Zielpfad und Sam-&-Max-Trigger getrennt von der klassischen Queue.
Die Referenzspiele bestanden den regulären Studio-Export und die
Laufzeitprüfung in unverändertem ScummVM: [Professor](https://github.com/nauen/adventure_studio/actions/runs/50186212960/job/154771493502), [Station 7](https://github.com/nauen/adventure_studio/actions/runs/50191110161/job/154788392039), [Leuchtturm](https://github.com/nauen/adventure_studio/actions/runs/50192637967/job/154793631599).
**2‑V6 abgenommen.** Den aktuellen Gesamtstand zählt der unten genannte Prüfer.

IDs beibehalten, wenn sich der Stand ändert. Bei einem neuen Pflichtfall den
Umfang ausdrücklich im Diff zeigen. Fortschritt von Änderungen am Umfang
trennen. Bericht ohne neue Infrastruktur:

```sh
python .github/scripts/check_completion.py --progress
```
