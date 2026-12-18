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

[Spiel-ZIP und editierbares Studio-Projekt](https://github.com/nauen/adventure_studio/actions/runs/50379831136/artifacts/17262494744).
Der [Spieltest](https://github.com/nauen/adventure_studio/actions/runs/50379831136/job/155429128312) spielt exakt den regulären Studio-Export in ScummVM.
[Spielbilder](https://github.com/nauen/adventure_studio/actions/runs/50379831136/artifacts/17264530865).

Mara muss die Technik wieder in Gang bringen und herausfinden, wie sie
der Fähre den Weg weist. Es gibt keine Echtzeituhr und ein falsches
Signal verbraucht nichts. Die gefahrvolle Annäherung und die Fahrt
durch die sichere Rinne zeigen denselben Küstenabschnitt in zwei
eigens für das Kapitel illustrierten Einstellungen (`am-riff.png` und
`rote-rinne.png`). Partitur und Geräusche sind in `score.py` reproduzierbar.

Das Kapitel ist eine eigenständige spielbare Geschichte; die technischen
Referenzpakete und die älteren zwei Fassungen sind nicht dieser Download.
