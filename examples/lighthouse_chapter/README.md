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

## Geprüften Spielstand herunterladen

[Spiel-ZIP und editierbares Studio-Projekt](https://github.com/nauen/adventure_studio/actions/runs/50296029470/artifacts/17226429434).
Der [Spieltest](https://github.com/nauen/adventure_studio/actions/runs/50296029470/job/155137881298) verwendet exakt den [regulären Browser-Export](https://github.com/nauen/adventure_studio/actions/runs/50291723624/job/155123264166).
