# Gemeinsame Textvorgabe für Meldung und Spielfigur

Im normalen Interaktionseditor **Gemeinsame Textvorgabe setzen** wählen und
Position und Ausrichtung eintragen. Der Schritt zeigt selbst keinen Text.
Eine folgende Raummeldung ohne eigene Position oder eine unvertonte, nicht
fest positionierte Zeile nutzt die Vorgabe. Eine einzelne Raummeldung kann
vorübergehend abweichen. Um die Vorgabe erneut zu ändern, einen weiteren
Vorgabeschritt einfügen.

Im [Browser- und Laufzeitnachweis](https://github.com/nauen/adventure_studio/actions/runs/48845199089/artifacts/16555633575) wurde der Ablauf am Desktop angelegt,
gespeichert, bei 430 px neu geöffnet und von beiden Ansichten identisch
exportiert: `7a1cd96b15bb2a14318cf0cd57e2c88969ce037bb57f70365d8eac2dcdc6cf32`.
Unverändertes ScummVM zeigte in Station 7 am gemeinsamen X = 168 zuerst
eine Meldung bei Y = 22, danach Meldung und Spielfigur bei Y = 50, eine
einzelne Meldung bei Y = 78, anschließend wieder Y = 50 und nach einer
erneuten Vorgabe Y = 22. Beide Enden und der Kontrollspielstand blieben
erhalten.

Der Export schreibt dafür [ScummCs printEnd](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L50-L58)
in den gemeinsam verwendeten Textkanal, nicht in den Bildtextkanal.
Farbe, Zentrierung und rechte Grenze sind nicht getrennt am Spielbild
nachgewiesen. Nicht abgenommen: Wiederherstellung aus einem Spielstand,
Escape, Hintergrundabläufe und andere Textkanäle.

## Ein Autorenwerkzeug, drei native Schreibweisen

`printEnd`, `actorPrintEnd` und `egoPrintEnd` speichern die Vorgabe
für denselben Kanal. Meldung und Figur wählen ihre Sprecher unterschiedlich,
aber [ScummVM nutzt für beide Kanal 0](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp#L2808-L2832).
[`End` speichert nur die Einstellungen dieses Kanals](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp#L3715-L3722);
es sagt keinen Text. Studio verwendet deshalb den einen vorhandenen Schritt.
Der Spielnachweis oben beobachtet Raummeldung und aktuelle Spielfigur
nach dem vom Studio erzeugten `printEnd`, nicht die anderen Bytefolgen
oder eine separat gewählte Sprecherfigur.
