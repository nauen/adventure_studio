# KI-Vorschlag kontrolliert übernehmen und spielen

**Konfliktfreie Vorbereitung für Phase 4; 4-KI und 4-PLAY bleiben offen.**
Der Arbeitsablauf soll ohne JSON- oder Skriptbearbeitung im normalen
Studio funktionieren. Die Reihenfolge der Phasen und die bestehenden
Freigaberegeln ändern sich nicht.

Kleinster sichtbarer Prüffall: Die Kellertür im kleinen Hafenhaus soll
statt des verrosteten einen neuen Kupferschlüssel brauchen. Der alte
Schlüssel bleibt auffindbar. Die KI schlägt gemeinsam neuen
Gegenstand, seine Position und die geänderte Rätselbedingung vor.
Bei einer unvollständigen oder unlösbaren Änderung bleibt die Story
unberührt, auch wenn Teile des Vorschlags gültig sind.

## Bestehender Pfad und nachgewiesene Lücke

- `story_ai.propose_story_change` projiziert den Wunsch und die
  kanonische Story zum Provider. `preview_ai_response` verarbeitet
  ausschließlich deklarative Operationen, prüft Modell und Spielbarkeit
  und liefert eine gebundene Vorschau. Die normale Schaltfläche verwendet
  diesen Pfad; Daten werden erst durch `accept_proposal` übernommen.
- Die Ausgangsvorschau nennt bei den meisten Änderungen nur Typ und
  ID. „geändert: puzzle Unlock“ reicht nicht für eine bewusste Freigabe.
  Auf diesem Plan-Branch zeigt der bestehende Bericht für Rätsel,
  Objekt und Position die betroffenen alten und neuen Werte als Text.
  Der lokale Vertrag belegt die konkrete Anforderung und Position.
  Der Browser- und Spielnachweis für diese Logikänderung steht unten. „Vorschlag verwerfen“ leert
  in diesem Vorbereitungsstand nur die Vorschau; ein ungültiger
  neuer Vorschlag oder Import leert denselben Platz und erklärt, dass
  die Story unverändert bleibt. So kann der Autor nicht aus Versehen
  den alten Vorschlag unter einem fehlgeschlagenen neuen Wunsch übernehmen.
  Eine Änderung innerhalb derselben Vorschau bleibt separat offen.
- Bei einer zwischenzeitlichen Storyänderung wird ein alter Vorschlag
  bereits abgewiesen. Vor dem neuen Vorschau-/Änderungsablauf auch
  normales Speichern, Fehler und Projektwechsel mit anhängigem Vorschlag
  im Browser prüfen. Eine geänderte Vorschau muss vollständig neu
  validiert werden. Eine valide, aber im Zielprofil nicht exportierbare
  Story braucht den konkreten Warnhinweis vor der Freigabe.
- Herkunft und Hash eines Assets belegen keine erzeugte oder
  eingebundene Datei. Die unten beschriebene Probe verwendet ein neues
  spielbares Objekt der normalen vorhandenen Ressourcenerzeugung.
  Eigenständigen Ressourcenimport und optionale Bildgenerierung später
  separat nachweisen; keine kostenpflichtige Anfrage im Test.

## Reproduzierbare Abnahme

1. Festes Provider-Ergebnis am vorhandenen Adapter einspeisen. Echter
   Studio-Autorenablauf: eine fachliche Anfrage stellen, Vorher/Nachher
   prüfen. Vor der Bestätigung ist der Ausgangszustand identisch.
2. Vorschlag verwerfen, speichern und Wiederöffnen bestätigt den
   Ausgangszustand. Gültigen Vorschlag erneut erstellen, die sichtbare
   Änderung prüfen und übernehmen. Ein ungültiger Versuch muss
   insbesondere keinen früheren Vorschlag unter neuem Text freigeben.
3. Reguläres Studio-Projekt am Desktop speichern und in frischen 430 px
   wieder öffnen. Beide Exporte bytegleich; das Projekt enthält die
   übernommenen Werte ohne externen Zwischenschritt.
4. In unverändertem ScummVM bleibt die Kellertür mit dem alten Schlüssel
   geschlossen. Den neuen Schlüssel an der geänderten Position aufnehmen;
   er öffnet die Tür, Wechsel in den Keller gelingt. Abspielen aus
   exakt dem Browser-Paket; kein handbearbeitetes Testspiel.
5. Die deterministische Probe prüft Review und Übernahme, nicht
   Modellqualität oder eine direkte Verbindung zum echten Provider.


## Offline-Teilstrecke nachgewiesen

