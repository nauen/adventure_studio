# V6-Autorenweg: Kostümfarbe einer Figur während des Spiels ändern

Die Autorenfunktion steuert einen benannten Actor, einen sichtbaren
Kostümfarbplatz und einen im Raum tatsächlich vorhandenen Farbplatz.
Sie nutzt das normale COST; es ist kein Duplikat aller Animationsframes
nötig. „Kostümfarbe wiederherstellen“ verwendet den reservierten
Laufzeitwert 255, nicht Raumfarbe 255. Die Zuordnung wird gegen die
tatsächlich exportierten COST-Frames aufgelöst. Werden im Export
identische RGB-Farben gemeinsam gepackt, teilen sie einen nativen Slot.
Die Oberfläche sollte solche Mitänderungen sichtbar machen.

[ScummC setActorPalette](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/man/functions/setActorPalette.xml)
· [Stock ScummVM COST](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/costume.cpp).
[Der frühere Versuch #353](https://github.com/nauen/adventure_studio/pull/353)
wurde zurückgestellt, nie gemergt. Seine isolierte Farbprobe ersetzt
keinen aktuellen Browser- und Referenzspielnachweis.

**Native Ausnahme:** Stock ScummVM zeichnet bei Classic-COST den Wert 13
über die [Schattentabelle](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/costume.cpp#L494-L501).
Der Studio-Eingabewert bleibt verfügbar, wird aber ausdrücklich als
nativer Schatten statt RGB-Farbe bezeichnet. In der [echten Station-Bildspur](https://github.com/nauen/adventure_studio/actions/runs/47265716453/artifacts/15808887401)
nimmt der orangefarbene Torso damit kurz die Hintergrundfarbe an und
kehrt zur Ausgangsfarbe zurück; das war kein roter Farbwechsel.

**Referenzszenario in Station 7:** StatusPanel / Pull ist im
bestehenden Technikgang frei. Dort den orangefarbenen Schutzanzug
der Technikerin (lokaler COST-Slot 4, RGB 230/120/45) als Alarmanzeige
aus Raumslot 7 (RGB 225/80/180) färben, halten und zurücksetzen.
Die Pack-Probe am unveränderten Station-Projekt ermittelt für den
lokalen COST-Slot 4 den nativen Slot 13. Erwartet sind daher im
Actor-Kontext `setActorPalette(13,7)` und `setActorPalette(13,255)`.
Das erste Argument bezeichnet den Kostümplatz, das zweite die Raumfarbe
oder den nativen Spezialwert.
Im unveränderten Station-Nachweis liegt die Orange-Maske der
Technikerin bei X=236–275/Y=312–343 (1.280 Pixel). Das StatusPanel
liegt bei X=320/Y=280; nur Pull ist neu. Im Test bleibt die Maske
gleich geformt, und die unabhängige Roboter-Maske bleibt identisch.
Die Technikerin und der Wartungsroboter behalten ihre Position und
ihre übrigen Farben. Die bestehende Push-Aktion am StatusPanel bleibt.
## Abnahme auf dem unveränderten Station-Projekt

[Chrome und Stock ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47266273158/artifacts/15809497978) bestätigen den
vollständigen Autorenweg: den Ablauf im bekannten Studio-Projekt setzen,
herunterladen, frisch öffnen und exakt dieses Spiel mit ScummC exportieren.
Das Ausgangsprojekt entspricht der abgenommenen Station-Datei
(SHA-256 `ec2a4fc58c0f6060767ab9d50bbe36940818000611a1db201fcbb8baf85b999c`).
Die wieder geöffnete Autorenfassung hat SHA-256
`822af1fc1c8c4a45a312ec3182a5096083589668721b0b237c5eb39c6ddea9c3`.
Die SHA-256 der beiden Spieldateien stimmt bytegenau zwischen
Chrome-Export und ScummVM-Probe überein.

In ScummVM wechselten alle 1.280 Pixel der unveränderten Torso-Maske
von Orange zu Magenta und zurück; der Vergleichsausschnitt beim
Wartungsroboter blieb unverändert. Normal dauerte die sichtbare Farbe
3,134 s; nach Escape kehrte die Originalfarbe nach 0,195 s zurück.
Beide ursprünglichen Endläufe endeten mit Status 0. Die vorhandene
Push-Verknüpfung am StatusPanel bleibt unverändert.

Der Nachweis gilt für die Technikerin mit Classic-COST in Station 7.
Die Auswirkung auf Ego und andere Kostüm- oder Engine-Profile bleibt offen.
