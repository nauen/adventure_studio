# Klassische v6-Textkanäle: Verhalten statt Befehlsanzahl prüfen

Stand: Quellenabgleich, kein neuer Studio- oder Laufzeitnachweis. Der
Compiler führt pro Kanal mehrere Namen für dieselbe Bedienaufgabe. Nicht
pro Name ein neues Steuerelement bauen und nicht automatisch alle Namen
als abgedeckt markieren.

| Autorenaufgabe | Vorhandener Weg / nächster kleiner Nachweis |
| --- | --- |
| Figur spricht oder denkt | Der normale Ablauf kennt die Spielfigur und konkrete Sprecher. Bereits emittierte Sequenzen von `actorPrint` und `egoPrint` am echten Export belegen; den Unterschied zwischen normalem Sprechen und Gedanken ohne Sprechbewegung beim selben Sprecher beobachten. |
| Raummeldung ohne Sprecher | Reguläre Meldung und eigene Position existieren. Nicht mit dauerhaft gezeichnetem Bildtext verwechseln. Den laufenden separaten PR für variable Zahlen nicht als Beleg für andere Eigenschaften verwenden. |
| Text im Bild zeichnen | Bestehende Felder für linke/zentrierte Ausrichtung und rechte Grenze am gleichen Spielstand miteinander vergleichen. Nicht vom gleichen Opcode auf identisches Verhalten in anderen Kanälen schließen. |
| Testmarke und Bestätigung | Testmarke separat im Protokoll und Bestätigung im nativen Dialog beobachten. Position/Ausrichtung des Protokolls haben keinen Bildschirm-Effekt. Bei der Bestätigung sind die Dialog-GUI und ihre Farbpfade separat zu prüfen; nicht annehmen, dass der normale Raumtext rechtsbündig oder in denselben Farben erscheint. |
| Voreinstellungen auf nächste Ausgabe übertragen | `*Begin` lädt den Kanalstandard, `*End` speichert ihn. Darum nicht als bloße Syntax oder als bereits abgedeckt zählen. Der kleine Nachweis zeigt den gleichen Folgetext ohne eigene Einstellung erst im selben Kanal, dann im anderen und nach Wiederherstellung. Prüfen, ob ein vorhandener Projektstandard den Ablauf abdeckt, bevor ein neues Autorenwerkzeug entsteht. |

Die [Opcode-Zuordnung](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/script_v6.cpp#L2605-L2629)
trennt die vier Kanäle. Der
[gemeinsame Parser](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/script_v6.cpp#L3468-L3509)
ändert den Kanalzustand; die
[Ausgabe](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/string.cpp#L57-L119)
entscheidet, wie er sichtbar wird. Die
[Testausgabe](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/string.cpp#L123-L147)
liest keinen zeichnerischen Textzustand. Die
[Bestätigung](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/string.cpp#L149-L167)
hat einen eigenen GUI-Pfad. Schrittweise dieselben kleinen Nachweise mehreren
Compiler-Namen zuordnen, aber kanalspezifische offene Stellen benennen.
Schriftressourcen laden/wechseln sowie Tonressourcen sind getrennte
Autorenaufgaben und werden hier nicht vorgezogen.