- [Normales Studio mit festem Provider-Ergebnis](https://github.com/nauen/adventure_studio/actions/runs/48604367307/artifacts/16433271400):
  Vorher/Nachher prüfen; Verwerfen und ungültiger Vorschlag verändern
  das gespeicherte Original nicht. Die Vorschau lässt sich nicht nach
  einem Projektwechsel übernehmen. Übernommenes Projekt frisch bei
  430 px öffnen; beide Exporte sind bytegleich.
- [Unverändertes ScummVM mit genau diesem Export](https://github.com/nauen/adventure_studio/actions/runs/48606746938/artifacts/16433414819):
  Der alte Schlüssel bleibt im Inventar und öffnet die Tür nicht.
  Der am vorgesehenen Ort aufgenommene Kupferschlüssel öffnet sie;
  die Figur gelangt in den Keller. Archiv-SHA-256:
  `920882c7e9b33ed8aa0a2c84ac9024af207755830600ac1d0c84a2b6e6983407`.
- Nur geschützter Phase-4-Plan, nicht in main. Attribute eines
  Vorschlags bearbeiten und erneut prüfen, ein projektbezogenes
  Ressourcenasset durchgängig einbinden und das vereinbarte
  Providerprofil belegen, bevor 4-KI oder 4-PLAY erhöht werden.

## Vorbereitung: Teilmenge vor der Übernahme erneut prüfen

Ein Vorschlag darf kontrolliert verkleinert werden, ohne das laufende
Projekt oder die originale Vorschau umzuschreiben. Auf Service-Ebene
wird die ausgewählte Teilmenge aus den ursprünglichen typisierten
Operationen neu aufgebaut und auf genau die ursprüngliche Story
angewendet. Beim Weglassen des neuen Schlüssels kann die weiterhin
angewählte Türregel nicht übernommen werden. Lässt der Autor dagegen
einen unabhängigen Satz zur Hafenbeschreibung weg, bleiben neuer
Schlüssel, Position und die verifizierte Rätsellösung erhalten.

Ein bloßer Verweis auf eine Kupferschlüssel-Datei bleibt explizit als
nicht exportierbar gekennzeichnet. Die Logik lässt sich nach einer
erneut geprüften Auswahl ohne diesen fehlenden Ressourcenpfad
übernehmen; daraus folgt keine Unterstützung von AssetRef im Export.
Die normalen sichtbaren Auswahl-/Bestätigungsschritte sowie ein
tatsächlich übernommenes Sprite bleiben für die Phase zu belegen.

### Vertrag für die sichtbare Auswahl

Normale Prüfliste mit verständlichen Namen im Vorschlag (z. B.
„Position: Kupferschluessel · Hinzufügen“). Das Abwählen einer Zeile allein
darf keinen veralteten Vorschlag scharf lassen. „Auswahl erneut prüfen“
erstellt den Prüfbericht neu; bis dahin darf „Geprüfte Änderung jetzt
übernehmen“ die Story nicht verändern. Auch nach fehlgeschlagener
Abhängigkeitsprüfung oder Wechsel des Projekts schlägt eine veraltete
Bestätigung fehl. Die ursprüngliche Zeilenauswahl bleibt für Korrekturen
vorhanden.

Der isolierte View-Model-Test hält diesen Vertrag fest; die sichtbare
Bedienung und der echte Browser-/ScummVM-Nachweis folgen getrennt.

### Sichtbare Auswahl separat nachgewiesen

Der [Chrome-Lauf](https://github.com/nauen/adventure_studio/actions/runs/48633270460/artifacts/16450307122) zeigt den optionalen Nebeltext im Bericht, verhindert nach dem Abwählen die Übernahme der veralteten Vorschau und zeigt nach „Auswahl erneut prüfen“ nur die verbliebenen Änderungen. Nach Speichern und frischem Öffnen bei 430 px taucht der abgewählte Satz nicht im Projekt auf. Beide regulären Exporte sind bytegleich und exakt identisch mit dem bereits in [unverändertem ScummVM gespielten Paket](https://github.com/nauen/adventure_studio/actions/runs/48606746938/artifacts/16433414819); SHA-256 `920882c7e9b33ed8aa0a2c84ac9024af207755830600ac1d0c84a2b6e6983407`. Alter Schlüssel abgelehnt, neuer Schlüssel öffnet den Keller. Kein echter Provideraufruf. Die Vorbereitung liegt nicht auf main und schließt 4-KI oder 4-PLAY nicht.

### Nächster Ressourcennachweis

Für den Kupferschlüssel eine passende existierende PNG-Datei als konkrete Eingabe bereitstellen. Die Vorschau darf Dateien nur an den vorgesehenen Gegenstand mit übereinstimmendem Inhalt binden. Fehlende oder andere Dateien bleiben ein sichtbarer Grund, den Vorschlag nicht unverändert zu übernehmen. Den vorhandenen normalen Objektbildimport für die echte Bildressource wiederverwenden. Vor der Bestätigung bleibt die laufende Grafik unverändert. Im gespeicherten Projekt müssen die tatsächlichen Objektbilddaten ohne erneute Auswahl vorhanden sein; anhand des nativen Hintergrunds das eigene Sprite unterscheiden, beide bisherigen Schlüsselpfade beibehalten.

Der isolierte Ressourcenentwurf nutzt jetzt tatsächlich den regulären
PNG-Objektbildimport. Der Modelltest bindet die nachweislich passende Datei
an den vorgeschlagenen Kupferschlüssel, stellt exakt die erwarteten
Palettenpixel nach Wiederöffnung wieder her und lässt das bisherige
Projekt unangetastet. Andere Datei, falscher Inhalt und eine zweite
ungelöste Ressourcenreferenz werden abgewiesen. Das ist noch kein
Browser- oder ScummVM-Nachweis für die neue Bilddatei; sichtbare
Dateiauswahl, angezeigte Herkunft und atomare Übernahme fehlen noch.

Der anschließende atomare Bestätigungsentwurf verlangt dieselbe Story,
unveränderte native Ebene und dieselbe geprüfte Auswahl. Selbst wenn die
Story unverändert ist, blockiert eine zwischenzeitliche native Änderung die
Übernahme. Das Modell liefert Story und native Projektgrafik zusammen oder
gar nicht; der reguläre Browserpfad ist noch nicht angebunden.

Der Provider-Adapter kann jetzt zu einer freiwillig ausgewählten lokalen
PNG-Datei ausschließlich Typ, Abmessungen und Prüfsumme übermitteln.
Die Datei und ihr Name/Pfad bleiben lokal. Eine vom Anbieter erfundene
oder veränderte Referenz wird zurückgewiesen. Der Offline-Vertragstest
führt diese Auswahl über den geprüften Vorschlag bis zur gemeinsamen
Bild-/Story-Bestätigung aus. Sichtbare Dateiauswahl und unverändertes
ScummVM für das neue Bild sind noch offen; keine echte Anbieteranfrage.

### Konfliktfreie Vorbereitung: eigenes Bild für das vorgeschlagene Objekt

Zusätzlich zur geprüften Text-/Rätseländerung ein lokales, zweifarbiges
PNG für den vorgeschlagenen Kupferschlüssel auswählen. Der reproduzierbare
Offline-Anbieter erhält nur die Metadaten des ausgewählten Bildes.
Der Vorschlag zeigt das Zielobjekt und lässt seine Bildänderung abwählen.
Nach abgewählter oder geänderter Auswahl erst erneut prüfen; bei
abweichendem Projektstand nichts übernehmen. Bild und Story nur gemeinsam
nach ausdrücklicher Bestätigung speichern.

Der Browser-Prüfpfad muss anschließend dieselben Pixelindizes im
wieder geöffneten Projekt und bytegleichen Handy-/Desktop-Export
zeigen. Im unveränderten ScummVM ergänzt
`tests/phase4_reviewed_image_fixture.py` den bestehenden Schlüssel-Replay:
äußere und innere Bildfarbe am **sichtbaren Schlüssel im Raum** erkennen,
danach alte Ablehnung und neuen Zugang zum Keller belegen.
Das Fixture und sein Prüfer sind isoliert getestet, kein Nachweis für
den noch nicht angeschlossenen Auswahl- und Bestätigungsweg.

Der vorbereitete Browservertrag in `tests/check_phase4_reviewed_image.py`
verwendet `#story-ai-object-image` für die sichtbare PNG-Auswahl. Er muss
das ungeprüfte Umschalten des Bild-Häkchens abweisen und nach erneuter
Prüfung das Zielbild im Bericht nennen. Der Test erwartet exakte
indizierte Bildbytes sowohl im gespeicherten Projekt als auch im
linkbaren Export. Der abschließende native Test liest zusätzlich die
zwei Farben aus dem Screenshot des Schlüssels vor dem Aufnehmen.

### Lokales Bild im normalen Studio und im Spiel nachgewiesen

Der [eingefrorene Browser- und ScummVM-Lauf](https://github.com/nauen/adventure_studio/actions/runs/48680090204/artifacts/16471758503) bestätigt das sichtbare Auswählen eines lokalen PNG, das erneute Prüfen nach Abwahl und das gemeinsame Speichern von Story und Objektbild. Nach frischem Öffnen sind die Exporte aus Chrome mit 1440 und 430 Pixeln bytegleich (SHA-256 `1b25ea5e4b3ee248d032cb2a6802770176eda63ca055cd445c4af63f520affeb`). In unverändertem ScummVM sind die zwei Farben des eigenen Schlüssels vor der Aufnahme sichtbar. Der alte Schlüssel wird abgelehnt; der neue öffnet die Tür, und der Keller wird betreten.

Der reproduzierbare Anbieter ist ein Offline-Fixture. Die Vorbereitung bleibt getrennt von main und nimmt weder 4-KI noch 4-PLAY formal ab. Ein echter Anbieteraufruf wurde weder durchgeführt noch nachgewiesen.
