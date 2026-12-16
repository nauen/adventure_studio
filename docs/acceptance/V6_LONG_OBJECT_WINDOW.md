# Station 7: Ein Objekt-Zeitfenster länger als zehn Minuten einstellen

Der normale Interaktionseditor akzeptiert bei **Objekt-Zeitfenster starten**
1 bis 32767 ganze Sekunden statt höchstens 600. Die Grenze ist kein
Schwellenwert für ein Beispielspiel: Das Studio exportiert die Dauer als
ein vorzeichenbehaftetes [ScummC-16-Bit-Literal](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_code.c#L201-L215)
an `delaySeconds`. Der reguläre Wiederholungs- und Raumwechselvertrag
bleibt unverändert.

[Chrome](https://github.com/nauen/adventure_studio/actions/runs/47683128596/artifacts/16001003794) bearbeitet das vorhandene Schleusen-Zeitfenster
auf 601 Sekunden, speichert es, öffnet es wieder und erzeugt das Spiel.
Der exakt gleiche Export enthält den Wert 601 im nativen Script.
[Unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47681716934/artifacts/16001751386) ließ das Fenster tatsächlich ablaufen
und verweigerte danach das Öffnen der Schleuse. Die Messung im Testlauf
lag bei 611,12 Sekunden Wandzeit; die Runtime zählt ihre Spiel-Ticks.
Der Modelltest deckt die obere Eingabegrenze und deren Ablehnung ab;
ein 32767-Sekunden-Spiel ist dadurch nicht zeitlich gemessen.
