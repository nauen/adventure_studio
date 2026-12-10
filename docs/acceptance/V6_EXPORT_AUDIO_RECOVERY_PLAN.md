# Musik und Ton aus einem gebauten Spiel zurückholen (v6)

**Im regulären Studio nutzbar.** Der Spielpaket-Inspektor kann bereits den unveränderten SOUN-Block entnehmen. Autoren brauchen zusätzlich die wieder verwendbare Datei: zum Beispiel das MIDI-Stück bzw. den VOC-Ton, um ihn im Studio erneut zuzuordnen. Das ist kein neuer Audio-Editor.

- Normales Werkzeug **Export → Ressourcen im Spielpaket** beibehalten. Bei gewähltem SOUN anzeigen, welche geprüften Gerätespuren tatsächlich vorhanden sind, und die ausgewählte Quelldatei separat herunterladen. MIDI und GMD erhalten eine `.mid`-Datei, VOC einen reproduzierbaren Creative-Voice-Kopf mit identischen Audiodaten. ADL, ROL und SPK nach der tatsächlichen Datei kennzeichnen, nicht allein nach dem Geräte-Tag. Nur eine erkannte Standard-MIDI-Datei erhält `.mid`; der belegte AdLib-Eingang ist zum Beispiel ein unverändertes SMF. Falls der Block nicht erkannt wird, bleibt der Originalblock verfügbar.
- Die Quellbytes kommen aus dem Paket. Kein Neubau, keine Konvertierung, keine nachträgliche Änderung des Spiels und keine Annahme aus einer `.mid`-Endung von `rd`. Der bestehende Entnahmepfad für den ganzen Block und dessen Filter-ZIP bleiben exakt bytegleich.
- Zwei bereits verwendete Formatvarianten getrennt prüfen: direkt mit ScummC erzeugte SOUN-Ressourcen (inklusive Größen) sowie die von Studio für den nativen Gerätewechsel verlinkte Fassung (Payload-Größen bei Kindblöcken). Ein gemischter/ungültiger Block soll nicht als exportierbarer Ton erscheinen.
- Wiederholbarer Normalpfad: den echten Station-7-Export im Desktop- und 430-Pixel-Inspektor öffnen. Normales GMD- und VOC-Audio sowie Gerätespuren prüfen. Eine heruntergeladene Standard-MIDI- und VOC-Datei mit den ursprünglichen Quellen vergleichen und durch die vorhandenen Importfunktionen zurücknehmen. Beim Gerätesatz vorhandenen ADL/GMD-Laufnachweis wiederverwenden, das Paket nicht neu bauen. Nicht auf Roland-/PC-Speaker-Wiedergabe schließen, wenn nur deren Bytes entnommen wurden.

Ausgangsbelege: [Originaler rd-Vergleich](V6_EXPORT_RESOURCE_INSPECTION.md) und [normaler Mehrgeräte-Export](SOUN_DEVICE_ASSIGNMENT.md). Beide bringen bekannte, unabhängig gespielte Eingaben für diese Abnahme mit.

## Technische Vorbereitung

Die lokale Probe hat das [archivierte Chrome-Gerätepaket](https://github.com/nauen/adventure_studio/actions/runs/47237621226/artifacts/15789872259) nach Prüfung des ZIP-SHA-256 gelesen. Fünf getroffene Quellen stimmen bytegleich mit den Eingaben desselben Artefakts überein: AdLib und General MIDI aus derselben ID, das getrennte Raum-MIDI sowie beide VOC-Töne. Der isolierte UI-Test bestätigt Variantenauswahl, Originaldownload, nicht erkannten Ton und das Zurücksetzen beim Filterwechsel. Das ersetzt nicht den neuen Desktop-/Handy-Downloadpfad.

## Nachweis im regulären Studio

[Chrome Desktop und 430-Pixel-Ansicht](https://github.com/nauen/adventure_studio/actions/runs/48571938310/artifacts/16417297576) entnehmen fünf Originaldateien
bytegleich: AdLib-MIDI und General MIDI aus einem Mehrgeräteblock, ein
Raummusikstück und zwei VOC-Töne. Wiederimport als Raummusik und Raumsound
speichert MIDI und VOC unverändert. Der reine SOUN-Download bleibt erhalten.
Ein Filterwechsel entfernt den nicht mehr passenden Download.

Das Eingabepaket hat denselben SHA-256 wie das [bereits in unverändertem
ScummVM gespielte ZIP](https://github.com/nauen/adventure_studio/actions/runs/47242210937/artifacts/15793230675). Dieser Lauf bestätigt beide Enden,
Kontrollspielstand und die hörbare Wahl zwischen General MIDI und AdLib.
Das Archiv wurde für die Entnahme nicht neu gebaut. Keine Aussage über die
Wiedergabe anderer Geräteprofile.
