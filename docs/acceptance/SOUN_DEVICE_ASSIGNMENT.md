# Offener Integrationsvertrag für Geräte-Sounds

Ein Gerätesound belegt eine reguläre Sound-ID in einem Raum, enthält aber
einen separaten validierten SOUN-Container mit den ursprünglichen
Teilblöcken. Ein Standard-VOC bleibt ein separates Quellformat für
Sprachzeilen und Dialogstimmen; die Engine soll nicht für eine Dialogstimme
eine andere Tonvariante auswählen. In Projekt und Dateinamen dürfen
Sound-IDs daher nicht mit bestehendem MIDI, VOC, anderen Gerätesounds oder
Räumen kollidieren, auch wenn nur Groß-/Kleinschreibung abweicht.

Für den Studioweg ist eine neue, optionale native Projektsammlung
vorgesehen. Story-/Native-Sync und Speichern/Wiederöffnen müssen den
Container unverändert übernehmen; kein bestehendes Projekt erhält im
Standardspeicherformat ein neues leeres Feld. Der Export braucht genau
`<Sound-ID>.soun`; er darf den nativen Container weder nochmals als
VOC einpacken noch eine bestehende Klangquelle überschreiben.

In der Interaktionswahl können gewöhnliche Raumsounds und Gerätesounds
gemeinsam bei Start/Stopp verfügbar sein, aber nur gewöhnliche VOCs bei
Dialogstimme. Die Raumzuordnung begrenzt die Interaktionsauswahl.
Vorschau nennt Format, zugewiesene Datei und Datenlänge je Variante,
ohne Playback für einen ungeprüften Treiber vorzugeben.

Mit Station 7 zuerst die neue Aktion Control → Door → Push am Eingang benutzen. Der gewöhnliche
Laufweg zur Tür, Evakuierung und beide Endläufe bleiben unberührt.
ADL/ROL/SPK-Probedaten aus einem reinen Containervergleich nicht als
spielbare Gerätedaten ausgeben. Die native Abnahme muss zeigen, welche
tatsächliche Variante ScummVM auf dem jeweiligen Zielgerät ausgewählt hat.

Der vorbereitete Geräte-Probe erzeugt neue MIDI-Quellen mit zwei absichtlich nicht harmonisch verwandten Tönen (General MIDI um 659 Hz; AdLib um 440 Hz). Die Prüfung unterscheidet die Frequenzen und weist Stille sowie fremde Töne zurück. Ein lokaler Test synthetischer PCM-Daten ist keine Aussage darüber, welche Gerätevariante ScummVM tatsächlich abspielt.

Der vorbereitete Browser-Test benutzt echte Auswahl, Vorschau, Speicherung, erneutes Öffnen und Export. Der native Test startet aus denselben Link-Dateien für General MIDI und AdLib, löst Push an der ursprünglichen Control-Tür aus und misst den jeweiligen Ton. Die bestehenden Station-Endläufe werden danach einmal mit dem regulären General-MIDI-Profil abgespielt. Diese beiden Tests sind das noch ausstehende native Abnahmegate für den jetzt angeschlossenen Studio-Weg.

Das getestete v6-DOTT-Profil erlaubt laut [der Engine-Zieltabelle](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/detection_tables.h#L211-L212) AdLib und MIDI, nicht PC-Lautsprecher. Der erste PC-Lautsprecher-Wiedergabeversuch blieb stumm; die PC-Lautsprecher-Daten bleiben verlustfrei exportierbar, aber in diesem Profil unbewiesen. Die Zielprofil-Abnahme unterscheidet deshalb GM und AdLib.
