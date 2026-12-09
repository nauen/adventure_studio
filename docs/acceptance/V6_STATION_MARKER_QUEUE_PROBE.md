# Station 7: Ein Musikstück erst beim nächsten Musiksignal beginnen

**Im regulären Studio und in unverändertem ScummVM nachgewiesen.**
Im regulären Interaktionseditor „Musik für einen Schlag vormerken“ wählen:
Stück, das den Schlag vorgibt, nächstes Erreichen des Schlags und
zu startendes Stück. Der Export ergänzt hierfür eine echte Marke.
Die importierte Musikdatei im gespeicherten Projekt bleibt unverändert.
Kein Technikkürzel, kein externes MIDI-Editing und keine Zeitschätzung.

- Das klassische v6-iMUSE liest eine echte SysEx-Marke, nicht ein
  textuelles MIDI-Metaevent. [Hersteller 0x7d](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/imuse/imuse_player.cpp#L398-L436)
  und [Markerkommando 64](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/imuse/sysex_scumm.cpp#L192-L198)
  führen zur ID und Marke der tatsächlich spielenden Spur. Die
  Fixture stellt identischen Takt und dieselbe Note mit einem
  nur textuellen und einem echten Marker bereit.
- Die offiziellen ScummC-Aufrufe [Trigger, Befehl, Queue leeren und
  abfragen](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L724-L743)
  adressieren eine gemeinsame Queue. Erst Trigger (Stück, Marker),
  dann Startkommando 8 für das **vorgeladene** Zusatzstück und
  Abschlusskommando −1. [Native Verzweigung und Kopfprüfung](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/imuse/imuse.cpp#L992-L1048):
  ein nicht zum Kopf passender Marker löst nichts aus; die Reihenfolge
  ist Teil der Funktion und keine beliebige parallele Sammlung. Zwei
  getrennt vorgemerkte Aufträge am selben Marker warten nacheinander
  auf dessen Auftreten, statt beide beim ersten Auftreten auszuführen. Auch
  [Status 2](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/imuse/imuse.cpp#L1080-L1101)
  ist exakt auf einen wartenden Start dieses Stücks beschränkt.
- Über den regulären Statuswert 0 vor Vormerken, 2 nach Vormerken
  und 1 erst nach der richtigen Marke sichtbar machen. Textmarker
  und gleichnamiger Marker aus einem anderen Stück dürfen den Wechsel
  nicht auslösen. Frühes Escape beendet die Warteanimation, merkt den
  noch ausstehenden Auftrag aber wie ein normales Ende vor. Löschen,
  weitere gleichzeitige Aufträge, Raumwechsel und Speichern/Laden einer
  noch offenen Queue sind separate Nachweise.
- Derselbe im normalen Studio bei 430 px wieder geöffnete Projektstand
  liefert den in unverändertem ScummVM gespielten ZIP. Vorher und
  nachher hörbare Frequenz des Zusatzmotivs und unveränderte
  Referenz-Endläufe dokumentieren. Eine reine Quellprobe, ein
  MIDI-Textmarker oder der bereits grüne Takt-Wartepunkt reicht dafür nicht.

## Nachweis im regulären Studio

[Browser-Projekt, identischer ZIP und Spielberichte](https://github.com/nauen/adventure_studio/actions/runs/48220796837/artifacts/16245906586). Bei 430 px
erneut geöffnet. Beide im Studio eingestellten Stücke und Schlag 12
waren unverändert. Im verlinkten GMD-Block sitzt die erzeugte iMUSE-Marke
am korrekten MIDI-Tick; die Quelldatei im Projekt enthält weiterhin nur
ihren ursprünglichen Textmarker. ScummVM meldet 0 vor Vormerken, 2 nach
Escape und nach beiden falschen Signalen sowie 1 nach dem echten Signal
(beobachtet nach 6,192 s einschließlich Bedienung). Die Aufnahme
bestätigt das neu hörbare Zusatzstück und fortgesetzte Grundthema.
Beide bisherigen Spielenden und der Kontrollspielstand bleiben erhalten.
