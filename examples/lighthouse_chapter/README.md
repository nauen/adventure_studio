# Das Geheimnis des Leuchtturms

Die letzte Fähre treibt vor den Klippen. Die Hafenmeisterin Fenna behält
das Blinklicht im Auge. Mara Voss muss das Leuchtfeuer wieder in Gang
bringen, bevor das Wasser die Felsen verdeckt.

Dieses Kapitel ist vom technischen Leuchtturm-Fixture getrennt. Es
verwendet dessen Spielstruktur, aber vier illustrierte Raumkulissen,
eigene Kostüme, gezeichnete Zustandsbilder und ausformulierte Dialoge.
Mara geht in vier Richtungen mit einem achtphasigen Schrittzyklus.
Die bewegte Brandung nutzt einen nativen Palettenzyklus, und das
Drehwerk, der Linsenkern sowie die Signalblende reagieren sichtbar
auf die Handlung. Hintergründe, Kostüme und Interaktionen werden
als normales Studio-Projekt gebaut.

## Spiel herunterladen oder im Studio öffnen

[Spiel-ZIP und editierbares Studio-Projekt](https://github.com/nauen/adventure_studio/actions/runs/51843646806/artifacts/17870558815).
Der [Spieltest](https://github.com/nauen/adventure_studio/actions/runs/51843646806/job/160279984170) spielt exakt den regulären Studio-Export in ScummVM.
[Bilder und animierte Belege](https://github.com/nauen/adventure_studio/actions/runs/51843646806/artifacts/17871481284).

**Spielen:** Das Spiel-ZIP vollständig in einen eigenen Ordner entpacken
(einschließlich der `.sou`-Datei) und in unverändertem ScummVM hinzufügen.

**Bearbeiten:** [Studio starten](../../README.md#gradio-studio-erste-lokale-vorschau)
und die heruntergeladene `das-geheimnis-des-leuchtturms.studio.json` als
**Gemeinsames Studio-Projekt** öffnen. Unter **Native Interaktionsabläufe**
mit **Natives SCUMM-ZIP bauen** exportieren.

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
