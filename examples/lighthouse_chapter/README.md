# Das Geheimnis des Leuchtturms

Die letzte Fähre treibt vor den Klippen. Die Hafenmeisterin Fenna behält
das Blinklicht im Auge. Mara Voss muss das Leuchtfeuer wieder in Gang
bringen, bevor das Wasser die Felsen verdeckt.

Dieses Kapitel ist vom technischen Leuchtturm-Fixture getrennt. Es
verwendet dessen Spielstruktur, aber vier neu gezeichnete Hintergründe,
eigene Kostüme, eigene Zustandsbilder und einen neu geschriebenen Dialog.
Mara hat eigene native Laufanimationen in vier Richtungen. Die Grafikquellen
in `art.py` zeichnen direkt auf das native Pixelraster.

```bash
PYTHONPATH=src:. python examples/build_lighthouse_chapter.py /tmp/leuchtturm
```

Die erzeugte `das-geheimnis-des-leuchtturms.studio.json` im normalen Studio
als **Gemeinsames Studio-Projekt** öffnen. Unter **Native Interaktionsabläufe**
mit **Natives SCUMM-ZIP bauen** exportieren. Das Spiel-ZIP in einen eigenen
Ordner entpacken und in unverändertem ScummVM hinzufügen.

## Spiel herunterladen

[Spiel-ZIP und editierbares Studio-Projekt](https://github.com/nauen/adventure_studio/actions/runs/50351036683/artifacts/17251257368).
Der [Spieltest](https://github.com/nauen/adventure_studio/actions/runs/50351036683/job/155328047526) spielt exakt den regulären Studio-Export in ScummVM.
[Spielbilder](https://github.com/nauen/adventure_studio/actions/runs/50351036683/artifacts/17252455102).

Fennas Antworten entwickeln die Figuren und den angekündigten Fährnotfall.
Die Dienstkarte in der Werkstatt, die Bremse im Maschinenraum und das Schild
am Messinghebel machen die Reihenfolge im Spiel nachvollziehbar. Das Drehwerk
hat eine sichtbare und hörbare Rückmeldung; ein zu früh betätigter Hebel
verbraucht nichts. Die Inszenierung endet mit einer gezeichneten Einstellung
auf die Fähre. Partitur und Geräusche sind in `score.py` reproduzierbar.

Das Kapitel ist eine eigenständige spielbare Geschichte; die technischen
Referenzpakete und die ältere erste Spielfassung sind nicht dieser Download.
