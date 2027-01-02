# Das Geheimnis des Leuchtturms

**[Gemeinsame Distribution mit Studio und vier korrigierten Originalspielen (#1093)](https://github.com/nauen/adventure_studio/actions/runs/53329152439/artifacts/18477843835).** [Historische Distribution #1092](https://github.com/nauen/adventure_studio/actions/runs/53273398603/artifacts/18456965947).

Die letzte Fähre treibt vor den Klippen. Die Hafenmeisterin Fenna behält
das Blinklicht im Auge. Mara Voss muss das Leuchtfeuer wieder in Gang
bringen, bevor das Wasser die Felsen verdeckt.

Dieses Kapitel ist vom technischen Leuchtturm-Fixture getrennt. Es
verwendet dessen Spielstruktur, aber fünf illustrierte Raumkulissen,
eigene Kostüme, gezeichnete Zustandsbilder und ausformulierte Dialoge.
Mara geht in vier Richtungen mit einem achtphasigen Schrittzyklus.
Die bewegte Brandung nutzt einen nativen Palettenzyklus, und das
Drehwerk, der Linsenkern sowie die Signalblende reagieren sichtbar
auf die Handlung. Hintergründe, Kostüme und Interaktionen werden
als normales Studio-Projekt gebaut.

## Spiel herunterladen oder im Studio öffnen

**[Aktuelles korrigiertes Spiel und editierbares Studio-Projekt](https://github.com/nauen/adventure_studio/actions/runs/53323603694/artifacts/18477100219) (#1093).**
Die auf Nutzerfeedback korrigierte Fassung (#1093) animiert gemalte Brandung
beidseitig, zeigt Dialogauswahl im sichtbaren Kamerabereich, verwendet
freigestellte Originalinventarbilder und überarbeitet Laufwege,
Anlaufpunkte und Perspektive. [Reguläre Studio-Bearbeitung und vollständiger nativer Spielnachweis](https://github.com/nauen/adventure_studio/actions/runs/53323603694/artifacts/18476293443) bestanden: beidseitig sichtbar bewegte Brandung, direkt auswählbare Dialoge, durchsichtiges Schlüsselbild, komplette Rettung mit Ton und Stimmen.
[Historische vollständige Spielabnahme #1092](https://github.com/nauen/adventure_studio/actions/runs/53273398603/artifacts/18455847558);
[frühere Original-Autorenfassung (#1065)](https://github.com/nauen/adventure_studio/actions/runs/53075552768/artifacts/18375667533).
Der [Spieltest](https://github.com/nauen/adventure_studio/actions/runs/53075552768/job/164352961500) spielt exakt den regulären Studio-Export in ScummVM.
[Bilder und animierte Belege](https://github.com/nauen/adventure_studio/actions/runs/53075552768/artifacts/18374709615).

**Spielen:** Das heruntergeladene Archiv entpacken; das darin enthaltene Spiel-ZIP erneut vollständig in einen eigenen Ordner entpacken (einschließlich der `.sou`-Datei). Den Ordner mit `tentacle.000` und `tentacle.001` in ScummVM als eigenes Spiel hinzufügen. Nachtwache und ältere Versionen in separaten Ordnern und Launcher-Einträgen behalten. Falls Text oder Sprache fehlt, in den Audio-Einstellungen Text und Sprache gemeinsam aktivieren.

**Bearbeiten:** [Studio starten](../../README.md#gradio-studio-erste-lokale-vorschau)
und die heruntergeladene `das-geheimnis-des-leuchtturms.studio.json` als
**Gemeinsames Studio-Projekt** öffnen. Unter **Native Interaktionsabläufe**
mit **Natives SCUMM-ZIP bauen** exportieren.

**Vollständige Objektzustände gestalten:** Unter **Native Interaktionsabläufe
→ Visueller Raumeditor → Objektbildfläche und Zustände gemeinsam gestalten**
das Raumobjekt laden, seine gemeinsame native Bildfläche und das Klickziel
festlegen, IM01 optional exakt aus dem Raumgemälde übernehmen und die
weiteren Original-PNGs geordnet laden. Vorschau prüfen und übernehmen.
Der Story-Sync erhält die Bildfläche. Die [geöffnete Werkstatttür](werkstatttuer-offen-original.png)
und [Schublade](schublade-offen-original.png) zeigen echte gemalte
Zustandswechsel. Im Hafenboot den [Signalzettel](signalzettel-original.png)
als Inventarobjekt anlegen und vom geöffneten Schubladenzustand abhängig
machen. Der Zettel ist aufnehmbar und oben am Leuchtfeuer erneut lesbar.

**Spieloberfläche gestalten:** Unter **Projektübersicht → Klassische
Aktionsleiste: Startbeschriftungen** vorhandene Beschriftungen laden oder
die deutsche Kurztextvorlage auswählen, bearbeiten und übernehmen.
Das Kapitel verwendet die native ASCII-Menüschrift; die direkt
gewählten Dialogantworten bleiben echte Spielaktionen ohne interne
Antwortnummer in der Aktionszeile.

**Rettungseinstellung bearbeiten:** Im regulären Interaktionseditor
LanternRoom / SignalLever / Push mit LightSwitch = 2 und SignalLever = 2
öffnen. Im zehnten Schritt **Bild vorübergehend einblenden** die
[Originaleinstellung](rote-rinne.png) für sechs Sekunden bei (0, 0)
wieder einsetzen bzw. ersetzen. Bedingungen, Tonschritte und anschließende
Rückkehr nach Harbor bleiben erhalten. Die Vollbildszene verdeckt die
Aktionszeile.

**Neues eigenes Projekt:** Unter **Neues Abenteuer beginnen** Kapitel,
Handlung, Startszene, optionales Ziel, Gegenstand und Erfolgstext eingeben.
Den separaten Entwurf herunterladen; auf Wunsch nur eine bereits eigene
Spielfigur und deren Bedienleisten-Farbgestaltung aus einem geöffneten
Projekt übernehmen. Der [separate Nachtwache-Prolog](https://github.com/nauen/adventure_studio/actions/runs/52312115497/artifacts/18058670013)
belegt den Weg von neuer Story zu nativ spielbarer Grafik, Rätsel und Ton.
Er ersetzt nicht das oben verlinkte Leuchtturm-Kapitel.

**Grafiken gemeinsam aufbereiten:** Im Studio unter **Native Interaktionsabläufe → Raum- und Objektgrafiken gemeinsam farblich aufbereiten** die Original-PNGs aus den [Grafikbelegen](https://github.com/nauen/adventure_studio/actions/runs/52281953949/artifacts/18044736897) zuordnen, gemeinsam prüfen und übernehmen.

**Komplette Spielfigur gestalten:** Im Figureneditor die eigene
Spielfigur MaraVoss auswählen, **Komplette Spielfigur aus Lauf- und
Sprechbildbögen gestalten** öffnen, [Laufbildbogen](mara-walk-original.png)
und [Sprechbildbogen](mara-talk-original.png) laden, die tatsächlich
exportierbaren nativen Posen und Animationen prüfen und übernehmen.
Die vorhandene Kapitelgestaltung bleibt unverändert. Der aktuelle
Spielbeleg zeigt Mara beim Gehen im unveränderten ScummVM.

**Fenna mit vorhandener Regie neu bebildern:** Das [vorherige Mara-Projekt](https://github.com/nauen/adventure_studio/actions/runs/52316137664/artifacts/18057833654) öffnen, Fenna auswählen, **Vorhandene Figur neu bebildern – Animationsabläufe erhalten** öffnen. [Stand-/Sprechbogen](fenna-stand-original.png) und [Gestenbogen](fenna-gestures-original.png) laden, die vorhandenen Bild-IDs und nummerierte Vorschau prüfen, [Bildzuordnung](fenna-bildzuordnung.txt) einkopieren und übernehmen. Die Regie und Dialogbindungen bleiben unverändert.

**Hinweis und Belohnung im Gespräch verknüpfen:** Unter **Dialogzeilen**
die Sprechzeile Work auswählen und ihren Folgeknoten auf FennaChart
setzen. Unter **Gegenstände** den Schlüssel und Fenna als Inventarquelle
wählen, zusätzlich die konkrete Antwort AskKey als Übergabequelle
festlegen, prüfen und übernehmen. Beim Ändern alter Gesprächspfade
die entfallenden Sprach- und Gestenbindungen der betreffenden alten
Antworten im nativen Editor entfernen (die Originalmedien behalten).
In der aktuellen Fassung kehren die Hinweise zur Frage zurück und erst
die ausdrückliche Schlüsselantwort führt zur hörbaren, animierten
Übergabe und tatsächlichen Aufnahme ins Inventar.

**Fennas Schlüsselübergabe gestalten:** Die [Gestenbelege](https://github.com/nauen/adventure_studio/actions/runs/52284549043/artifacts/18046286931) enthalten
sechs Originalposen und `fenna-ohne-schluesselgeste.studio.json`, das
Kapitel ohne die ostwärts gerichtete Schlüsselgeste. Im Figureneditor
**Mehrere Bilder als benannte Geste übernehmen** wählen, KeyTalk, Ost,
die Bildnummernfolge und die drei Schlüsselübergabe-Dialogzeilen
zuordnen. Vorschau prüfen und übernehmen.

**Fennas Schlussreaktion gestalten:** Die [Regiebelege](https://github.com/nauen/adventure_studio/actions/runs/52290117649/artifacts/18047239884) enthalten
`fenna-ohne-schlussregie.studio.json`, das Kapitel ohne die sieben
Regieschritte. Im regulären Interaktionseditor den Ablauf
Harbor / ChannelChart / LookAt unter RescueArrival = 1 wählen und
**Mehrere Regieschritte gemeinsam einfügen** öffnen. Gewählte Interaktion
laden, vor der ersten Schlussdialogzeile Tonwechsel, Blickrichtung,
zwei Gesten und Pausen vorbereiten, Gesamtablauf prüfen und gemeinsam
einfügen. Vorhandene Bedingungen, Sprechzeilen und Raumtrigger bleiben.

**Werkstatt-Rätselkette gestalten:** Die [Rätselbelege](https://github.com/nauen/adventure_studio/actions/runs/52294481348/artifacts/18048983342) enthalten
`werkstatt-ohne-reparaturkette.studio.json`. Im Tab Rätsel
**Herstellung und Zielrätsel als Kette anlegen** öffnen, Kupferspule,
alte Sicherung, vorbereitete neue Sicherung und Sicherungskasten wählen,
Erfolgstext eingeben, gesamte Kette prüfen und übernehmen. Story-Räume
aktualisieren und die neue Sicherung beim erfolgreichen Use am
Sicherungskasten verbrauchen lassen.

**Neuen Raum gestalten:** Im Story-Editor eine neue begehbare Szene
mit Hin- und Rückweg anlegen, Laufbereich und Fernrohr einrichten.
Im regulären nativen Raumeditor die neue Kulisse aus
[Originalgemälde](boat-cabin-original.png) vorbereiten, Ausschnitte für
Klickobjekte aus der Raumgrafik verwenden und die Vorschau übernehmen.
Das ausgelieferte Projekt enthält das fertige Fennas Hafenboot;
der Spielbeleg zeigt Mara dort und die anschließende Rettung.

**Dauerhafte Raumkulisse gestalten:** Im nativen Editor
**Dauerhafte Raumkulisse aus vorhandenem Ton** öffnen, Räume und Töne
laden, Workshop: WorkshopWache als Originalton und BoatCabin als
Ziel wählen. Ton und Ablauf prüfen, übernehmen und speichern.
Das aktuelle Kapitel bewahrt die unveränderte Aufnahme und wiederholt
sie im Boot, bis Mara in einen anderen Raum zurückkehrt.

**Brandung selbst animieren:** Die [Belege der Farbzyklus-Abnahme](https://github.com/nauen/adventure_studio/actions/runs/51965390515/artifacts/17917919791) enthalten zusätzlich
`statische-hafengrafik.studio.json`, das vorhandene Kapitel mit statischer
Brandung. Im Studio unter **Native Interaktionsabläufe → Hintergrundfarben
animieren → Gemalte Bildbereiche animieren** den Uferbereich markieren,
einen Farbton aufnehmen, die betroffenen Pixel und einen Farbwechsel
prüfen und den Zyklus übernehmen. Das fertig ausgelieferte Projekt enthält
die bereits animierte Brandung. Der GIF-Beleg zeigt die native Bewegung.

### Historische Referenz-Erstellung für Entwickler

Der Builder dient zur Reproduktion der ursprünglichen Kapitelvorlage.
Zum Öffnen und Weiterbearbeiten des ausgelieferten Studio-Projekts ist er nicht nötig.

```bash
PYTHONPATH=src:. python examples/build_lighthouse_chapter.py /tmp/leuchtturm
```

Mara muss die Technik wieder in Gang bringen und herausfinden, wie sie
der Fähre den Weg weist. Es gibt keine Echtzeituhr und ein falsches
Signal verbraucht nichts. Fenna beobachtet draußen die Fahrrinnen,
übergibt Mara den Schlüssel und bekommt nach der Rettung eine Szene am
selben Kai. Die Animationen dafür sind in `acting.py` reproduzierbar.

Die Annäherung ans Riff und die Fahrt durch die sichere Rinne zeigen
denselben Küstenabschnitt in zwei eigens illustrierten Einstellungen.
Partitur und Geräusche sind in `score.py` reproduzierbar. Dieses Kapitel
ist nicht eines der technischen Referenzpakete.

In dieser Fassung schimmern die gemalten Schaumkanten selbst; es liegt
keine rechteckige Effektgrafik über dem Wasser. Dialogantworten wechseln
in eine Textliste mit Umbruch und reagieren ohne Laufbefehl. Die Nachtwache
wiederholt sich nach dem tatsächlichen Clipende. Die deutschen Stimmen von
Fenna und Mara sind lokal synthetisiert; siehe [Credits](STIMMEN.md).

Längere Dialoge und Objektbeschreibungen stehen jetzt in einem festen
Bereich im sichtbaren Spielbild. Aufheben, unpassende Kombinationen und
wichtige Rätselaktionen geben zusätzliche Text-Rückmeldungen. Die
bereits vertonten Zeilen bleiben hörbar.
