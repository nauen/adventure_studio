# V6-Autorenpfad: Gesprochene Zeile mit nativer Mundbewegung

Die vorhandene Studio-Sprachausgabe spielt für eine Zeile ein Raum-VOC
und setzt parallel den Untertitel. Dieser Pfad bleibt unverändert
verfügbar. Für **native getaktete Mundbewegung** braucht es mehr:
ScummC `voice` samt VCTL-Marken, die verlinkte `tentacle.sou` und einen
Voice-Verweis direkt in derselben gesprochenen Nachricht.

## Reales Referenzprojekt

[Professor PF06](https://github.com/nauen/adventure_studio/actions/runs/47106427441/artifacts/15721057498),
`professor-pf06-reopened.studio.json`, SHA-256
`4e12a2831e05d35e85225f65fc23b05a448048ed44dc681b7f9c84c40fb56ee2`.
Im bestehenden Office ist der zusätzliche `Door / Pull` frei.
Die Assistentin, Notizbuch, Foto, beide bisherigen Dialogalternativen
und die drei belegten Laborzugänge bleiben unverändert erreichbar.
Die Assistentin steht bei (160,130), Blickrichtung W. Ihre vorhandenen
geschlossenen und geöffneten Sprechrollen zeigen bisher dieselben
`Pose0`-Pixel. Darum zuerst ein sichtbar unterscheidbares Mund-Frame
im vorhandenen Kostümeditor authorieren, nicht Laufzeit-Sichtbarkeit
aus zwei unterschiedlichen Animationsnamen herleiten.

## Native Abnahme

1. Eine harmlose eigene mehrteilige Sprachausgabe samt lesbarem
   Untertitel im regulären Studio der freien Interaktion zuweisen.
   Die vorhandene Untertitel-/Sprachwahl-Funktion ohne native Marken
   bleibt unverändert. Mehrere ausdrücklich gesetzte Mundwechsel im
   selben Satz müssen vor dem Speichern sichtbar und überprüfbar sein.
2. Studio-Datei speichern, in frischer Sitzung laden und im Studio
   direkt exportieren. Der unveränderte ScummC-Linker erfasst das VOC
   in der separaten `tentacle.sou`. Export-ZIP und Laufzeitprüfung
   behandeln diese Datei genauso wie die beiden Spieldateien:
   verlinkte Bytes vergleichen, VCTL-Werte und das originale VOC
   separat abgleichen. Keine nachträgliche Skript- oder SOU-Reparatur.
3. Im unveränderten ScummVM belegt dieselbe Zeile Untertitel, echte
   abspielende Sprachspur und mindestens zweimal getrennten Wechsel
   zwischen dem sichtbaren Mundbild und der Ausgangspose. Die
   Zeitabstände aus Audiospur/Screenshots am gleichen Wiedergabepfad
   messen. Ein separater Kontrolllauf mit anderen gesetzten Marken,
   demselben VOC und demselben Kostüm muss dasselbe Audio, aber
   versetzte Mundwechsel zeigen. Escape stoppt Sprache und stellt die
   geschlossene Pose wieder her. Beide bisherigen Endläufe bleiben.
4. Eine neue Sprache ohne eigene getaktete Audiospur darf nicht aus
   Versehen die Markerliste einer anders langen Sprecherdatei erben.
   Optional gleiche Marker nur bei ausdrücklich geprüftem Timing.
   Sprachprofile separat belegen, ohne vorhandene Varianten zu ändern.

## Quellvertrag

- [ScummC Grammatik](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_parse.y#L658-L711)
  unterstützt `voice Name = { "Name.voc", 42, 94, 143 };` und die
  Form ohne Marker. Das [Originalbeispiel](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/examples/openquest/secretroom.scc#L150-L155)
  benutzt `%V{Name}` in der gesprochenen Zeichenfolge.
- [ScummC VCTL-Schreiber](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_roobj.c#L337-L378)
  schreibt native Big-Endian-16-Bit-Marken und das originale VOC.
  [SLD](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_ld.c#L1458-L1477)
  legt nur bei vorhandener Sprache ein zusätzliches SOU an. Im Studio
  nur den neuen Satzweg daran anbinden; beim normalen v6-Linking ohne
  Sprachzeile weiterhin keine veraltete SOU vom vorherigen Export beilegen.
- [Stock ScummVM](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/sound.cpp#L924-L942)
  prüft `num + 1 < 64` und hängt selbst `0xffff` an. Das sind 62
  Marker bis 65534, keine künstliche Einschränkung des Editors.
  [Mundwechsel](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/sound.cpp#L1018-L1042)
  werden getoggelt; Classic v6 rechnet den Vorlauf 10 Ticks hinzu.
  Die Uhr läuft über den tatsächlich [gewählten Engine-Takt](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/scumm.cpp#L2543-L2589)
  geteilt durch vier; daher zunächst native Ticks anzeigen und keine
  identische Millisekunden-Umrechnung für alle Geräteprofile behaupten.
- Für den Exit des übersprungenen neuen Pfades den nativen
  `stopTalking()`-Befehl mitsamt tatsächlichem Spieltest vorsehen.
  Nicht das alte SFX-`stopSound(id)` mit der Sprecherstimme verwechseln.

[Unveränderter ScummC-Compiler und Linker](https://github.com/nauen/adventure_studio/actions/runs/47274214566/artifacts/15812337435)
haben im ursprünglichen Road-Beispiel die drei exakten Werte 42, 94 und
143 in einem 14-Byte-VCTL-Block ausgegeben. Der nachfolgende VOC-Inhalt
ist bytegleich zum Original. Die Sprachdeklaration steht nach den nativen
Raumparametern (image/boxd/Z-Ebenen), nicht direkt nach der öffnenden
Raumklammer. Dieser Compilerbeleg ersetzt nicht den Professor-Spielnachweis.

Die Datei für das geöffnete Test-Mundbild entsteht aus dem bereits
gespeicherten 32×48-Assistentinnen-Frame: nur 12 bisher hautfarbene
Mundpixel wechseln zu einer bestehenden Kostümfarbe, keine Palette
wird ergänzt. Den Frame regulär im Studio importieren. Die separate
Vorbereitung für eine eigene synthetische englische Testzeile nutzt den
bestehenden VOC-Encoder; die Sprachdatei selbst und ihr nativer Abspieler
sind im Abschnitt unten belegt. Den generierten %V-Verweis von
normalem Untertiteltext trennen. Literal gemeinte Prozentzeichen müssen
als ScummCs dokumentiertes %% ausgegeben werden, nicht als
Skript-Platzhalter aus dem Autorenfeld.

Der Link-Plan ordnet die Stimme deterministisch pro Raum, VOC-Datei
und Timbre-Marken zu. Ein vorhandener Dateiname darf nicht heimlich
unterschiedliche Audiodaten bezeichnen. Die geprüfte Original-SOU
enthält drei echte VCTL-Offsets (8, 57393, 94304). Die Validierung
rekonstruiert alle daraus mit unveränderter Audiospur und erwartet
weder eine feste Link-Reihenfolge noch nur einen Block. Eine fehlende,
verkürzte oder unerwartet alte Sprachdatei darf keinen gültigen
Spielexport vortäuschen.

Die native Office-Baseline
([ursprünglicher PF06-Spielnachweis](https://github.com/nauen/adventure_studio/actions/runs/47086010195/artifacts/15709256052),
`scummvm-bound-ready.png`) zeigt 48 geschlossene Mundpixel an
X506–517/Y382–385. Im künftigen Spieltest unveränderten Kontrollbereich
über dem Mund und den Mantel derselben Assistentin mitprüfen. So zählen
weder Kamera-/Raumwechsel noch der Mauszeiger als Mundbewegung.
Der Testhelfer unterscheidet geschlossen, offen und nicht auswertbar.

## Abgenommen am 04.12.2026

[Im regulären Studio](https://github.com/nauen/adventure_studio/actions/runs/47278414053/artifacts/15814967904) wurde eine gesprochene Zeile
für `Office / Door / Pull` angelegt, mit eigenen Sprechrollen der
Assistentin, derselben Aufnahme und genau drei gespeicherten Mundmarken.
Der neue Dialogschritt, das Kostüm und die Ressourcendatei wurden in
frischer Sitzung geöffnet und direkt exportiert. Unverändertes
[ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47280428806/artifacts/15815536646) spielte bytegenau diese drei verlinkten Dateien:
Stimme mit Untertitel, mehrfach sichtbar geöffneter und geschlossener
Mund und hörbare Stille nach Escape. Der sichtbare Wechsel zurück zur
geschlossenen Pose folgte nach rund 0,10 s. Beide früheren Endläufe
endeten mit Status 0.

[Eigenständige Zeitkontrolle](https://github.com/nauen/adventure_studio/actions/runs/47282618324/artifacts/15816014625): Die Browser-Kopie änderte ausschließlich
die drei gespeicherten Marken von 42/94/143 auf 68/120/169. Die VOC-Daten
blieben exakt bytegleich. Die Zeiten sind ab dem ersten sichtbaren
Untertitel gemessen, nicht ab dem Klick oder Prozessstart. Das erste
Öffnen bei Sprechbeginn gehört zur [nativen Initialisierung](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/actor.cpp#L3053-L3070). Erst die folgenden Kanten werden
über die [Marken](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/sound.cpp#L1018-L1042) gesteuert.

| Sichtbarer Wechsel | Ursprünglich | Später gesetzt | Unterschied |
| --- | ---: | ---: | ---: |
| Erstes Schließen | 0,584 s | 1,069 s | 0,485 s |
| Erneutes Öffnen | 1,494 s | 1,895 s | 0,401 s |
| Abschließendes Schließen | 2,323 s | 2,719 s | 0,396 s |

**Restumfang:** Der Nachweis gilt für die eigene native Interaktionszeile
und die hier verwendete Classic-v6-Stimme. Sprachwechsel und die Form ohne
Marker sind modellseitig geprüft, aber keine eigene native Spielabnahme.
Eigene Marker an verzweigten NPC-Dialogantworten sind separat zu prüfen.
